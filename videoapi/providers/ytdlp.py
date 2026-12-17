"""基于 yt-dlp 的通用视频平台封装。

yt-dlp 是社区维护的「万能视频解析器」，官方 extractor 覆盖：
YouTube、TikTok、抖音、快手、微博、B站(备用)、Twitter/X、Instagram、
Twitch、Vimeo、Bilibili 等上千个站点。本封装把它输出归一化成统一的
``VideoInfo`` / ``Stream`` 模型。

yt-dlp 为可选依赖：``pip install yt-dlp``。
"""

from __future__ import annotations

from typing import Any

from ..exceptions import ParseError
from ..models import Stream, VideoInfo


def _require_ytdlp():
    try:
        import yt_dlp  # noqa: F401
    except ImportError as exc:  # pragma: no cover
        raise ParseError(
            "未安装 yt-dlp，请执行 `pip install yt-dlp` 后再使用该平台"
        ) from exc
    return yt_dlp


class YtDlpProvider:
    """通用 yt-dlp 封装，适用于 YouTube / TikTok / 抖音 / 快手 / 微博 等。"""

    name = "ytdlp"

    def __init__(self, *, timeout: float = 20.0) -> None:
        self.timeout = timeout

    def _extract(self, url: str, *, flat: bool = False) -> dict[str, Any]:
        yt_dlp = _require_ytdlp()
        opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "noplaylist": True,
            "socket_timeout": self.timeout,
            "extract_flat": flat,
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
        except Exception as exc:  # noqa: BLE001 — yt-dlp 异常类型繁多
            raise ParseError(f"yt-dlp 解析失败: {exc}") from exc
        if not info:
            raise ParseError("yt-dlp 未返回视频信息")
        if "entries" in info and not info.get("title"):
            entries = [e for e in (info.get("entries") or []) if e]
            if not entries:
                raise ParseError("yt-dlp 未返回任何视频条目")
            info = entries[0]
        return info

    @staticmethod
    def _platform(info: dict[str, Any]) -> str:
        return (info.get("extractor_key") or info.get("extractor") or "ytdlp").lower()

    def video_info(self, url: str, *, with_streams: bool = False) -> VideoInfo:
        """解析视频信息。``url`` 可为分享链接，``with_streams`` 时附带可用流地址。"""
        info = self._extract(url, flat=not with_streams)
        streams: list[Stream] = []
        if with_streams:
            streams = self._parse_streams(info)
        return VideoInfo(
            platform=self._platform(info),
            video_id=str(info.get("id", "")),
            title=info.get("title") or "",
            cover=info.get("thumbnail") or "",
            author=info.get("uploader") or info.get("channel") or "",
            author_id=str(info.get("uploader_id") or info.get("channel_id") or ""),
            duration=int(info["duration"]) if info.get("duration") else None,
            publish_time=str(info.get("upload_date") or (info.get("timestamp") and str(info.get("timestamp"))) or ""),
            description=(info.get("description") or "")[:2000],
            view=info.get("view_count"),
            like=info.get("like_count"),
            comment=info.get("comment_count"),
            share=info.get("repost_count"),
            url=info.get("webpage_url") or url,
            streams=streams,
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
            vcodec = f.get("vcodec")
            acodec = f.get("acodec")
            has_video = bool(vcodec and vcodec != "none")
            has_audio = bool(acodec and acodec != "none")
            out.append(Stream(
                url=url,
                quality=f.get("format_note") or f.get("resolution") or "",
                format=f.get("format_id") or "",
                size=f.get("filesize") or f.get("filesize_approx"),
                ext=f.get("ext") or "",
                has_video=has_video,
                has_audio=has_audio,
            ))
        return out

    def streams(self, url: str) -> list[Stream]:
        """仅返回可用的播放流地址列表。"""
        info = self._extract(url)
        return self._parse_streams(info)

    def search(self, keyword: str, *, limit: int = 10) -> list[VideoInfo]:
        """用 yt-dlp 的 ``ytsearch`` 搜索（部分站点可用）。"""
        yt_dlp = _require_ytdlp()
        opts = {"quiet": True, "no_warnings": True, "skip_download": True,
                "extract_flat": True, "playlistend": limit}
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(f"ytsearch{limit}:{keyword}", download=False)
        except Exception as exc:  # noqa: BLE001
            raise ParseError(f"yt-dlp 搜索失败: {exc}") from exc
        entries = (info or {}).get("entries") or []
        out: list[VideoInfo] = []
        for e in entries:
            if not e:
                continue
            out.append(VideoInfo(
                platform=self._platform(e),
                video_id=str(e.get("id", "")),
                title=e.get("title") or "",
                cover=e.get("thumbnail") or "",
                author=e.get("uploader") or "",
                duration=int(e["duration"]) if e.get("duration") else None,
                view=e.get("view_count"),
                url=e.get("url") or e.get("webpage_url") or "",
                provider=self.name,
                raw=e,
            ))
        return out
