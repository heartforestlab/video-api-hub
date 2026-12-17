"""TikTok 公开接口封装。

两条通道：
1. **官方 oEmbed**：``https://www.tiktok.com/oembed?url=...`` 取标题/作者/缩略图（免 key）；
2. **yt-dlp**：解析完整元信息与播放流地址。
"""

from __future__ import annotations

from typing import Any

import requests

from ..exceptions import NetworkError, ParseError
from ..models import Stream, VideoInfo
from ..utils.http import RateLimiter, TTLCache, make_session
from .ytdlp import YtDlpProvider

_OEMBED = "https://www.tiktok.com/oembed"


class TikTokProvider:
    """TikTok 公开数据接口。"""

    name = "tiktok"

    def __init__(self, *, timeout: float = 15.0) -> None:
        self.timeout = timeout
        self.session = make_session(referer="https://www.tiktok.com")
        self.limiter = RateLimiter(0.2)
        self.cache = TTLCache()
        self._yt = YtDlpProvider(timeout=timeout)

    def oembed(self, url: str) -> dict[str, Any]:
        """官方 oEmbed（标题/作者/缩略图），免 key。"""
        key = ("oembed", url)
        hit = self.cache.get(key, 600)
        if hit is not None:
            return hit
        self.limiter.wait()
        try:
            r = self.session.get(_OEMBED, params={"url": url}, timeout=self.timeout)
            r.raise_for_status()
            data = r.json()
        except requests.RequestException as exc:
            raise NetworkError(f"TikTok oEmbed 失败: {exc}") from exc
        except ValueError as exc:
            raise ParseError("TikTok oEmbed 返回非 JSON") from exc
        self.cache.set(key, data)
        return data

    def video_info(self, url: str, *, with_streams: bool = False) -> VideoInfo:
        """解析 TikTok 视频。优先 oEmbed，再按需用 yt-dlp 补完整字段与播放流。"""
        title = author = cover = author_id = ""
        base: dict[str, Any] = {}
        try:
            base = self.oembed(url)
            title = base.get("title", "")
            author = base.get("author_name", "")
            author_id = base.get("author_unique_id", "")
            cover = base.get("thumbnail_url", "")
        except Exception:  # noqa: BLE001
            pass
        if with_streams or not title:
            try:
                info = self._yt._extract(url)
                title = title or info.get("title") or ""
                author = author or info.get("uploader") or ""
                author_id = author_id or str(info.get("uploader_id") or "")
                cover = cover or info.get("thumbnail") or ""
                return VideoInfo(
                    platform="tiktok", video_id=str(info.get("id", "")),
                    title=title, cover=cover, author=author, author_id=author_id,
                    duration=int(info["duration"]) if info.get("duration") else None,
                    publish_time=str(info.get("upload_date") or ""),
                    description=(info.get("description") or "")[:2000],
                    view=info.get("view_count"), like=info.get("like_count"),
                    comment=info.get("comment_count"), share=info.get("repost_count"),
                    url=info.get("webpage_url") or url,
                    streams=self._yt._parse_streams(info) if with_streams else [],
                    provider=self.name, raw=info,
                )
            except Exception:  # noqa: BLE001
                if not title:
                    raise
        vid = base.get("embed_product_id") or ""
        return VideoInfo(
            platform="tiktok", video_id=str(vid), title=title, cover=cover,
            author=author, author_id=author_id, url=url, provider=self.name, raw=base,
        )

    def streams(self, url: str) -> list[Stream]:
        return self.video_info(url, with_streams=True).streams
