# 复习策略的离线回放

从 [#133](https://github.com/surface-user/StudyWorkbench/pull/133) 和 [#137](https://github.com/surface-user/StudyWorkbench/pull/137) 提取复习策略的历史评价工具。只读打开指定学习库和工作空间，按明确的时区与截止点比较一次作答之前已可见的成绩。两种规则共享同一分母，报告版本分组和排除原因。

独立评审先确认系统时钟回拨会让旧工具选错最后的评分，也可能丢掉追加顺序更早但时间晚于截止点的上一份作答。修正后先按时间筛选评分，再取最后追加的评分。时间可能颠倒的前序作答保留为不确定证据。

Windows Python 3.13.17 执行 `python -m pytest -q backend/tests/test_review_policy_replay.py`，八项通过，退出 0。新增两项回归覆盖评分和作答时钟回拨，已有测试继续核对真实合成学习库的只读访问。Ruff 与 Git 差异检查退出 0。
