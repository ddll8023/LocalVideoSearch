"""FastAPI 应用入口"""
import asyncio
from contextlib import asynccontextmanager, suppress
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import router as v1_router
from app.core.config import settings
from app.core.logging import reset_request_context, set_request_context, setup_logging
from app.db.database import init_db
from app.schemas.response import ErrorCode, error
from app.services import resources as services_resources
from app.utils import http_client


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """管理应用启动和关闭生命周期"""
    settings.APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    settings.LOG_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    setup_logging()
    init_db()
    http_client.get_shared_client()
    catalog_sync_task = asyncio.create_task(
        services_resources.run_catalog_sync_loop()
    )
    logger.info(f"{settings.APP_NAME} 后端启动: env={settings.APP_ENV}")
    yield
    catalog_sync_task.cancel()
    with suppress(asyncio.CancelledError):
        await catalog_sync_task
    await http_client.close_shared_client()
    logger.info(f"{settings.APP_NAME} 后端关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _resolve_client_ip(request: Request) -> str:
    """按反代转发头与直连套接字依次解析客户端 IP"""
    forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    real_ip = (request.headers.get("x-real-ip") or "").strip()
    direct_ip = request.client.host if request.client else ""
    raw_ip = forwarded or real_ip or direct_ip
    return "".join(raw_ip.split())[:64]


@app.middleware("http")
async def attach_request_context(request: Request, call_next):
    """在请求生命周期内写入来源 IP 与 UA，供日志格式化器自动附带"""
    client_ip = _resolve_client_ip(request)
    user_agent = (request.headers.get("user-agent") or "").replace("\n", " ").replace("\r", " ").strip()[:200]
    token = set_request_context(client_ip=client_ip, user_agent=user_agent)
    try:
        return await call_next(request)
    finally:
        reset_request_context(token)


app.include_router(v1_router.router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """转换参数校验异常"""
    logger.warning(f"请求参数校验失败: path={request.url.path} error={exc}")
    return JSONResponse(
        status_code=422,
        content=error(code=ErrorCode.PARAM_ERROR, message="参数错误"),
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """转换未预期异常"""
    logger.error(f"系统内部异常: path={request.url.path} error={exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content=error(code=ErrorCode.INTERNAL_ERROR, message="系统内部错误"),
    )

