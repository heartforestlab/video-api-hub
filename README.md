# video-api-hub

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?logo=python)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Stars](https://img.shields.io/github/stars/heartforestlab/video-api-hub?style=social)](https://github.com/heartforestlab/video-api-hub/stargazers)
[![Forks](https://img.shields.io/github/forks/heartforestlab/video-api-hub?style=social)](https://github.com/heartforestlab/video-api-hub/network/members)

> 🌟 **如果这个项目帮你省下了翻文档、调接口的时间，请在右上角点一个 Star ⭐️ 吧！**

> ⚠️ **免责声明**：本库封装的是各视频平台网页端公开接口与 yt-dlp 开源 extractor，**并非官方开放 API**，与平台无关联或授权。接口无 SLA，可能随时变更、限频或失效。仅供个人学习与技术研究，**不得用于侵犯版权或商业分发**。涉及版权内容请通过平台官方渠道获取授权。

> 📄 **转载 / 引用 / 二次开发请注明出处**：原作者 [@heartforestlab](https://github.com/heartforestlab)，原仓库 [github.com/heartforestlab/video-api-hub](https://github.com/heartforestlab/video-api-hub)，并保留版权与免责声明。详见文末「版权、署名与转载规范」。视频数据版权归各平台及原作者所有。

---

**video-api-hub** 是一个 Python 库，把主流视频平台的公开数据接口统一封装成**一套数据模型、一行调用**，屏蔽各平台的字段命名、鉴权方式、签名算法差异。

## ✨ 特性

- **一套模型**：`VideoInfo` / `Stream` / `Comment` / `SearchItem`，跨平台字段统一
- **自动路由**：粘贴任意视频链接，自动识别平台并解析
- **多平台覆盖**：B站、YouTube、TikTok、抖音、快手、微博，其余站点交给 yt-dlp 通用解析
- **B站零门槛**：视频详情、WBI 签名播放流、评论、搜索、热门榜均免登录可用
- **官方接口优先**：YouTube / TikTok 用官方 oEmbed（免 key），再按需用 yt-dlp 补全
- **可降级、好调试**：内置 TTL 缓存、限频、重试，保留 `raw` 原始返回便于核对
- **按需安装**：核心只依赖 `requests`；解析能力由 `yt-dlp` 提供（可选依赖）

## 📦 安装

```bash
git clone https://github.com/heartforestlab/video-api-hub
cd video-api-hub
pip install -r requirements.txt
```

或作为本地包安装（`yt-dlp` 是可选依赖，装了解析能力才完整）：

```bash
pip install -e .
pip install -e ".[extractors]"   # 附带 yt-dlp
```

## 🚀 快速开始

```python
from videoapi import VideoAPI

api = VideoAPI()

# 1) 自动识别平台，粘贴链接即可
info = api.video("https://www.bilibili.com/video/BV1GJ411x7h7")
print(info.title, info.author, info.view)
# 【官方 MV】Never Gonna Give You Up - Rick Astley 索尼音乐中国 109642782

# 2) 获取播放流地址（B站 WBI 签名，免登录 720P）
streams = api.streams("https://www.bilibili.com/video/BV1GJ411x7h7")
print(streams[0].quality, streams[0].url)
```

也可以直接使用某个平台：

```python
from videoapi import BilibiliProvider

bili = BilibiliProvider()
print(bili.video_info("BV1GJ411x7h7").title)      # 视频详情
print(bili.playurl("BV1GJ411x7h7", qn=64)[0].url) # 播放流
print(bili.hot(limit=5))                          # 热门榜
print(bili.search("python", limit=5))             # 搜索
```

## 🧩 统一模型

| 模型 | 关键字段 |
| :--- | :--- |
| `VideoInfo` | `platform`, `video_id`, `title`, `cover`, `author`, `duration`, `view`, `like`, `comment`, `share`, `coin`, `favorite`, `danmaku`, `streams`, `raw` |
| `Stream` | `url`, `quality`, `format`, `size`, `ext`, `has_video`, `has_audio` |
| `Comment` | `comment_id`, `text`, `author`, `like`, `replies`, `time`, `ip_location` |
| `SearchItem` | `title`, `video_id`, `author`, `url`, `cover`, `duration`, `view`, `like` |

## 🌐 平台支持矩阵

| 平台 | 视频详情 | 播放流 | 评论 | 搜索 | 热门 | 关键鉴权 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **B站** | ✅ 免登录 | ✅ WBI 签名 | ✅ WBI | ✅ WBI | ✅ | 免登录；>720P/字幕需 cookie |
| **YouTube** | ✅ oEmbed | ✅ yt-dlp | ⚠️ yt-dlp | ⚠️ yt-dlp | — | oEmbed 免 key；流地址 yt-dlp |
| **TikTok** | ✅ oEmbed | ✅ yt-dlp | ⚠️ yt-dlp | — | — | oEmbed 免 key |
| **抖音** | ✅ yt-dlp | ✅ yt-dlp | — | — | — | 需 cookie（易风控） |
| **快手** | ✅ yt-dlp | ✅ yt-dlp | — | — | — | 需 cookie（易风控） |
| **微博** | ✅ yt-dlp | ✅ yt-dlp | — | — | — | 部分需 cookie |

> 标注 `yt-dlp` 的能力依赖可选依赖 `yt-dlp`；未安装时抛出提示安装的异常。

## 📚 数据源清单

各平台的接口地址、参数、字段、鉴权要求整理在 [`docs/数据源清单.md`](./docs/数据源清单.md)，
包括 B站 WBI 签名细节、YouTube oEmbed/Atom feed、TikTok oEmbed，以及 yt-dlp 支持的站点列表。

## 🗂️ 项目结构

```
video-api-hub/
├── videoapi/
│   ├── __init__.py        # 顶层门面 VideoAPI + 异常/模型导出
│   ├── models.py          # VideoInfo / Stream / Comment / SearchItem
│   ├── exceptions.py      # 异常体系
│   ├── providers/         # 各平台封装
│   │   ├── bilibili.py    # B站（WBI 签名）
│   │   ├── youtube.py     # YouTube（oEmbed + feed + yt-dlp）
│   │   ├── tiktok.py      # TikTok（oEmbed + yt-dlp）
│   │   ├── douyin.py      # 抖音（yt-dlp）
│   │   ├── kuaishou.py    # 快手（yt-dlp）
│   │   ├── weibo.py       # 微博（yt-dlp）
│   │   └── ytdlp.py       # 通用 yt-dlp 封装
│   └── utils/
│       ├── http.py        # 会话 / 缓存 / 限频
│       ├── wbi.py         # B站 WBI 签名
│       └── urls.py        # 链接解析、平台识别
├── examples/              # 使用示例
├── tests/                 # 单元测试 + 连通性测试
├── docs/数据源清单.md      # 完整接口清单
├── pyproject.toml
├── requirements.txt
├── LICENSE
└── README.md
```

## 🧪 测试

```bash
# 离线单元测试
python -m pytest tests/test_urls.py tests/test_models.py -v

# 真实接口连通性测试（需联网）
python -m pytest tests/test_providers_live.py -v -s
```

## ⚠️ 注意事项

- **非官方接口**：所有接口均为平台网页端/App 前端使用的公开接口或 yt-dlp 提取，**无 SLA**，随时可能变更或失效；请勿用于生产环境。
- **登录与 cookie**：B站高清晰度、字幕、部分评论需登录 cookie（`SESSDATA`）；抖音/快手未登录易触发风控。
- **合规第一**：仅用于学习研究，**不得绕过 DRM/会员保护**，不得抓取或分发受版权保护的内容；商用请走官方授权 API。
- **限频友好**：库内置最小间隔限频，批量调用请保持低频，避免给平台造成负担。

## 🤝 贡献

- 欢迎提 [Issue](https://github.com/heartforestlab/video-api-hub/issues) 反馈接口失效或新平台需求
- 欢迎 PR 补充新平台封装或修复失效接口
- 提交前请确保离线单元测试通过

## ⭐ 欢迎 Star 与交流共建

如果这个库对你有帮助：

- 动动手指点个 **Star ⭐️**，让更多人看到它：[github.com/heartforestlab/video-api-hub](https://github.com/heartforestlab/video-api-hub)
- 有新的数据源、接口修复建议，欢迎提 [Issue](https://github.com/heartforestlab/video-api-hub/issues) 或 PR
- 欢迎 **Fork** 一起完善，也欢迎在 [Issues](https://github.com/heartforestlab/video-api-hub/issues) 分享你的使用场景

## ☕ 请我喝杯咖啡

如果这个项目帮你省下了不少时间，欢迎请作者喝杯咖啡，打赏完全自愿、不影响任何功能使用 🙏

| 微信支付 | 支付宝 |
| :---: | :---: |
| ![微信](./assets/wechat_pay.jpg) | ![支付宝](./assets/alipay.jpg) |

## 版权、署名与转载规范

### 1. 版权归属

- 本项目的**源代码、文档、接口封装逻辑**版权归作者 **heartforestlab** 所有，自 2026 年起生效。
- 各平台接口返回的**视频数据、封面、元信息等知识产权**归对应平台及原作者所有。
- 本库与 B站、YouTube、TikTok、抖音、快手、微博等平台**无任何关联、授权或背书**。

### 2. 转载、引用与二次开发要求

1. **保留署名与出处**：以任何形式转载或引用本项目内容时，请**显著标注原作者 [@heartforestlab](https://github.com/heartforestlab)**，并**注明原始仓库出处**：`https://github.com/heartforestlab/video-api-hub`。
2. **保留版权声明**：不得删除或篡改本项目的版权声明与免责声明。
3. **衍生作品标注**：基于本项目修改的衍生作品，请标注「基于 video-api-hub 修改」并附原仓库链接。
4. **禁止冒充**：不得以本项目名义进行收费售卖，或声称获得官方授权。
5. **数据合规**：引用接口数据时请遵守各平台版权与使用条款，不得用于侵权用途。

> 代码许可为 **MIT**（见 [LICENSE](./LICENSE)），MIT 要求保留版权声明与许可文本；上述署名与出处为作者作为原作者的**明确请求与约定**。

### 3. 免责声明

- 本项目仅供个人学习与技术研究使用，**不构成任何商业授权或投资建议**。
- 使用本库产生的任何后果由使用者自行承担，作者不对数据准确性、可用性及由此产生的损失负责。
- 若相关平台认为本项目内容不当，请通过 Issue 联系，作者将及时处理。

## License

[MIT](./LICENSE) © 2026 heartforestlab

并附有重要说明：本库仅供个人学习与技术研究，不得用于侵犯版权或商业分发；各平台数据版权归平台所有，本库与各平台无关联或授权；涉及版权内容请通过官方渠道获取授权。
