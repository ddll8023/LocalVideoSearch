"""日志配置工具"""
from contextvars import ContextVar, Token
from datetime import datetime, timezone
import json
import logging
import logging.handlers
from urllib.parse import urlencode
import uuid

from app.core.config import settings


_request_context: ContextVar[dict[str, str]] = ContextVar("request_context", default={})


def set_request_context(client_ip: str = "", user_agent: str = "") -> Token:
    """设置当前 HTTP 请求上下文中的客户端标识信息"""
    context_data = {}
    if client_ip:
        context_data["client_ip"] = client_ip
    if user_agent:
        context_data["user_agent"] = user_agent
    return _request_context.set(context_data)


def reset_request_context(token: Token) -> None:
    """恢复请求上下文，避免跨请求串扰"""
    _request_context.reset(token)


class JsonLineFormatter(logging.Formatter):
    """JSON Lines 日志格式化器"""

    def format(self, record: logging.LogRecord) -> str:
        """格式化日志记录"""
        log_entry = {
            "id": f"{str(uuid.uuid4())[:8]}-{int(record.created * 1000) % 100000}",
            # time 为真 UTC（Z 后缀名副其实），timestamp 恒为 epoch 毫秒，时区展示由前端本地化
            "time": datetime.fromtimestamp(record.created, tz=timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%S.%f"
            )[:-3]
            + "Z",
            "timestamp": int(record.created * 1000),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger_name": record.name,
            "log_type": self._get_log_type(record),
        }

        if hasattr(record, "site_name"):
            log_entry["site"] = record.site_name
        if hasattr(record, "status_code"):
            log_entry["status"] = record.status_code

        for key in [
            "request_id",
            "elapsed_ms",
            "data_count",
            "error",
            "url",
            "component",
            "operation_type",
            "description",
            "client_ip",
            "user_agent",
        ]:
            if hasattr(record, key):
                log_entry[key] = getattr(record, key)

        request_ctx = _request_context.get()
        if request_ctx:
            if "client_ip" not in log_entry and request_ctx.get("client_ip"):
                log_entry["client_ip"] = request_ctx["client_ip"]
            if "user_agent" not in log_entry and request_ctx.get("user_agent"):
                log_entry["user_agent"] = request_ctx["user_agent"]

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_entry, ensure_ascii=False)

    def _get_log_type(self, record: logging.LogRecord) -> str:
        """获取日志类型"""
        if "video_search.requests" in record.name:
            return "request"
        if hasattr(record, "operation_type"):
            return "operation"
        return "system"


def log_operation(
    operation_type: str,
    message: str,
    description: str = "",
    **extra_fields,
) -> None:
    """记录结构化用户操作日志，自动归入 operation 类型并附带请求上下文"""
    extra = {"operation_type": operation_type, **extra_fields}
    if description:
        extra["description"] = description
    logging.getLogger("video_search.operations").info(message, extra=extra)


class RequestLogger:
    """HTTP 请求日志记录器（单次请求仅在完成或异常时记录一条完整结果）"""

    def __init__(self, site_name: str = ""):
        self.logger = logging.getLogger("video_search.requests")
        self.site_name = site_name

    @staticmethod
    def _build_full_url(url: str, params: dict | None = None) -> str:
        if not url:
            return ""
        if params:
            return f"{url}?{urlencode(params)}"
        return url

    def log_request_success(
        self,
        request_id: str,
        status_code: int,
        elapsed_ms: int,
        data_count: int = 0,
        url: str = "",
        params: dict | None = None,
    ):
        """记录请求成功"""
        extra = {
            "request_id": request_id or str(uuid.uuid4())[:8],
            "site_name": self.site_name,
            "status_code": status_code,
            "elapsed_ms": elapsed_ms,
            "data_count": data_count,
        }
        full_url = self._build_full_url(url, params)
        if full_url:
            extra["url"] = full_url

        self.logger.info(f"{self.site_name} 请求成功", extra=extra)

    def log_request_error(
        self,
        request_id: str,
        error_message: str,
        elapsed_ms: int,
        status_code: int | None = None,
        url: str = "",
        params: dict | None = None,
    ):
        """记录请求失败"""
        extra = {
            "request_id": request_id or str(uuid.uuid4())[:8],
            "site_name": self.site_name,
            "status_code": status_code,
            "elapsed_ms": elapsed_ms,
            "error": error_message,
        }
        full_url = self._build_full_url(url, params)
        if full_url:
            extra["url"] = full_url

        self.logger.error(f"{self.site_name} 请求失败", extra=extra)

    def log_request_timeout(
        self,
        request_id: str,
        timeout: int,
        elapsed_ms: int,
        url: str = "",
        params: dict | None = None,
    ):
        """记录请求超时"""
        extra = {
            "request_id": request_id or str(uuid.uuid4())[:8],
            "site_name": self.site_name,
            "elapsed_ms": elapsed_ms,
            "error": f"timeout({timeout}s)",
        }
        full_url = self._build_full_url(url, params)
        if full_url:
            extra["url"] = full_url

        self.logger.warning(f"{self.site_name} 请求超时", extra=extra)


def setup_logging():
    """初始化日志输出"""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        handler.close()

    settings.LOG_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)

    file_handler = logging.handlers.RotatingFileHandler(
        settings.LOG_FILE_PATH,
        maxBytes=settings.LOG_MAX_BYTES,
        backupCount=settings.LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(JsonLineFormatter())
    root_logger.addHandler(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root_logger.addHandler(console_handler)

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
