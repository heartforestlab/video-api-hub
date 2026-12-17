"""真实接口连通性测试（需要联网，失败自动跳过）。

运行：``python -m pytest tests/test_providers_live.py -v -s``
"""

import pytest

from videoapi import BilibiliProvider, YouTubeProvider
from videoapi.exceptions import VideoAPIError


@pytest.mark.live
def test_bilibili_video_info():
    bili = BilibiliProvider()
    info = bili.video_info("BV1GJ411x7h7")
    assert info.platform == "bilibili"
    assert info.title
    assert info.view and info.view > 0
    print("B站标题:", info.title, "| 播放:", info.view, "| UP:", info.author)


@pytest.mark.live
def test_bilibili_playurl():
    bili = BilibiliProvider()
    streams = bili.playurl("BV1GJ411x7h7", qn=64, fnval=1)
    assert streams, "未取到播放流"
    assert streams[0].url.startswith("http")
    print("播放流:", streams[0].url[:80])


@pytest.mark.live
def test_bilibili_related():
    bili = BilibiliProvider()
    try:
        hot = bili.hot(limit=5)
        assert hot
    except VideoAPIError as exc:
        pytest.skip(f"热门榜跳过: {exc}")
    try:
        results = bili.search("测试", limit=5)
        assert results
    except VideoAPIError as exc:
        pytest.skip(f"搜索跳过: {exc}")


@pytest.mark.live
def test_youtube_oembed():
    yt = YouTubeProvider()
    try:
        info = yt.video_info("dQw4w9WgXcQ")
        assert info.title
        print("YouTube 标题:", info.title)
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"YouTube 需要外网: {exc}")
