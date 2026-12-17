"""Bilibili（B站）公开接口封装。

免登录即可获取：视频详情、WBI 签名的播放流地址、热门榜、弹幕等。
评论推荐使用 WBI 签名接口；字幕需要登录 cookie（SESSDATA）。
"""

from __future__ import annotations

import re
import threading
import time
from typing import Any

import requests

from ..exceptions import LoginRequiredError, NetworkError, ParseError
from ..models import Comment, SearchItem, Stream, VideoInfo
from ..utils.http import RateLimiter, make_session
from ..utils.urls import is_valid_bvid
from ..utils.wbi import enc_wbi, get_mixin_key

_API = "https://api.bilibili.com"
_COMMENT_SORT = {"hot": 2, "time": 0}

# 清晰度 id -> 名称（playurl 的 accept_quality / 返回流 quality）
_QUALITY_NAMES = {
    127: "8K", 126: "杜比视界", 125: "HDR", 120: "4K", 116: "1080P60",
    112: "1080P+", 80: "1080P", 74: "720P60", 64: "720P", 32: "480P",
    16: "360P", 6: "240P",
}


class BilibiliProvider:
    """B站公开数据接口。"""

    name = "bilibili"

    def __init__(self, *, timeout: float = 10.0, sessdata: str | None = None) -> None:
        self.timeout = timeout
        self.session = make_session(referer="https://www.bilibili.com")
        self.session.headers.update(
            {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                           "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
        )
        if sessdata:
            self.session.cookies.set("SESSDATA", sessdata)
        self.limiter = RateLimiter(0.2)
        self._wbi_mixin: str | None = None
        self._wbi_ts = 0.0
        self._wbi_lock = threading.Lock()

    # ------------------------------------------------------------------ 基础
    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.limiter.wait()
        try:
            resp = self.session.get(f"{_API}{path}", params=params, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            raise NetworkError(f"B站请求失败: {exc}") from exc
        except ValueError as exc:
            raise ParseError("B站返回非 JSON") from exc
        if data.get("code") not in (0, None):
            code, msg = data.get("code"), data.get("message", "")
            if code in (-101, -400):
                raise LoginRequiredError(f"B站需要登录: {code} {msg}")
            if code in (-412, -799, 412):
                raise NetworkError(f"B站风控/限频: {code} {msg}")
            raise NetworkError(f"B站接口错误: {code} {msg}")
        return data.get("data") or {}

    def _wbi_key(self) -> str:
        with self._wbi_lock:
            if self._wbi_mixin and time.time() - self._wbi_ts < 3600:
                return self._wbi_mixin
            # 未登录时 nav 返回 code=-101，但 data.wbi_img 仍有效，不能当错误
            self.limiter.wait()
            data = self.session.get(f"{_API}/x/web-interface/nav", timeout=self.timeout).json()
            nav = data.get("data") or {}
            img = nav.get("wbi_img", {})
            img_key = img.get("img_url", "").rsplit("/", 1)[-1].split(".")[0]
            sub_key = img.get("sub_url", "").rsplit("/", 1)[-1].split(".")[0]
            self._wbi_mixin = get_mixin_key(img_key + sub_key)
            self._wbi_ts = time.time()
            return self._wbi_mixin

    def _get_wbi(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        signed = enc_wbi(params, self._wbi_key())
        return self._get(path, signed)

    @staticmethod
    def _norm(video_id: str) -> str:
        """把 BV 号或 av 号归一化。"""
        vid = video_id.strip()
        if is_valid_bvid(vid):
            return vid
        if vid.lower().startswith("av"):
            return vid  # view 接口同时接受 aid
        raise ParseError(f"无法识别的 B站视频 ID: {video_id}")

    # ------------------------------------------------------------------ 详情
    def video_info(self, video_id: str, *, with_streams: bool = False) -> VideoInfo:
        """视频详情（标题、UP 主、时长、播放/点赞/投币/收藏/评论/弹幕）。"""
        vid = self._norm(video_id)
        key = "bvid" if vid.startswith("BV") else "aid"
        data = self._get("/x/web-interface/view", {key: vid.lstrip("av") if key == "aid" else vid})
        info = self._parse_video(data)
        if with_streams:
            try:
                info.streams = self._playurl(info.video_id, data.get("cid"))
            except Exception:  # noqa: BLE001 — 流地址获取失败不阻塞元信息
                pass
        return info

    def _parse_video(self, data: dict[str, Any]) -> VideoInfo:
        stat = data.get("stat") or {}
        owner = data.get("owner") or {}
        bvid = data.get("bvid", "")
        return VideoInfo(
            platform="bilibili",
            video_id=bvid or f"av{data.get('aid', '')}",
            title=data.get("title", ""),
            cover=data.get("pic", ""),
            author=owner.get("name", ""),
            author_id=str(owner.get("mid", "")),
            duration=data.get("duration"),
            publish_time=str(data.get("pubdate", "")),
            description=data.get("desc", ""),
            view=stat.get("view"),
            like=stat.get("like"),
            comment=stat.get("reply"),
            share=stat.get("share"),
            coin=stat.get("coin"),
            favorite=stat.get("favorite"),
            danmaku=stat.get("danmaku"),
            url=f"https://www.bilibili.com/video/{bvid}" if bvid else "",
            provider=self.name,
            raw=data,
        )

    # ------------------------------------------------------------------ 播放流
    def playurl(self, video_id: str, *, qn: int = 80, fnval: int = 1) -> list[Stream]:
        """WBI 签名获取播放流地址。

        ``fnval=1`` 返回整段 MP4（durl）；``fnval=16`` 返回 DASH 分轨视频/音频。
        高清晰度（>720P）通常需要登录 cookie。
        """
        vid = self._norm(video_id)
        info = self._get("/x/web-interface/view", {"bvid": vid} if vid.startswith("BV") else {"aid": vid[2:]})
        cid = info.get("cid")
        if not cid:
            raise ParseError("未取到视频 cid，无法解析播放流")
        return self._playurl(vid, cid, qn=qn, fnval=fnval)

    def _playurl(self, video_id: str, cid: Any, *, qn: int = 80, fnval: int = 1) -> list[Stream]:
        if cid is None:
            return []
        params = {
            "bvid": video_id, "cid": cid, "qn": qn,
            "fnval": fnval, "fnver": 0, "fourk": 1,
        }
        data = self._get_wbi("/x/player/wbi/playurl", params)
        streams: list[Stream] = []
        for d in data.get("durl") or []:
            if d.get("url"):
                streams.append(Stream(
                    url=d["url"],
                    quality=_QUALITY_NAMES.get(data.get("quality"), str(data.get("quality", ""))),
                    format=data.get("format", ""),
                    size=d.get("size"),
                    ext="mp4",
                    has_video=True, has_audio=True,
                ))
        dash = data.get("dash") or {}
        for v in dash.get("video") or []:
            if v.get("baseUrl"):
                streams.append(Stream(
                    url=v["baseUrl"],
                    quality=_QUALITY_NAMES.get(v.get("id"), str(v.get("id", ""))),
                    format="dash",
                    size=v.get("size"),
                    ext="mp4",
                    has_video=True, has_audio=False,
                ))
        for a in dash.get("audio") or []:
            if a.get("baseUrl"):
                streams.append(Stream(
                    url=a["baseUrl"], quality="audio", format="dash",
                    size=a.get("size"), ext="mp4", has_video=False, has_audio=True,
                ))
        return streams

    # ------------------------------------------------------------------ 评论
    def comments(self, video_id: str, *, limit: int = 20, sort: str = "hot") -> list[Comment]:
        """视频评论（WBI 版）。需要视频的 aid 作为 oid。"""
        vid = self._norm(video_id)
        info = self._get("/x/web-interface/view", {"bvid": vid} if vid.startswith("BV") else {"aid": vid[2:]})
        aid = info.get("aid")
        if not aid:
            raise ParseError("未取到视频 aid，无法获取评论")
        params = {
            "type": 1, "oid": aid, "mode": 3, "ps": limit, "pn": 1,
            "plat": 1, "web_location": "1315875", "sort": _COMMENT_SORT.get(sort, 2),
        }
        data = self._get_wbi("/x/v2/reply/wbi/main", params)
        replies = data.get("replies") or []
        out: list[Comment] = []
        for r in replies[:limit]:
            member = r.get("member") or {}
            content = r.get("content") or {}
            out.append(Comment(
                comment_id=str(r.get("rpid_str") or r.get("rpid") or ""),
                text=content.get("message", ""),
                author=member.get("uname", ""),
                author_id=str(member.get("mid", "")),
                like=r.get("like", 0),
                replies=r.get("rcount", 0),
                time=str(r.get("ctime", "")),
                ip_location=(r.get("reply_control") or {}).get("location", ""),
            ))
        return out

    # ------------------------------------------------------------------ 搜索
    def search(self, keyword: str, *, limit: int = 20) -> list[SearchItem]:
        """按关键词搜索视频（WBI 签名版）。"""
        params = {"search_type": "video", "keyword": keyword, "page": 1, "page_size": limit}
        data = self._get_wbi("/x/web-interface/wbi/search/type", params)
        results = data.get("result") or []
        out: list[SearchItem] = []
        for r in results[:limit]:
            out.append(SearchItem(
                title=r.get("title", "").replace("<em class=\"keyword\">", "").replace("</em>", ""),
                video_id=r.get("bvid", ""),
                author=r.get("author", ""),
                url=r.get("arcurl", ""),
                cover=r.get("pic", ""),
                duration=self._parse_duration(r.get("duration", "")),
                view=r.get("play"),
                like=r.get("like"),
            ))
        return out

    @staticmethod
    def _parse_duration(text: str) -> int | None:
        if not text:
            return None
        parts = text.split(":")
        try:
            total = 0
            for p in parts:
                total = total * 60 + int(p)
            return total
        except ValueError:
            return None

    # ------------------------------------------------------------------ 热门
    def hot(self, *, limit: int = 20) -> list[SearchItem]:
        """B站综合热门榜。"""
        data = self._get("/x/web-interface/popular", {"ps": limit, "pn": 1})
        return [
            SearchItem(
                title=v.get("title", ""),
                video_id=v.get("bvid", ""),
                author=(v.get("owner") or {}).get("name", ""),
                url=v.get("short_link") or f"https://www.bilibili.com/video/{v.get('bvid','')}",
                cover=v.get("pic", ""),
                duration=v.get("duration"),
                view=(v.get("stat") or {}).get("view"),
                like=(v.get("stat") or {}).get("like"),
            )
            for v in (data.get("list") or [])[:limit]
        ]
