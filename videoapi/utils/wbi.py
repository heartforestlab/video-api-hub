"""Bilibili WBI 签名工具。

B 站部分 Web 接口（playurl、WBI 版评论、椒享/空间等）要求对查询参数做 WBI 签名：
1. 从 ``/x/web-interface/nav`` 的 ``wbi_img`` 里取 img_url / sub_url 的 key；
2. 按固定的 MIXIN_KEY_ENC_TAB 重排后取前 32 位得到 ``mixin_key``；
3. 参数按 key 排序、过滤特殊字符、拼上 wts 再对 (query + mixin_key) 做 MD5 得到 ``w_rid``。
"""

from __future__ import annotations

import hashlib
import time
import urllib.parse
from typing import Any

MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
]


def get_mixin_key(orig: str) -> str:
    """把原始 img_key + sub_key 按固定顺序重排成 32 位 mixin_key。"""
    return "".join(orig[i] for i in MIXIN_KEY_ENC_TAB)[:32]


def enc_wbi(params: dict[str, Any], mixin_key: str, *, wts: int | None = None) -> dict[str, Any]:
    """返回追加 ``wts`` 与 ``w_rid`` 之后的参数副本。"""
    params = dict(params)
    params["wts"] = int(time.time()) if wts is None else wts
    params = dict(sorted(params.items()))
    # 过滤 value 中的 !'()* 等特殊字符（B 站签名规则）
    query = urllib.parse.urlencode(
        {k: str(v).translate(str.maketrans("", "", "!'()*")) for k, v in params.items()}
    )
    params["w_rid"] = hashlib.md5((query + mixin_key).encode()).hexdigest()
    return params
