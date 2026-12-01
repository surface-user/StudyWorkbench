# 深目录复制超限后的回执

任务 20261126-2036-000，关联 [#106 的失败运行](https://github.com/surface-user/StudyWorkbench/actions/runs/44703950267)。Windows CI 在深度超限用例等待 15 秒后仍未得到终态。该次日志没有后台线程快照，无法据此确定当时耗时的全部原因。

在同一份 33 层测试目录上，从普通资源复制接口提交任务，记录复制线程发出的 SQLite 写事务。旧版已加入 33 个目录，却将这 33 个目录又逐一记为失败，漏记实际超限的子目录。修复后，目录与成功回执原子写入，第一次超限时记录对应条目并停止遍历。已登记的目录和原文件保留。

| 同一用例 | 修复前 | 修复后 |
|---|---:|---:|
| 成功加入的目录 | 33 | 33 |
| 失败回执 | 33 | 1 |
| 复制线程写事务 | 101 | 36 |

首次运行新增断言在旧实现退出 1，明确显示首个失败条目指向父目录。修复后，在 Python 3.12 和 3.13 各运行 `python -m pytest backend/tests/test_explorer.py backend/tests/test_resource_removal.py -q`，各 32 项通过。两个预算用例在最终改动上另跑，各 2 项通过，计数有重叠。首次受限环境执行时 Windows 目录联接夹具创建失败，随后在支持创建真实联接的环境中复验。原 15 秒断言、取消检查和复制预算均保留。

`ruff check backend tools` 及 `python tools/export_question_schema.py --check` 均退出 0。完整日志留在本地。交付以本分支 PR 的当前 CI 为准。

## 首发主线集成复核

从 [#114](https://github.com/surface-user/StudyWorkbench/pull/114) 提取复制线程和回归，基于首发主线 `9c45726`。复核普通资料复制入口、失败终态和回执写事务。深度、节点及字节预算仍沿用现行规则，目录节点与对应成功回执在同一事务写入。

在 Windows Python 3.13.17 上执行 `python -m pytest -q backend/tests/test_explorer.py`。第一次 26 项通过，1 项因沙箱拒绝创建临时 Windows 目录联接而失败，退出 1。在允许创建临时联接的隔离测试目录原样重跑，27 项通过，退出 0。针对变更文件的 Ruff 和差异检查均退出 0。相关产品人工测试按 ADR 0013 取消。
