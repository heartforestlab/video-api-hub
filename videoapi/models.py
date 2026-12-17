"""统一数据模型。

不同平台的字段命名、单位、编码差异很大，这里定义统一输出结构，
让上层用同一套字段访问各平台数据。每个模型均保留 ``raw`` 字段存放原始返回，
便于核对与回溯。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _to_int(v: Any) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


@dataclass
class Stream:
    """一个播放流地址（视频/音频/合并流）。"""

    url: str
    quality: str = ""
    format: str = ""
    size: int | None = None
    ext: str = ""
    has_video: bool = True
    has_audio: bool = True

    def as_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "quality": self.quality,
            "format": self.format,
            "size": self.size,
            "ext": self.ext,
            "has_video": self.has_video,
            "has_audio": self.has_audio,
        }


@dataclass
class VideoInfo:
    """统一的视频信息模型。

    - ``duration`` 单位秒；各平台时长统一换算成秒。
    - 互动数据（播放/点赞/评论/投币/收藏/分享）尽量填齐，缺失为 None。
    - ``streams`` 为可用的播放流地址列表（可能含 DASH 分轨视频/音频）。
    """

    platform: str
    video_id: str
    title: str = ""
    cover: str = ""
    author: str = ""
    author_id: str = ""
    duration: int | None = None
    publish_time: str = ""
    description: str = ""
    view: int | None = None
    like: int | None = None
    comment: int | None = None
    share: int | None = None
    coin: int | None = None
    favorite: int | None = None
    danmaku: int | None = None
    url: str = ""
    streams: list[Stream] = field(default_factory=list)
    provider: str = ""
    raw: Any = field(default=None, repr=False)

    def as_dict(self) -> dict[str, Any]:
        return {
            "platform": self.platform,
            "video_id": self.video_id,
            "title": self.title,
            "cover": self.cover,
            "author": self.author,
            "author_id": self.author_id,
            "duration": self.duration,
            "publish_time": self.publish_time,
            "description": self.description,
            "view": self.view,
            "like": self.like,
            "comment": self.comment,
            "share": self.share,
            "coin": self.coin,
            "favorite": self.favorite,
            "danmaku": self.danmaku,
            "url": self.url,
            "provider": self.provider,
            "streams": [s.as_dict() for s in self.streams],
        }


@dataclass
class Comment:
    """统一的一条评论。"""

    comment_id: str
    text: str
    author: str = ""
    author_id: str = ""
    like: int | None = None
    replies: int | None = None
    time: str = ""
    ip_location: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "comment_id": self.comment_id,
            "text": self.text,
            "author": self.author,
            "author_id": self.author_id,
            "like": self.like,
            "replies": self.replies,
            "time": self.time,
            "ip_location": self.ip_location,
        }


@dataclass
class SearchItem:
    """搜索结果中的一条视频。"""

    title: str
    video_id: str = ""
    author: str = ""
    url: str = ""
    cover: str = ""
    duration: int | None = None
    view: int | None = None
    like: int | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "video_id": self.video_id,
            "author": self.author,
            "url": self.url,
            "cover": self.cover,
            "duration": self.duration,
            "view": self.view,
            "like": self.like,
        }
