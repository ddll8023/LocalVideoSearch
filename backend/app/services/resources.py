"""资源站配置与目录同步服务"""
import asyncio
import json
import logging
import os
import re
import shutil
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from pydantic import ValidationError

from app.constants import resources as constants_resources
from app.core.config import settings
from app.core.logging import log_operation
from app.schemas import resources as schemas_resources
from app.schemas.response import ErrorCode, PaginationInfo
from app.services import monitor as services_monitor
from app.utils import http_client
from app.utils.exception import ServiceException


logger = logging.getLogger(__name__)

# 配置文件读写锁，避免同步任务与用户操作互相覆盖
_config_lock = threading.Lock()
# 目录同步互斥，避免定时任务与手动同步并发
_sync_lock = asyncio.Lock()


@dataclass
class _ProbeContent:
    """探测结果中的可用条目摘要"""

    usable: bool = False
    titles: list[str] = field(default_factory=list)
    ids: list[str] = field(default_factory=list)


def get_site_list():
    """查询资源站列表，按全局排序模式返回"""
    sites = load_resource_config()
    sort_mode = get_sort_mode()
    ordered_sites = _sort_sites(sites, sort_mode)
    total = len(ordered_sites)
    enabled_total = len([site for site in ordered_sites if site.enabled])

    return schemas_resources.ResourceSiteListResponse(
        lists=ordered_sites,
        pagination=PaginationInfo(
            page=1,
            page_size=total,
            total=total,
            total_pages=1 if total else 0,
        ),
        stats=schemas_resources.ResourceStatsResponse(
            total_sites=total,
            enabled_sites=enabled_total,
            disabled_sites=total - enabled_total,
        ),
        sort_mode=sort_mode,
    )


def get_site_detail(site_id: str):
    """查询资源站详情"""
    site_id = site_id.strip()
    if not site_id:
        raise ServiceException(ErrorCode.PARAM_ERROR, "资源站ID不能为空")

    site = _find_site(site_id)
    if not site:
        raise ServiceException(ErrorCode.DATA_NOT_FOUND, "资源站不存在")

    return site


def toggle_site_enabled(site_id: str):
    """切换资源站启用状态"""
    site_id = site_id.strip()
    if not site_id:
        raise ServiceException(ErrorCode.PARAM_ERROR, "资源站ID不能为空")

    with _config_lock:
        sites = load_resource_config()
        target_site = None
        for site in sites:
            if site.site_id == site_id:
                target_site = site
                break

        if not target_site:
            raise ServiceException(ErrorCode.DATA_NOT_FOUND, "资源站不存在")

        target_site.enabled = not target_site.enabled
        save_resource_config(sites)

    log_operation(
        "site_toggle",
        f"{'启用' if target_site.enabled else '禁用'}站点: {target_site.name}",
        description=f"site_id={target_site.site_id}",
        site_name=target_site.name,
    )

    return schemas_resources.ResourceSiteToggleResponse(
        site_id=target_site.site_id,
        enabled=target_site.enabled,
        message=f"资源站已{'启用' if target_site.enabled else '禁用'}",
    )


async def test_site_connection(site_id: str, record_operation: bool = True):
    """测试资源站连接；批量测试时可关闭单站操作日志以避免刷屏"""
    response, _, _ = await _probe_site(get_site_detail(site_id))
    if record_operation:
        log_operation(
            "site_test",
            f"测试站点: {response.site_name}",
            description=f"{'成功' if response.success else '失败'} · {response.elapsed_ms}ms",
            site_name=response.site_name,
        )
    return response


async def _probe_site(
    site: schemas_resources.ResourceSiteResponse,
    keyword: str | None = None,
    log_request: bool = True,
):
    """对指定站点发起真实搜索探测，返回连接结果、成人内容标记与条目摘要"""
    test_keyword = keyword or settings.CONNECTION_TEST_KEYWORD
    params = http_client.build_params(
        {
            site.action_param: "detail",
            site.search_endpoint: test_keyword,
        }
    )

    try:
        result = await http_client.request_with_logging(
            client=http_client.get_shared_client(),
            site_id=site.site_id,
            site_name=site.name,
            url=site.base_url,
            params=params,
            headers=constants_resources.TEST_HEADERS,
            timeout=site.timeout,
            log_request=log_request,
        )
    except ServiceException:
        raise
    except Exception as exc:
        logger.error(
            f"资源站连接测试异常: site_id={site.site_id} error={exc}",
            exc_info=True,
        )
        raise ServiceException(
            ErrorCode.AI_SERVICE_ERROR,
            "服务调用失败，请稍后重试",
        ) from exc

    if not result.get("success"):
        return (
            schemas_resources.ResourceSiteTestResponse(
                site_id=site.site_id,
                site_name=site.name,
                success=False,
                message=constants_resources.CONNECTION_FAILED_MESSAGE,
                status_code=result.get("status_code"),
                elapsed_ms=result.get("elapsed_ms", 0),
                response_size=result.get("response_size", 0),
                error=result.get("error", "连接失败"),
                test_keyword=test_keyword,
            ),
            False,
            _ProbeContent(),
        )

    validation_result = _validate_response_content(result)
    if not validation_result["is_valid"]:
        return (
            schemas_resources.ResourceSiteTestResponse(
                site_id=site.site_id,
                site_name=site.name,
                success=False,
                message=constants_resources.CONNECTION_FAILED_MESSAGE,
                status_code=result.get("status_code"),
                elapsed_ms=result.get("elapsed_ms", 0),
                response_size=result.get("response_size", 0),
                error=validation_result["error"],
                test_keyword=test_keyword,
            ),
            False,
            _ProbeContent(),
        )

    content = _build_probe_content(result.get("data"))
    blocked = _contains_blocked_titles(content.titles)
    return (
        schemas_resources.ResourceSiteTestResponse(
            site_id=site.site_id,
            site_name=site.name,
            success=True,
            message=constants_resources.CONNECTION_SUCCESS_MESSAGE,
            status_code=result.get("status_code"),
            elapsed_ms=result.get("elapsed_ms", 0),
            response_size=result.get("response_size", 0),
            test_keyword=test_keyword,
        ),
        blocked,
        content,
    )


def validate_enabled_site(site_id: str):
    """校验资源站存在且已启用"""
    site = get_site_detail(site_id)
    if not site.enabled:
        raise ServiceException(ErrorCode.PARAM_ERROR, "资源站已禁用")
    return site


def create_site(data: schemas_resources.ResourceSiteCreateRequest):
    """新增资源站"""
    with _config_lock:
        sites = load_resource_config()
        if any(site.site_id == data.site_id for site in sites):
            raise ServiceException(ErrorCode.PARAM_ERROR, "资源站ID已存在")

        new_site = schemas_resources.ResourceSiteResponse.model_validate(
            data.model_dump()
        )
        sites.append(new_site)
        save_resource_config(sites)
    log_operation(
        "site_create",
        f"新增资源站: {new_site.name}",
        description=f"site_id={new_site.site_id}",
        site_name=new_site.name,
    )
    return new_site


def update_site(site_id: str, data: schemas_resources.ResourceSiteUpdateRequest):
    """更新资源站配置"""
    site_id = site_id.strip()
    if not site_id:
        raise ServiceException(ErrorCode.PARAM_ERROR, "资源站ID不能为空")

    with _config_lock:
        sites = load_resource_config()
        target_site = None
        for site in sites:
            if site.site_id == site_id:
                target_site = site
                break

        if not target_site:
            raise ServiceException(ErrorCode.DATA_NOT_FOUND, "资源站不存在")

        update_data = data.model_dump(exclude_unset=True)
        if not update_data:
            raise ServiceException(ErrorCode.PARAM_ERROR, "未提供任何修改字段")

        for key, value in update_data.items():
            setattr(target_site, key, value)

        save_resource_config(sites)
    log_operation(
        "site_update",
        f"更新资源站: {target_site.name}",
        description=f"site_id={site_id} · 字段 {','.join(update_data)}",
        site_name=target_site.name,
    )
    return target_site


def delete_site(site_id: str):
    """删除资源站"""
    site_id = site_id.strip()
    if not site_id:
        raise ServiceException(ErrorCode.PARAM_ERROR, "资源站ID不能为空")

    with _config_lock:
        sites = load_resource_config()
        target_site = next((site for site in sites if site.site_id == site_id), None)
        remaining_sites = [site for site in sites if site.site_id != site_id]
        if len(remaining_sites) == len(sites):
            raise ServiceException(ErrorCode.DATA_NOT_FOUND, "资源站不存在")

        save_resource_config(remaining_sites)
    site_label = target_site.name if target_site else site_id
    log_operation(
        "site_delete",
        f"删除资源站: {site_label}",
        description=f"site_id={site_id}",
        site_name=site_label,
    )
    return schemas_resources.ResourceSiteDeleteResponse(
        site_id=site_id,
        message="资源站已删除",
    )


async def test_enabled_sites():
    """并发测试所有已启用资源站"""
    sites = load_resource_config()
    enabled_sites = [site for site in sites if site.enabled]
    if not enabled_sites:
        raise ServiceException(ErrorCode.DATA_NOT_FOUND, "没有已启用的资源站")

    semaphore = asyncio.Semaphore(settings.CONNECTION_TEST_CONCURRENCY)

    async def _test_with_limit(site):
        async with semaphore:
            return await test_site_connection(site.site_id, record_operation=False)

    raw_results = await asyncio.gather(
        *[_test_with_limit(site) for site in enabled_sites],
        return_exceptions=True,
    )

    results = []
    for site, raw_result in zip(enabled_sites, raw_results, strict=False):
        if isinstance(raw_result, BaseException):
            logger.error(
                f"批量测试异常: site_id={site.site_id} error={raw_result}",
            )
            results.append(
                schemas_resources.ResourceSiteTestResponse(
                    site_id=site.site_id,
                    site_name=site.name,
                    success=False,
                    message=constants_resources.CONNECTION_FAILED_MESSAGE,
                    test_keyword=settings.CONNECTION_TEST_KEYWORD,
                    error="服务调用失败，请稍后重试",
                )
            )
        else:
            results.append(raw_result)

    success_count = len([result for result in results if result.success])
    log_operation(
        "site_batch_test",
        f"批量测试站点: 成功 {success_count}/{len(results)}",
    )
    return schemas_resources.ResourceSiteBatchTestResponse(
        total=len(results),
        success_count=success_count,
        failed_count=len(results) - success_count,
        results=results,
    )


def export_config():
    """导出资源站配置"""
    sites = load_resource_config()
    log_operation("config_export", f"导出站点配置（{len(sites)} 个）")
    return schemas_resources.ResourceConfigExportResponse(sites=sites)


def import_config(data: schemas_resources.ResourceConfigImportRequest):
    """导入资源站配置，整体覆盖"""
    seen_ids = set()
    for site in data.sites:
        if site.site_id in seen_ids:
            raise ServiceException(ErrorCode.PARAM_ERROR, "导入配置存在重复资源站ID")
        seen_ids.add(site.site_id)

    with _config_lock:
        save_resource_config(data.sites)
    log_operation("config_import", f"导入站点配置（{len(data.sites)} 个）")
    return schemas_resources.ResourceConfigImportResponse(
        imported_count=len(data.sites),
        message="配置导入成功",
    )


async def sync_catalog(manual: bool = False):
    """同步资源站目录，按真实搜索探测结果与内容过滤自动启停站点；manual=True 时写入手动操作日志"""
    # 已有同步在跑时等待其结束，直接返回最近一次结果，避免手动同步报错
    if _sync_lock.locked():
        async with _sync_lock:
            status = get_catalog_status()
        return schemas_resources.ResourceCatalogSyncResponse(
            synced_at=status.synced_at,
            catalog_total=status.catalog_total,
            added=status.added,
            enabled=status.enabled,
            disabled=status.disabled,
            url_updated=status.url_updated,
            message=constants_resources.CATALOG_SYNC_SUCCESS_MESSAGE,
        )

    async with _sync_lock:
        raw_items = await _fetch_catalog()
        catalog_items = [
            item
            for item in raw_items
            if isinstance(item, dict)
            and item.get("id") is not None
            and item.get("apiType") == "json"
            and str(item.get("api") or "").strip()
        ]
        # 上游 status 只作参考，实际是否可用由后续真实搜索探测决定
        candidates = [
            item
            for item in catalog_items
            if _float_value(item.get("rating")) >= settings.SITE_SYNC_MIN_RATING
            and not _is_blocked_catalog_item(item)
        ]

        sites = load_resource_config()
        used_ids = {site.site_id for site in sites}
        added_sites = []
        for item in candidates:
            if _find_matching_site(sites, item) is not None:
                continue
            new_site = _build_catalog_site(item, used_ids)
            sites.append(new_site)
            added_sites.append(new_site)

        # 所有已登记站点都参与本次探测；目录条目仅用于地址回退
        targets = [
            (site, _find_catalog_item(catalog_items, site)) for site in sites
        ]

        semaphore = asyncio.Semaphore(settings.CONNECTION_TEST_CONCURRENCY)
        updated_url_ids: set[str] = set()

        async def _evaluate(site, item):
            async with semaphore:
                blocked, probe_results = await _run_keyword_probes(site)
                if blocked:
                    logger.info(
                        f"目录站点命中成人内容已禁用: site_id={site.site_id}"
                    )
                    site.enabled = False
                    return

                if _is_searchable(probe_results):
                    site.enabled = True
                    return

                upstream_url = str((item or {}).get("api") or "").strip()
                if (
                    upstream_url
                    and _normalize_site_url(upstream_url)
                    != _normalize_site_url(site.base_url)
                ):
                    retry_site = site.model_copy(
                        update={"base_url": upstream_url}
                    )
                    retry_blocked, retry_results = await _run_keyword_probes(
                        retry_site
                    )
                    if retry_blocked:
                        logger.info(
                            "目录上游地址命中成人内容已禁用: "
                            f"site_id={site.site_id}"
                        )
                        site.enabled = False
                        return
                    if _is_searchable(retry_results):
                        site.base_url = upstream_url
                        updated_url_ids.add(site.site_id)
                        site.enabled = True
                        return

                site.enabled = False

        await asyncio.gather(
            *[_evaluate(site, item) for site, item in targets],
            return_exceptions=True,
        )

        enabled_count = sum(1 for site, _ in targets if site.enabled)
        disabled_count = len(targets) - enabled_count

        with _config_lock:
            latest_sites = load_resource_config()
            latest_map = {site.site_id: site for site in latest_sites}
            applied_added = 0
            for new_site in added_sites:
                if new_site.site_id in latest_map:
                    continue
                latest_sites.append(new_site)
                applied_added += 1

            for evaluated_site, _ in targets:
                current_site = latest_map.get(evaluated_site.site_id)
                if current_site is None:
                    continue
                current_site.enabled = evaluated_site.enabled
                if evaluated_site.site_id in updated_url_ids:
                    current_site.base_url = evaluated_site.base_url

            save_resource_config(latest_sites)

        synced_at = _format_sync_time()
        snapshot = {
            "synced_at": synced_at,
            "source": constants_resources.CATALOG_SOURCE_URL,
            "total": len(candidates),
            "added": applied_added,
            "enabled": enabled_count,
            "disabled": disabled_count,
            "url_updated": len(updated_url_ids),
            "items": [_catalog_item_summary(item) for item in candidates],
        }
        try:
            _write_json(settings.SITE_CATALOG_PATH, snapshot)
        except OSError as exc:
            logger.warning(f"资源站目录快照保存失败: error={exc}")

        logger.info(
            f"资源站目录同步完成: catalog={len(candidates)} added={applied_added} "
            f"enabled={enabled_count} disabled={disabled_count} "
            f"url_updated={len(updated_url_ids)}"
        )
        if manual:
            log_operation(
                "catalog_sync",
                f"手动同步目录: 新增 {applied_added} · 启用 {enabled_count} · 禁用 {disabled_count}",
            )
        return schemas_resources.ResourceCatalogSyncResponse(
            synced_at=synced_at,
            catalog_total=len(candidates),
            added=applied_added,
            enabled=enabled_count,
            disabled=disabled_count,
            url_updated=len(updated_url_ids),
            message=constants_resources.CATALOG_SYNC_SUCCESS_MESSAGE,
        )


def get_catalog_status():
    """查询最近一次目录同步结果"""
    snapshot = _load_catalog_snapshot()
    return schemas_resources.ResourceCatalogStatusResponse(
        synced_at=snapshot.get("synced_at"),
        catalog_total=int(snapshot.get("total") or 0),
        added=int(snapshot.get("added") or 0),
        enabled=int(snapshot.get("enabled") or 0),
        disabled=int(snapshot.get("disabled") or 0),
        url_updated=int(snapshot.get("url_updated") or 0),
    )


async def run_catalog_sync_loop():
    """应用运行期间按固定间隔同步资源站目录"""
    interval_seconds = max(settings.SITE_SYNC_INTERVAL_HOURS, 1) * 3600
    while True:
        snapshot = _load_catalog_snapshot()
        if not _snapshot_is_fresh(snapshot, interval_seconds):
            try:
                await sync_catalog()
            except ServiceException as exc:
                logger.warning(f"定时目录同步跳过: {exc.message}")
            except Exception as exc:
                logger.error(f"定时目录同步异常: {exc}", exc_info=True)
        await asyncio.sleep(interval_seconds)


async def _fetch_catalog():
    """拉取上游资源站目录"""
    try:
        response = await http_client.get_shared_client().get(
            constants_resources.CATALOG_SOURCE_URL,
            params={"limit": constants_resources.CATALOG_REQUEST_LIMIT},
            headers=constants_resources.TEST_HEADERS,
            timeout=settings.CONNECTION_TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        logger.error(f"资源站目录请求失败: error={exc}", exc_info=True)
        raise ServiceException(
            ErrorCode.AI_SERVICE_ERROR,
            constants_resources.CATALOG_SYNC_FAILED_MESSAGE,
        ) from exc

    if not isinstance(payload, dict) or not payload.get("success"):
        logger.error(f"资源站目录响应异常: payload={payload}")
        raise ServiceException(
            ErrorCode.AI_SERVICE_ERROR,
            constants_resources.CATALOG_SYNC_FAILED_MESSAGE,
        )

    items = payload.get("data")
    if not isinstance(items, list):
        logger.error("资源站目录响应缺少 data 列表")
        raise ServiceException(
            ErrorCode.AI_SERVICE_ERROR,
            constants_resources.CATALOG_SYNC_FAILED_MESSAGE,
        )
    return items


def load_resource_config():
    """加载资源站配置"""
    _ensure_resource_config_file()
    try:
        raw_text = settings.RESOURCE_CONFIG_PATH.read_text(encoding="utf-8")
        config_data = json.loads(raw_text)
        sites_data = config_data.get(constants_resources.RESOURCE_CONFIG_ROOT_KEY, [])
        return [
            schemas_resources.ResourceSiteResponse.model_validate(site_data)
            for site_data in sites_data
            if isinstance(site_data, dict) and site_data.get("site_id")
        ]
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        logger.error(f"资源站配置读取失败: error={exc}", exc_info=True)
        raise ServiceException(
            ErrorCode.INTERNAL_ERROR,
            constants_resources.CONFIG_READ_ERROR_MESSAGE,
        ) from exc


def save_resource_config(
    sites: list[schemas_resources.ResourceSiteResponse],
    sort_mode: str | None = None,
):
    """保存资源站配置，并保留或更新全局排序模式"""
    try:
        target_mode = sort_mode or get_sort_mode()
        config_data = {
            constants_resources.RESOURCE_CONFIG_ROOT_KEY: [
                site.model_dump() for site in sites
            ],
            constants_resources.RESOURCE_SORT_MODE_KEY: target_mode,
        }
        _write_json(settings.RESOURCE_CONFIG_PATH, config_data)
    except OSError as exc:
        logger.error(f"资源站配置保存失败: error={exc}", exc_info=True)
        raise ServiceException(
            ErrorCode.INTERNAL_ERROR,
            constants_resources.CONFIG_SAVE_ERROR_MESSAGE,
        ) from exc


def get_sort_mode() -> str:
    """读取全局站点排序模式，缺失或非法时回退手动"""
    _ensure_resource_config_file()
    try:
        config_data = json.loads(
            settings.RESOURCE_CONFIG_PATH.read_text(encoding="utf-8")
        )
        mode = str(config_data.get(constants_resources.RESOURCE_SORT_MODE_KEY) or "")
        if mode in (
            constants_resources.RESOURCE_SORT_MODE_MANUAL,
            constants_resources.RESOURCE_SORT_MODE_AUTO,
        ):
            return mode
    except (OSError, json.JSONDecodeError):
        logger.warning("资源站排序模式读取失败，回退手动排序")
    return constants_resources.RESOURCE_SORT_MODE_MANUAL


def set_sort_mode(mode: str):
    """保存全局站点排序模式"""
    with _config_lock:
        sites = load_resource_config()
        save_resource_config(sites, sort_mode=mode)
    mode_label = "手动排序" if mode == constants_resources.RESOURCE_SORT_MODE_MANUAL else "成功率排序"
    log_operation("site_sort_mode", f"切换排序模式: {mode_label}")
    return schemas_resources.ResourceSiteSortModeResponse(
        mode=mode,
        message=f"站点排序已切换为{'手动' if mode == constants_resources.RESOURCE_SORT_MODE_MANUAL else '成功率'}",
    )


def reorder_sites(site_ids: list[str]):
    """按给定顺序重排站点，未列出的站点保持原顺序追加"""
    with _config_lock:
        sites = load_resource_config()
        by_id = {site.site_id: site for site in sites}
        ordered_sites = []
        seen_ids = set()
        for site_id in site_ids:
            site = by_id.get(site_id)
            if site is not None and site_id not in seen_ids:
                ordered_sites.append(site)
                seen_ids.add(site_id)
        ordered_sites.extend(
            site for site in sites if site.site_id not in seen_ids
        )
        save_resource_config(ordered_sites)

    log_operation("site_reorder", f"调整站点顺序（{len(ordered_sites)} 个）")
    return schemas_resources.ResourceSiteReorderResponse(
        site_ids=[site.site_id for site in ordered_sites],
        message="站点顺序已保存",
    )


def _sort_sites(
    sites: list[schemas_resources.ResourceSiteResponse],
    sort_mode: str,
):
    """按全局模式排序站点；成功率模式使用最近 72 小时监控数据"""
    if sort_mode != constants_resources.RESOURCE_SORT_MODE_AUTO:
        return sites

    try:
        performance = {
            item.site: item
            for item in services_monitor.get_site_performance(72).lists
        }
    except Exception as exc:
        logger.warning(f"站点成功率读取失败，回退手动排序: error={exc}")
        return sites

    manual_index = {site.site_id: index for index, site in enumerate(sites)}

    def _key(site: schemas_resources.ResourceSiteResponse):
        item = performance.get(site.name)
        has_data = 1 if item and item.request_count > 0 else 0
        success_rate = item.success_rate if has_data else 0
        request_count = item.request_count if has_data else 0
        return (
            0 if site.enabled else 1,
            -has_data,
            -success_rate,
            -request_count,
            manual_index[site.site_id],
        )

    return sorted(sites, key=_key)


def _ensure_resource_config_file():
    """确保可写资源站配置存在"""
    if settings.RESOURCE_CONFIG_PATH.exists():
        return

    if not settings.DEFAULT_RESOURCE_CONFIG_PATH.exists():
        raise ServiceException(ErrorCode.DATA_NOT_FOUND, "默认资源站配置不存在")

    try:
        settings.RESOURCE_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(
            settings.DEFAULT_RESOURCE_CONFIG_PATH,
            settings.RESOURCE_CONFIG_PATH,
        )
    except OSError as exc:
        logger.error(f"资源站配置初始化失败: error={exc}", exc_info=True)
        raise ServiceException(ErrorCode.INTERNAL_ERROR, "配置初始化失败") from exc


def _find_site(site_id: str):
    """查找资源站"""
    sites = load_resource_config()
    for site in sites:
        if site.site_id == site_id:
            return site
    return None


def _write_json(path, data: dict):
    """原子写入 JSON 文件，避免进程中断留下半截配置"""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(f"{path.name}.tmp")
    temp_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    os.replace(temp_path, path)


def _load_catalog_snapshot() -> dict:
    """读取目录快照，缺失或损坏时返回空结构"""
    try:
        if not settings.SITE_CATALOG_PATH.exists():
            return {}
        data = json.loads(settings.SITE_CATALOG_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning(f"资源站目录快照读取失败: error={exc}")
        return {}


def _snapshot_is_fresh(snapshot: dict, interval_seconds: int) -> bool:
    """判断目录快照是否仍在同步间隔内"""
    synced_at = snapshot.get("synced_at")
    if not synced_at:
        return False
    try:
        synced_time = datetime.strptime(str(synced_at), "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return False
    return datetime.now() - synced_time < timedelta(seconds=interval_seconds)


def _format_sync_time() -> str:
    """生成本地同步时间文本"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _float_value(value) -> float:
    """安全转换浮点数"""
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _normalize_site_name(name: str) -> str:
    """归一化站点名称，用于跨来源去重"""
    value = re.sub(r"\s+", "", str(name or "")).lower()
    for suffix in ("资源站", "采集站", "资源", "站"):
        if value.endswith(suffix):
            return value[: -len(suffix)]
    return value


def _normalize_site_url(url: str) -> str:
    """归一化接口地址，用于跨来源去重"""
    return str(url or "").strip().rstrip("/").lower()


def _catalog_site_id(item: dict) -> str:
    """根据上游 ID 生成稳定的本地站点 ID"""
    return f"zyz{item.get('id')}"


def _find_matching_site(
    sites: list[schemas_resources.ResourceSiteResponse],
    item: dict,
):
    """按本地 ID、名称或地址查找已登记站点"""
    target_id = _catalog_site_id(item)
    name_key = _normalize_site_name(item.get("name"))
    url_key = _normalize_site_url(item.get("api"))
    for site in sites:
        if site.site_id == target_id:
            return site
        if name_key and _normalize_site_name(site.name) == name_key:
            return site
        if url_key and _normalize_site_url(site.base_url) == url_key:
            return site
    return None


def _find_catalog_item(
    items: list[dict],
    site: schemas_resources.ResourceSiteResponse,
):
    """为已登记站点查找对应的上游目录条目"""
    name_key = _normalize_site_name(site.name)
    url_key = _normalize_site_url(site.base_url)
    for item in items:
        if _catalog_site_id(item) == site.site_id:
            return item
        if name_key and _normalize_site_name(item.get("name")) == name_key:
            return item
        if url_key and _normalize_site_url(item.get("api")) == url_key:
            return item
    return None


def _build_catalog_site(
    item: dict,
    used_ids: set[str],
) -> schemas_resources.ResourceSiteResponse:
    """把上游目录条目转换为本地站点配置"""
    base_id = _catalog_site_id(item)
    site_id = base_id
    index = 2
    while site_id in used_ids:
        site_id = f"{base_id}_{index}"
        index += 1
    used_ids.add(site_id)
    return schemas_resources.ResourceSiteResponse(
        site_id=site_id,
        name=str(item.get("name") or "").strip() or site_id,
        base_url=str(item.get("api") or "").strip(),
        enabled=False,
        timeout=settings.CONNECTION_TIMEOUT,
        search_endpoint="wd",
        page_param="pg",
        action_param="ac",
    )


def _is_blocked_catalog_item(item: dict) -> bool:
    """过滤明显不适合纳入的目录站点"""
    tags = item.get("tags")
    tag_text = (
        " ".join(str(tag) for tag in tags)
        if isinstance(tags, list)
        else str(tags or "")
    )
    text = (
        f"{item.get('name') or ''} {item.get('description') or ''} {tag_text}"
    ).lower()
    return any(
        keyword.lower() in text
        for keyword in constants_resources.CATALOG_BLOCKED_KEYWORDS
    )


def _catalog_item_summary(item: dict) -> dict:
    """截取写入快照的目录字段"""
    return {
        "id": item.get("id"),
        "name": item.get("name"),
        "api": item.get("api"),
        "rating": item.get("rating"),
        "status": item.get("status"),
    }


async def _run_keyword_probes(site):
    """用配置的多个关键词探测站点，返回成人内容标记与各关键词结果"""
    results = []
    for keyword in settings.SITE_SYNC_KEYWORDS:
        try:
            response, blocked, content = await _probe_site(
                site,
                keyword=keyword,
                log_request=False,
            )
        except Exception as exc:
            logger.warning(
                "目录站点探测失败: "
                f"site_id={site.site_id} keyword={keyword} error={exc}"
            )
            results.append((keyword, None, _ProbeContent()))
            continue
        if blocked:
            return True, results
        results.append((keyword, response, content))
    return False, results


def _is_searchable(results) -> bool:
    """判断多关键词探测结果是否证明站点能按关键词搜索"""
    usable_results = [
        (keyword, content)
        for keyword, response, content in results
        if response is not None and response.success and content.usable
    ]
    if not usable_results:
        return False

    for keyword, content in usable_results:
        normalized_keyword = keyword.replace(" ", "").lower()
        if any(
            normalized_keyword in title.replace(" ", "").lower()
            for title in content.titles
        ):
            return True

    # 标题不含关键词但不同关键词返回不同结果，说明站点确实响应搜索
    signatures = {
        tuple(content.ids[:20]) for _, content in usable_results
    }
    return len(signatures) >= 2


def _build_probe_content(data) -> _ProbeContent:
    """从搜索结果中提取可用条目、标题与 ID"""
    items = _extract_content_items(data)
    titles = []
    ids = []
    usable = False
    for item in items:
        vod_id = str(item.get("vod_id") or "").strip()
        title = str(item.get("vod_name") or "").strip()
        if vod_id:
            ids.append(vod_id)
        if title:
            titles.append(title)
        if vod_id and title:
            usable = True
    return _ProbeContent(usable=usable, titles=titles, ids=ids)


def _contains_blocked_titles(titles: list[str]) -> bool:
    """检查搜索结果标题是否命中成人内容关键词"""
    text = " ".join(titles).lower()
    return any(
        keyword.lower() in text
        for keyword in constants_resources.CONTENT_BLOCKED_KEYWORDS
    )


def _extract_content_items(data) -> list[dict]:
    """从搜索结果中提取条目列表"""
    items = []
    if isinstance(data, dict):
        for key in ("list", "data"):
            value = data.get(key)
            if isinstance(value, list):
                items = value
                break
            if isinstance(value, dict) and isinstance(value.get("list"), list):
                items = value["list"]
                break
    elif isinstance(data, list):
        items = data
    return [item for item in items if isinstance(item, dict)]


def _validate_response_content(result: dict):
    """校验资源站响应内容"""
    data = result.get("data")
    if data is None:
        return {"is_valid": False, "error": "响应数据为空"}

    response_text = str(data).lower()
    for indicator in settings.CONNECTION_INVALID_INDICATORS:
        if indicator.lower() in response_text:
            return {"is_valid": False, "error": "检测到反爬机制"}

    if isinstance(data, dict):
        valid_codes = {
            str(code) for code in settings.CONNECTION_VALID_RESPONSE_CODES
        }
        code_value = data.get("code")
        if (
            "code" in data
            and code_value not in (None, "")
            and str(code_value) not in valid_codes
        ):
            return {"is_valid": False, "error": "API返回错误码"}

        if "data" in data or "list" in data:
            return {"is_valid": True, "error": ""}
        return {"is_valid": False, "error": "响应缺少数据字段"}

    if isinstance(data, list):
        return {"is_valid": True, "error": ""}

    return {"is_valid": False, "error": "响应格式不支持"}
