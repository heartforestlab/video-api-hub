"""YouTube 公开接口封装。

两套通道：
1. **官方免密钥接口**（推荐，稳定、无需 key）：
   - ``oEmbed``：``https://www.youtube.com/oembed?url=...&format=json`` 取标题/作者/缩略图；
   - 频道 Atom feed：``https://www.youtube.com/feeds/videos.xml?channel_id=...`` 取最新视频；
2. **yt-dlp**：解析播放流地址、完整元信息（含观看/点赞数）。

YouTube Data API v3 需要 API key，本封装不强制依赖；如需更全数据可自行扩展。
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any

import requests

from ..exceptions import NetworkError, ParseError
from ..models import SearchItem, Stream, VideoInfo
from ..utils.http import RateLimiter, TTLCache, make_session
from .ytdlp import YtDlpProvider

_OEMBED = "https://www.youtube.com/oembed"
_ATOM = "http://www.w3.org/2005/Atom"
_YT_NS = "http://www.youtube.com/xml/schemas/2015"
_CHANNEL_ID_RE = re.compile(r"(UC[0-9A-Za-z_-]{22})")


class YouTubeProvider:
    """YouTube 公开数据接口。"""

    name = "youtube"

    def __init__(self, *, timeout: float = 15.0) -> None:
        self.timeout = timeout
        self.session = make_session(referer="https://www.youtube.com")
        self.session.headers.update({"Accept-Language": "en-US,en;q=0.9"})
        self.limiter = RateLimiter(0.2)
        self.cache = TTLCache()
        self._yt = YtDlpProvider(timeout=timeout)

    def _check(self, video_id: str) -> bool:
        return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id or ""))

    # ---------------------------------------------------------- 官方 oEmbed
    def oembed(self, video_id: str) -> dict[str, Any]:
        """官方 oEmbed 元信息（标题/作者/缩略图），免 key。"""
        if not self._check(video_id):
            raise ParseError(f"非法的 YouTube 视频 ID: {video_id}")
        key = ("oembed", video_id)
        hit = self.cache.get(key, 600)
        if hit is not None:
            return hit
        self.limiter.wait()
        try:
            r = self.session.get(
                _OEMBED,
                params={"url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"},
                timeout=self.timeout,
            )
            r.raise_for_status()
            data = r.json()
        except requests.RequestException as exc:
            raise NetworkError(f"YouTube oEmbed 失败: {exc}") from exc
        except ValueError as exc:
            raise ParseError("YouTube oEmbed 返回非 JSON") from exc
        self.cache.set(key, data)
        return data

    # ---------------------------------------------------------- 频道 feed
    def channel_videos(self, channel_id: str, *, limit: int = 10) -> list[SearchItem]:
        """通过频道的公开 Atom feed 取最新视频（免 key）。"""
        cid = _CHANNEL_ID_RE.search(channel_id or "")
        cid = cid.group(1) if cid else channel_id
        key = ("feed", cid)
        text = self.cache.get(key, 600)
        if text is None:
            self.limiter.wait()
            try:
                r = self.session.get(
                    "https://www.youtube.com/feeds/videos.xml",
                    params={"channel_id": cid}, timeout=self.timeout,
                )
                r.raise_for_status()
                text = r.text
            except requests.RequestException as exc:
                raise NetworkError(f"YouTube 频道 feed 失败: {exc}") from exc
            self.cache.set(key, text)
        try:
            root = ET.fromstring(text)
        except ET.ParseError as exc:
            raise ParseError("YouTube feed XML 解析失败") from exc
        out: list[SearchItem] = []
        for entry in root.findall(f"{{{_ATOM}}}entry")[:limit]:
            title = (entry.findtext(f"{{{_ATOM}}}title") or "").strip()
            vid = (entry.findtext(f"{{{_YT_NS}}}videoId") or "").strip()
            author = (entry.findtext(f"{{{_ATOM}}}author/{{{_ATOM}}}name") or "").strip()
            out.append(SearchItem(
                title=title, video_id=vid, author=author,
                url=f"https://www.youtube.com/watch?v={vid}" if vid else "",
            ))
        return out

    # ---------------------------------------------------------- 完整解析
    def video_info(self, url_or_id: str, *, with_streams: bool = False) -> VideoInfo:
        """解析 YouTube 视频信息。优先官方 oEmbed（免 key），再补 yt-dlp 的播放流。"""
        url = url_or_id
        if not url.startswith("http"):
            if not self._check(url):
                raise ParseError(f"非法的 YouTube 视频 ID: {url}")
            url = f"https://www.youtube.com/watch?v={url}"
        vid = url.split("v=")[-1].split("&")[0] if "v=" in url else url
        base: dict[str, Any] = {}
        title = author = cover = ""
        try:
            base = self.oembed(vid)
            title = base.get("title", "")
            author = base.get("author_name", "")
            cover = base.get("thumbnail_url", "")
        except Exception:  # noqa: BLE001 — oEmbed 失败仍可走 yt-dlp
            pass
        streams: list[Stream] = []
        raw: dict[str, Any] = base
        if with_streams or not title:
            try:
                info = self._yt._extract(url)
                title = title or info.get("title") or ""
                author = author or info.get("uploader") or ""
                cover = cover or info.get("thumbnail") or ""
                if with_streams:
                    streams = self._yt._parse_streams(info)
                raw = info
                return VideoInfo(
                    platform="youtube", video_id=str(info.get("id") or vid),
                    title=title, cover=cover, author=author,
                    author_id=str(info.get("channel_id") or ""),
                    duration=int(info["duration"]) if info.get("duration") else None,
                    publish_time=str(info.get("upload_date") or ""),
                    description=(info.get("description") or "")[:2000],
                    view=info.get("view_count"), like=info.get("like_count"),
                    comment=info.get("comment_count"),
                    url=info.get("webpage_url") or url, streams=streams,
                    provider=self.name, raw=raw,
                )
            except Exception:  # noqa: BLE001
                if not title:
                    raise
        return VideoInfo(
            platform="youtube", video_id=vid, title=title, cover=cover,
            author=author, url=url, streams=streams, provider=self.name, raw=raw,
        )

    def streams(self, url_or_id: str) -> list[Stream]:
        return self.video_info(url_or_id, with_streams=True).streams
