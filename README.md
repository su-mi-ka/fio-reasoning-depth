# fio-reasoning-depth

場面ごとに推論の深さ（`none` / `high` / `max`）を決めて、モデルへ渡す引数に混ぜる小さな層です。
**環境変数が一つも無ければ、渡した引数をそのまま返します**（何も変わりません）。

Pick a reasoning depth per scene and merge the matching model arguments — only when configured.
With no environment variables set, it returns the very same object you passed in.

自律エージェント「フィオ」の中で使っている部品を、そのまま切り出した物です。

## 既定の表

| 場面 | 深さ |
|---|---|
| boot / greeting | none |
| dialogue / contemplation / idle / tool / unknown | high |
| deep | max |

## 環境変数

- `FIO_REASONING_BY_SCENE` … 表の上書き（例 `dialogue=high,deep=max,greeting=none`）。知らない語は無視します。
- `FIO_REASONING_KWARGS_{NONE,HIGH,MAX}` … OpenAI 互換の器へ混ぜる `extra_body`（JSON）。深く混ぜます。
- `FIO_REASONING_EFFORT_{NONE,HIGH,MAX}` … Anthropic の `output_config.effort`。置き換えます。

```python
import reasoning_depth as 深
kwargs = 深.差し込む({"temperature": 0.7}, "openai", 場面="deep")
```

例（vLLM・Qwen 系の思考の切替）:

```
FIO_REASONING_KWARGS_NONE={"chat_template_kwargs": {"enable_thinking": false}}
FIO_REASONING_KWARGS_HIGH={"chat_template_kwargs": {"enable_thinking": true}}
```

器ごとの引数名は、器が来てから実測で決めてください。ここには焼いていません。

## テスト

```
pip install -e .[dev]
pytest
```

依存はありません（標準ライブラリだけ）。

## License

MIT
