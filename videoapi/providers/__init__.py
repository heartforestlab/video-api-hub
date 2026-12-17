"""各平台数据源封装。"""

from .bilibili import BilibiliProvider
from .douyin import DouyinProvider
from .kuaishou import KuaishouProvider
from .tiktok import TikTokProvider
from .weibo import WeiboProvider
from .youtube import YouTubeProvider
from .ytdlp import YtDlpProvider

__all__ = [
    "BilibiliProvider",
    "YouTubeProvider",
    "TikTokProvider",
    "DouyinProvider",
    "KuaishouProvider",
    "WeiboProvider",
    "YtDlpProvider",
]
