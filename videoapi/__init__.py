"""videoapi — 视频平台公开数据接口统一封装库。

一行代码获取视频信息，屏蔽各平台字段、鉴权、签名差异。

快速开始::

    from videoapi import VideoAPI

    api = VideoAPI()
    info = api.video("https://www.bilibili.com/video/BV1GJ411x7h7")
    print(info.title, info.author, info.view)

也可直接使用某个平台::

    from videoapi import BilibiliProvider
    bili = BilibiliProvider()
    print(bili.video_info("BV1GJ411x7h7").title)

免责声明：本库封装的是各平台网页端公开接口与 yt-dlp extractor，
非官方开放 API，无 SLA 保证，仅供个人学习与研究使用。
"""

from .exceptions import (
    LoginRequiredError,
    NetworkError,
    ParseError,
    RateLimitError,
    UnsupportedPlatformError,
    VideoAPIError,
)
from .models import Comment, SearchItem, Stream, VideoInfo
from .providers import (
    BilibiliProvider,
    DouyinProvider,
    KuaishouProvider,
    TikTokProvider,
    WeiboProvider,
    YouTubeProvider,
    YtDlpProvider,
)
from .utils.urls import detect_platform, extract_video_id

__version__ = "0.1.0"

__all__ = [
    "VideoAPI",
    "VideoInfo", "Stream", "Comment", "SearchItem",
    "BilibiliProvider", "YouTubeProvider", "TikTokProvider",
    "DouyinProvider", "KuaishouProvider", "WeiboProvider", "YtDlpProvider",
    "VideoAPIError", "NetworkError", "ParseError",
    "LoginRequiredError", "RateLimitError", "UnsupportedPlatformError",
    "detect_platform", "extract_video_id",
]


class VideoAPI:
    """统一门面：按平台自动路由到对应 provider，返回统一数据模型。

    根据链接自动识别平台：B站走 ``BilibiliProvider``（免登录接口），
    YouTube/TikTok 走官方 oEmbed + yt-dlp，抖音/快手/微博走 yt-dlp extractor。
    """

    def __init__(self) -> None:
        self._providers: dict[str, object] = {}

    def _get(self, name: str):
        if name not in self._providers:
            factory = {
                "bilibili": BilibiliProvider,
                "youtube": YouTubeProvider,
                "tiktok": TikTokProvider,
                "douyin": DouyinProvider,
                "kuaishou": KuaishouProvider,
                "weibo": WeiboProvider,
            }.get(name)
            if not factory:
                raise UnsupportedPlatformError(f"不支持的平台: {name}")
            self._providers[name] = factory()
        return self._providers[name]

    def video(self, url: str, *, with_streams: bool = False) -> VideoInfo:
        """解析任意支持平台的视频链接，返回统一 ``VideoInfo``。"""
        platform, vid = extract_video_id(url)
        if platform == "bilibili":
            return self._get("bilibili").video_info(vid or url, with_streams=with_streams)
        if platform in ("youtube", "tiktok", "douyin", "kuaishou", "weibo"):
            return self._get(platform).video_info(url, with_streams=with_streams)
        # 未识别的平台交给 yt-dlp 通用解析
        return YtDlpProvider().video_info(url, with_streams=with_streams)

    def streams(self, url: str) -> list[Stream]:
        """返回视频可用的播放流地址列表。"""
        return self.video(url, with_streams=True).streams
