# 回放一条候选规则

从插件根目录运行。任务文件参考 [JSON 示例](./resources/ablation_tasks.example.json)。把其中的提交、测试路径和命令替换为目标项目真实值。仅使用可信的任务与命令，Git 工作区隔离文件修改，无法隔离外部服务。

```sh
python3 skills/prune/scripts/prompt_audit.py "$PROJECT"
python3 skills/prune/scripts/ablation_eval.py --repo "$PROJECT" --tasks "$TASKS" \
  --prompt-file AGENTS.md --remove-text "$RULE" --runner-cmd "$RUNNER" --json
```

RUNNER 为用户指定的本地命令模板，可引用 `{prompt}`、`{task_id}` 和 `{workdir}`。每次运行使用独立 worktree。先运行任务，再从 done_commit 取回指定测试，最后执行 verify_cmd。

逐例通过变失败时保留规则。数据不完整、执行器异常、测试恢复失败、基线零通过或候选仍有未解决失败时调查。仅在无回退且候选全部通过时建议删除。不得消融安全锁。未来扩展见 [M5](../../docs/M5-evaluation.md)。
