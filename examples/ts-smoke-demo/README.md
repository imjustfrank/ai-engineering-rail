# TypeScript 任务状态机

验证输入与状态迁移。禁止阻塞卡直接启动，必须先明确重置。

在本目录中执行以下命令。先将仓库的 `bin/` 加入 PATH，工具版本要求见 [仓库说明](../../README.md)。

```sh
npm ci
make build test
make check
make review
```

临时副本分别返回非法类型和错误状态。前者应由 tsc 阻止，后者应触发 Vitest 的阻塞场景。 在插件根目录运行 `uv run pytest -q tests/test_e2e.py` 可以自动演练。故障仅写入临时副本，修复后必须再次通过。
