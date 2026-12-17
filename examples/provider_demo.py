"""各平台单独调用示例。

每个平台独立 try/except，单个平台失败不影响其他平台展示。
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from videoapi import BilibiliProvider, VideoAPI


def main():
    print("========== B站 ==========")
    try:
        bili = BilibiliProvider()
        info = bili.video_info("BV1GJ411x7h7")
        print("视频:", info.title)
        print("UP主:", info.author, "| 播放:", info.view, "| 点赞:", info.like)
        streams = bili.playurl("BV1GJ411x7h7", qn=64, fnval=1)
        print("播放流:", len(streams), "| 质量:", streams[0].quality if streams else "-")
    except Exception as exc:  # noqa: BLE001
        print("B站跳过:", exc)

    print("\n========== B站评论 ==========")
    try:
        bili = BilibiliProvider()
        comments = bili.comments("BV1GJ411x7h7", limit=3)
        for c in comments:
            print(f"  {c.author}: {c.text[:40]}")
    except Exception as exc:  # noqa: BLE001
        print("评论跳过:", exc)

    print("\n========== B站热门 ==========")
    try:
        bili = BilibiliProvider()
        for item in bili.hot(limit=3):
            print(f"  {item.title[:40]} | {item.author} | {item.view}")
    except Exception as exc:  # noqa: BLE001
        print("热门跳过:", exc)

    print("\n========== 统一门面：YouTube ==========")
    try:
        api = VideoAPI()
        info = api.video("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        print("标题:", info.title, "| 作者:", info.author)
    except Exception as exc:  # noqa: BLE001
        print("YouTube 跳过:", exc)


if __name__ == "__main__":
    main()
