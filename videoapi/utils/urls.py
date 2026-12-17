"""URL / 视频 ID 解析工具。

统一识别各平台分享链接与 ID，把用户随手粘贴的 URL 归一化成
``(platform, video_id)``，便于交给对应 provider 处理。
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

_YT_ID = re.compile(r"(?:v=|youtu\.be/|/shorts/|/embed/)([A-Za-z0-9_-]{11})")
_BVID = re.compile(r"(BV[0-9A-Za-z]{10})")
_AID = re.compile(r"(?:^|/)av(\d+)", re.I)
_TT_ID = re.compile(r"/video/(\d+)")
_DY_ID = re.compile(r"/(?:video|note)/(\d{15,})")
_NOTE_ID = re.compile(r"/explore/([0-9a-f]{24})")


def detect_platform(url: str) -> str:
    """根据 URL 判断所属平台。未知返回 ``""``。"""
    if not url:
        return ""
    host = urlparse(url).netloc.lower() or url.lower()
    table = {
        "bilibili": ("bilibili.com", "b23.tv"),
        "youtube": ("youtube.com", "youtu.be"),
        "douyin": ("douyin.com", "iesdouyin.com"),
        "tiktok": ("tiktok.com",),
        "kuaishou": ("kuaishou.com", "chenzhongtech.com", "gifshow.com"),
        "weibo": ("weibo.com", "weibo.cn"),
    }
    for name, hosts in table.items():
        if any(h in host for h in hosts):
            return name
    return ""


def extract_video_id(url: str) -> tuple[str, str]:
    """从分享链接中解析出 ``(platform, video_id)``。"""
    platform = detect_platform(url)
    vid = ""
    if platform == "bilibili":
        m = _BVID.search(url)
        if m:
            vid = m.group(1)
        else:
            m = _AID.search(urlparse(url).path or url)
            vid = m.group(0) if m else ""
    elif platform == "youtube":
        m = _YT_ID.search(url)
        vid = m.group(1) if m else ""
        if not vid:
            v = parse_qs(urlparse(url).query).get("v")
            vid = v[0] if v else ""
    elif platform == "tiktok":
        m = _TT_ID.search(url)
        vid = m.group(1) if m else ""
    elif platform == "douyin":
        m = _DY_ID.search(url)
        vid = m.group(1) if m else ""
    elif platform == "kuaishou":
        m = re.search(r"/short-video/([0-9A-Za-z_-]+)", url)
        vid = m.group(1) if m else ""
    elif platform == "weibo":
        m = re.search(r"(?:status|detail)/([0-9A-Za-z]+)", url)
        vid = re.search(r"^[0-9]+", m.group(1)).group(0) if m else ""
    return platform, vid


def is_valid_bvid(vid: str) -> bool:
    """校验 BV 号（BV + 10 位字母数字）。"""
    return bool(re.fullmatch(r"BV[0-9A-Za-z]{10}", vid))


if __name__ == "__main__":  # pragma: no cover
    for u in [
        "https://www.bilibili.com/video/BV1GJ411x7h7",
        "https://youtu.be/dQw4w9WgXcQ",
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s",
        "https://www.douyin.com/video/7234567890123456789",
        "https://www.tiktok.com/@user/video/7345678901234567890",
    ]:
        print(extract_video_id(u))
