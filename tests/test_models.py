"""离线单元测试：统一数据模型。"""

from videoapi.models import Comment, SearchItem, Stream, VideoInfo


def test_video_info_as_dict():
    info = VideoInfo(
        platform="bilibili", video_id="BV1GJ411x7h7",
        title="t", author="a", view=123, like=45,
        streams=[Stream(url="http://x", quality="720P")],
    )
    d = info.as_dict()
    assert d["platform"] == "bilibili"
    assert d["view"] == 123
    assert d["streams"][0]["quality"] == "720P"


def test_stream_as_dict():
    s = Stream(url="http://x", quality="1080P", format="dash", size=100, ext="mp4",
               has_video=True, has_audio=False)
    assert s.as_dict()["has_audio"] is False


def test_comment_and_search_item():
    c = Comment(comment_id="1", text="hi", author="u", like=5)
    assert c.as_dict()["text"] == "hi"
    s = SearchItem(title="v", video_id="BV1", author="a")
    assert s.as_dict()["video_id"] == "BV1"


def test_models_export():
    import videoapi
    for name in ("VideoAPI", "BilibiliProvider", "YouTubeProvider", "VideoInfo"):
        assert hasattr(videoapi, name)
