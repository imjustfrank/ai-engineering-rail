# 语言包接口

每个受信任的包位于 `language-packs/<lang>/`。CLI 只从插件安装目录加载 Python 代码。

- `runner.py` 注册与目录同名的 LANG，声明 IDE_RULE_FILES、REVIEW_EXTENSIONS、REVIEW_FILES。扩展名带点，配置名用文件名。
- `detect(project_dir)` 识别项目。`run_format(project_dir, resources_dir, *, write)` 与 `run_check(project_dir, resources_dir)` 返回整数退出码。必查项失败或无法运行必须返回非零。可选项说明未运行原因。
- `check_test_diff(diff_text)` 返回违规字符串列表。CLI 分别传入项目内已暂存和未暂存的零上下文 Git 差异。
- `resources/Makefile.tpl` 与工具默认配置供初始化使用。尊重项目原有文件。混合项目的公共目标委托给 CLI。
- `checklist.md` 只包含工具难以判断的专项风险。通用流程由 rail-review 维护。

新增语言时补识别、门禁、测试防篡改和混合差异用例。安装器不为语言包注册 Skill。
