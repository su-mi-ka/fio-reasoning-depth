# -*- coding: utf-8 -*-
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

import reasoning_depth as 深


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in list(__import__("os").environ):
        if k.startswith("FIO_REASONING_"):
            monkeypatch.delenv(k, raising=False)


def test_環境変数が無ければ同じ物体を返す():
    extra = {"temperature": 0.2}
    assert 深.差し込む(extra, "openai", 場面="deep") is extra
    assert 深.使うか() is False


def test_既定の表():
    assert 深.深さ("dialogue") == "high"
    assert 深.深さ("deep") == "max"
    assert 深.深さ("greeting") == "none"
    assert 深.深さ(None) == "high"            # unknown
    assert 深.深さ("知らない場面") == "high"


def test_出来事のvalueを持つ物も読める():
    場面 = SimpleNamespace(出来事=SimpleNamespace(value="deep"))
    assert 深.深さ(場面) == "max"


def test_表の上書きと知らない語(monkeypatch):
    monkeypatch.setenv("FIO_REASONING_BY_SCENE", "dialogue=max, deep=none, idle=ふかい, 壊れた")
    assert 深.深さ("dialogue") == "max" and 深.深さ("deep") == "none"
    assert 深.深さ("idle") == "high"          # 知らない語は無視して既定のまま


def test_openai互換はextra_bodyを深く混ぜる(monkeypatch):
    monkeypatch.setenv("FIO_REASONING_KWARGS_MAX", json.dumps({"chat_template_kwargs": {"enable_thinking": True}}))
    元 = {"extra_body": {"chat_template_kwargs": {"x": 1}, "top_k": 20}}
    新 = 深.差し込む(元, "openai", 場面="deep")
    assert 新["extra_body"] == {"chat_template_kwargs": {"x": 1, "enable_thinking": True}, "top_k": 20}
    assert 元 == {"extra_body": {"chat_template_kwargs": {"x": 1}, "top_k": 20}}   # 元は変えない


def test_anthropicはoutput_configを置き換える(monkeypatch):
    monkeypatch.setenv("FIO_REASONING_EFFORT_HIGH", "high")
    新 = 深.差し込む({"output_config": {"effort": "low"}}, "anthropic", 場面="dialogue")
    assert 新["output_config"] == {"effort": "high"}


def test_壊れたJSONは混ぜない(monkeypatch):
    monkeypatch.setenv("FIO_REASONING_KWARGS_HIGH", "{壊れ")
    extra = {"a": 1}
    assert 深.差し込む(extra, "openai", 場面="dialogue") is extra
