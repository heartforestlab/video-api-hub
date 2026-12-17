"""快速开始示例：统一门面自动路由到对应平台。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from videoapi import VideoAPI


def main():
    api = VideoAPI()
    # B站：直接给链接，自动识别平台
    url = "https://www.bilibili.com/video/BV1GJ411x7h7"
    info = api.video(url)
    print(f"[{info.platform}] {info.title}")
    print(f"  UP主: {info.author} | 时长: {info.duration}s | 播放: {info.view}")
    print(f"  链接: {info.url}")

    # 带上播放流地址
    streams = api.streams(url)
    print(f"  可播放流: {len(streams)} 个")
    if streams:
        print("   质量:", streams[0].quality, "| 地址:", streams[0].url[:70], "...")


if __name__ == "__main__":
    main()
