"""资源站服务常量定义"""

RESOURCE_CONFIG_ROOT_KEY = "sites"
RESOURCE_SORT_MODE_KEY = "sort_mode"
RESOURCE_SORT_MODE_MANUAL = "manual"
RESOURCE_SORT_MODE_AUTO = "auto"

TEST_HEADERS = {
    "Accept": "application/json",
    "Accept-Encoding": "gzip, deflate",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    ),
}

CONNECTION_SUCCESS_MESSAGE = "连接成功，API响应正常"
CONNECTION_FAILED_MESSAGE = "连接失败"
CONFIG_READ_ERROR_MESSAGE = "配置读取失败"
CONFIG_SAVE_ERROR_MESSAGE = "配置保存失败"

CATALOG_SOURCE_URL = "https://www.ziyuanzu.com/api/v1/sources"
CATALOG_REQUEST_LIMIT = 100
# 目录中明显属于成人内容的站点不自动纳入，避免污染默认搜索来源
CATALOG_BLOCKED_KEYWORDS = (
    "麻豆",
    "番号",
    "色情",
    "黄色",
    "黑料",
    "湿乐园",
    "杏吧",
    "白嫖",
    "搜av",
    "美少女",
)
# 探测结果标题命中以下关键词时视为成人内容站点
CONTENT_BLOCKED_KEYWORDS = (
    "情色",
    "色情",
    "成人视频",
    "成人内容",
    "成人片",
    "做爱",
    "性爱",
    "脱衣",
    "大尺度",
    "无码",
    "有码",
    "番号",
    "麻豆",
    "三级片",
    "黄片",
    "裸体",
    "裸露",
    "av女优",
    "av片",
)
CATALOG_SYNC_SUCCESS_MESSAGE = "资源站目录同步完成"
CATALOG_SYNC_FAILED_MESSAGE = "目录同步失败，请稍后重试"
