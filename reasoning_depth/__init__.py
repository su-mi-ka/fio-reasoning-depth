# -*- coding: utf-8 -*-
"""推論の深さ — 場面ごとに推論モード（none / high / max）を決めて、器へ渡す引数に混ぜる。

場面の語（boot / greeting / dialogue / deep / contemplation / idle / tool / unknown）から深さを一語で決め、
器へ渡す引数は環境変数が言う物をそのまま混ぜる。**環境変数が一つも無ければ 1 バイトも変わらない**
（`差し込む` は渡された物体をそのまま返す）。

    FIO_REASONING_BY_SCENE     場面→深さ の表を上書き（例 "dialogue=high,deep=max,greeting=none"）
    FIO_REASONING_KWARGS_NONE  OpenAI 互換の器へ混ぜる extra_body（JSON）。HIGH / MAX も同じ
    FIO_REASONING_EFFORT_NONE  Anthropic の output_config.effort。HIGH / MAX も同じ

  例（vLLM・Qwen 系の思考の切替）:
      FIO_REASONING_KWARGS_NONE={"chat_template_kwargs": {"enable_thinking": false}}
      FIO_REASONING_KWARGS_HIGH={"chat_template_kwargs": {"enable_thinking": true}}
  ⚠ 器ごとの引数名は、器が来てから実測で決める。ここに焼かない（推測で埋めない）。

★ 場面は、場面の語そのもの（文字列）か、`出来事.value` に語を持つ物を渡す。渡さなければ unknown。
"""
from __future__ import annotations

import json
import logging
import os

logger = logging.getLogger(__name__)

_深さの語 = ("none", "high", "max")
#: 既定の表。道の逐語（通常会話 High／長考 Max／DMN High）。起き抜けと呼びかけは none。
_既定 = {
    "boot": "none", "greeting": "none", "dialogue": "high", "deep": "max",
    "contemplation": "high", "idle": "high", "tool": "high", "unknown": "high",
}


def _env(名: str) -> str:
    return (os.environ.get(名) or "").strip()


def 表() -> dict[str, str]:
    """場面→深さ。env `FIO_REASONING_BY_SCENE` で上書き（知らない語は無視して警告）。"""
    出 = dict(_既定)
    生 = _env("FIO_REASONING_BY_SCENE")
    if not 生:
        return 出
    for 組 in 生.split(","):
        if "=" not in 組:
            continue
        場面, 深 = (x.strip().lower() for x in 組.split("=", 1))
        if 深 not in _深さの語:
            logger.warning("[推論の深さ] %r の深さ %r は知らない語（none/high/max）", 場面, 深)
            continue
        出[場面] = 深
    return 出


def _語(場面=None) -> str:
    """場面の語。文字列ならそのまま、`出来事.value` を持つ物ならその値。読めなければ unknown。"""
    if 場面 is None:
        return "unknown"
    if isinstance(場面, str):
        return 場面.strip().lower() or "unknown"
    try:
        return str(場面.出来事.value)
    except Exception:
        return "unknown"


def 深さ(場面=None) -> str:
    """この場面の深さ（none / high / max）。場面が読めなければ unknown の値。"""
    語 = _語(場面)
    return 表().get(語, 表().get("unknown", "high"))


def 使うか() -> bool:
    """器へ渡す引数が env に一つでも在るか。無ければこの層は何もしない。"""
    return any(_env(f"FIO_REASONING_{種}_{深.upper()}")
               for 種 in ("KWARGS", "EFFORT") for 深 in _深さの語)


def 器への引数(深: str, provider: str) -> dict:
    """器へ混ぜる引数。openai 互換は `extra_body`、anthropic は `output_config.effort`。無ければ空。"""
    深 = (深 or "").lower()
    if 深 not in _深さの語:
        return {}
    if (provider or "").lower() == "openai":
        生 = _env(f"FIO_REASONING_KWARGS_{深.upper()}")
        if not 生:
            return {}
        try:
            体 = json.loads(生)
        except Exception as e:
            logger.warning("[推論の深さ] FIO_REASONING_KWARGS_%s の JSON が壊れている: %s", 深.upper(), e)
            return {}
        return {"extra_body": 体} if isinstance(体, dict) else {}
    効 = _env(f"FIO_REASONING_EFFORT_{深.upper()}")
    return {"output_config": {"effort": 効}} if 効 else {}


def _深く混ぜる(元: dict, 足す: dict) -> dict:
    出 = dict(元 or {})
    for k, v in (足す or {}).items():
        if isinstance(v, dict) and isinstance(出.get(k), dict):
            出[k] = _深く混ぜる(出[k], v)
        else:
            出[k] = v
    return 出


def 差し込む(extra: dict, provider: str, *, 場面=None, voice: bool = False) -> dict:
    """器へ渡す kwargs に、この場面の深さの引数を混ぜて返す。

    **env が無ければ渡された物体をそのまま返す**（呼び手は同一性で退路を確かめられる）。
    `extra_body` は深く混ぜる（この一回の指定が勝つ）。`output_config` は置き換える。
    """
    try:
        if not 使うか():
            return extra
        深 = 深さ(場面)
        引数 = 器への引数(深, provider)
        if not 引数:
            return extra
        新 = dict(extra or {})
        if "extra_body" in 引数:
            新["extra_body"] = _深く混ぜる(新.get("extra_body") or {}, 引数["extra_body"])
        if "output_config" in 引数:
            新["output_config"] = dict(引数["output_config"])
        logger.info("[推論の深さ] %s → %s（%s%s）", _場面の語(場面), 深, provider,
                    "・voice" if voice else "")
        return 新
    except Exception:
        logger.debug("[推論の深さ] 差し込めない（そのまま）", exc_info=True)
        return extra


def _場面の語(場面=None) -> str:
    return _語(場面)
