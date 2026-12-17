"""库异常定义。"""


class VideoAPIError(Exception):
    """所有数据获取失败的基类。"""


class NetworkError(VideoAPIError):
    """网络请求或上游返回异常。"""


class ParseError(VideoAPIError):
    """上游返回格式异常或字段校验失败。"""


class UnsupportedPlatformError(VideoAPIError):
    """不支持的平台或链接格式。"""


class LoginRequiredError(VideoAPIError):
    """该接口需要登录/鉴权（cookie 或 token）。"""


class RateLimitError(VideoAPIError):
    """触发平台风控或限频。"""
