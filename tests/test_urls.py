"""离线单元测试：URL 解析与 WBI 签名。"""

from videoapi.utils.urls import detect_platform, extract_video_id, is_valid_bvid
from videoapi.utils.wbi import MIXIN_KEY_ENC_TAB, enc_wbi, get_mixin_key


def test_detect_platform():
    assert detect_platform("https://www.bilibili.com/video/BV1GJ411x7h7") == "bilibili"
    assert detect_platform("https://b23.tv/abc123") == "bilibili"
    assert detect_platform("https://youtu.be/dQw4w9WgXcQ") == "youtube"
    assert detect_platform("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "youtube"
    assert detect_platform("https://www.douyin.com/video/7234567890123456789") == "douyin"
    assert detect_platform("https://www.tiktok.com/@u/video/7345678901234567890") == "tiktok"
    assert detect_platform("https://www.kuaishou.com/short-video/3xabc123") == "kuaishou"
    assert detect_platform("https://weibo.com/1234567890/Nabcdef") == "weibo"
    assert detect_platform("https://example.com/x") == ""


def test_extract_video_id():
    assert extract_video_id("https://www.bilibili.com/video/BV1GJ411x7h7")[1] == "BV1GJ411x7h7"
    assert extract_video_id("https://youtu.be/dQw4w9WgXcQ") == ("youtube", "dQw4w9WgXcQ")
    assert extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=30s")[1] == "dQw4w9WgXcQ"
    assert extract_video_id("https://www.youtube.com/shorts/abcdefghijk")[1] == "abcdefghijk"
    assert extract_video_id("https://www.douyin.com/video/7234567890123456789")[1] == "7234567890123456789"
    assert extract_video_id("https://www.tiktok.com/@u/video/7345678901234567890")[1] == "7345678901234567890"


def test_is_valid_bvid():
    assert is_valid_bvid("BV1GJ411x7h7")
    assert not is_valid_bvid("BV123")
    assert not is_valid_bvid("av123456")


def test_wbi_mixin_key():
    # mixin key 固定重排后应取前 32 位
    orig = "a" * 32 + "b" * 32
    key = get_mixin_key(orig)
    assert len(key) == 32
    assert len(MIXIN_KEY_ENC_TAB) == 64


def test_enc_wbi():
    params = {"bvid": "BV1GJ411x7h7", "cid": 137649199, "qn": 80}
    signed = enc_wbi(params, "m" * 32, wts=1700000000)
    assert signed["wts"] == 1700000000
    assert "w_rid" in signed and len(signed["w_rid"]) == 32
    # 不修改原始 dict
    assert "w_rid" not in params
