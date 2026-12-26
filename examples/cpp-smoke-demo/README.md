# C++20 有界任务队列

按容量接受任务，取出时保持先进先出。零容量、空队列、溢出、释放后重用都有测试。

在本目录中执行以下命令。先将仓库的 `bin/` 加入 PATH，工具版本要求见 [仓库说明](../../README.md)。

```sh
cmake --version
make test
make check
make review
```

在临时副本将容量判定从 `>=` 改为 `>`。预期编译成功，CTest 报告 zero capacity 失败。 在插件根目录运行 `uv run pytest -q tests/test_e2e.py` 可以自动演练。故障仅写入临时副本，修复后必须再次通过。
