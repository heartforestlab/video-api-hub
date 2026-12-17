"""快手（kuaishou）公开接口封装。

基于 yt-dlp 的快手 extractor 解析视频信息与播放流。
快手 Web 接口对未登录请求风控较严，必要时可传入 ``cookies``。
"""

from __future__ import annotations

from typing import Any

from ..exceptions import ParseError
from ..models import Stream, VideoInfo
from .ytdlp import YtDlpProvider


class KuaishouProvider:
    """快手视频解析（基于 yt-dlp extractor）。"""

    name = "kuaishou"

    def __init__(self, *, cookies: dict[str, str] | None = None, timeout: float = 20.0) -> None:
        self.cookies = cookies or {}
        self.timeout = timeout
        self._yt = YtDlpProvider(timeout=timeout)

    def _extract(self, url: str) -> dict[str, Any]:
        opts: dict[str, Any] = {
            "quiet": True, "no_warnings": True, "skip_download": True,
            "noplaylist": True, "socket_timeout": self.timeout,
        }
        if self.cookies:
            opts["http_headers"] = {"Cookie": "; ".join(f"{k}={v}" for k, v in self.cookies.items())}
        try:
            from .ytdlp import _require_ytdlp
            yt_dlp = _require_ytdlp()
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except ParseError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise ParseError(f"快手解析失败: {exc}") from exc
        if not info:
            raise ParseError("快手未返回视频信息")
        if "entries" in info:
            entries = [e for e in (info.get("entries") or []) if e]
            if entries:
                info = entries[0]
        return info

    def video_info(self, url: str, *, with_streams: bool = False) -> VideoInfo:
        info = self._extract(url)
        return VideoInfo(
            platform="kuaishou",
            video_id=str(info.get("id", "")),
            title=info.get("title") or "",
            cover=info.get("thumbnail") or "",
            author=info.get("uploader") or "",
            author_id=str(info.get("uploader_id") or ""),
            duration=int(info["duration"]) if info.get("duration") else None,
            view=info.get("view_count"),
            like=info.get("like_count"),
            comment=info.get("comment_count"),
            share=info.get("repost_count"),
            url=info.get("webpage_url") or url,
            streams=self._parse_streams(info) if with_streams else [],
            provider=self.name,
            raw=info,
        )

    @staticmethod
    def _parse_streams(info: dict[str, Any]) -> list[Stream]:
        out: list[Stream] = []
        for f in (info.get("formats") or []):
            url = f.get("url")
            if not url:
                continue
            vcodec, acodec = f.get("vcodec"), f.get("acodec")
            out.append(Stream(
                url=url,
                quality=f.get("format_note") or f.get("resolution") or "",
                format=f.get("format_id") or "",
                size=f.get("filesize") or f.get("filesize_approx"),
                ext=f.get("ext") or "",
                has_video=bool(vcodec and vcodec != "none"),
                has_audio=bool(acodec and acodec != "none"),
            ))
        return out

    def streams(self, url: str) -> list[Stream]:
        return self._parse_streams(self._extract(url))
