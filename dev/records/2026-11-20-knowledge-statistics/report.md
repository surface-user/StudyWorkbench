# 知识点题数、掌握数与错题数

题目协议允许一个知识点在同一题内出现多次。原统计按标签出现次数累加，导致一题贡献多个题数、掌握数或错题数。现在按「科目、知识点、题目」计数，题目原文、标签顺序和作答历史保留。

## 自动验证

`python -m pytest backend/tests/test_learning.py backend/tests/test_learning_records.py backend/tests/test_question_protocol.py backend/tests/test_question_files.py -q` 在两个受支持的 Python 版本各通过 82 项，退出 0。新增用例通过普通导入和作答接口检查重复标签、同名跨科目标签及独立知识点。修复前同一用例退出 1，记录保留。Ruff 通过。

用旧 Windows 后端导入两道各带两次相同标签的题，一道答错，另一道连续答对三次，统计返回题数 4、掌握数 2、错题数 2。用 `packaging/windows/build-backend.ps1` 重建后端，48 个业务模块核源通过。对同一测试数据库启动新后端并再重启一次，两次均通过 HTTP 得到题数 2、掌握数 1、错题数 1，四次作答与题目原有标签均完整。该修复只涉及统计读取。知识点自定义分类、关系编辑和复习评价仍由后续任务处理。

## 首发主线集成复核

从 [#109](https://github.com/surface-user/StudyWorkbench/pull/109) 提取统计修复和专项回归，基于首发主线 `9c45726`。审查核对了普通统计入口、科目与知识点的排序以及题目快照。去重只用于统计聚合，既有题目标签顺序保留。

Windows Python 3.13.17 在主线候选上运行 `python -m pytest -q backend/tests/test_learning.py backend/tests/test_learning_records.py backend/tests/test_question_protocol.py backend/tests/test_question_files.py`，82 项通过，2 项依赖弃用警告，退出 0。上述两份变更 Python 文件的 Ruff 校验和 `git diff --check` 均退出 0。当前候选的 Windows 构建和完整自动化由 PR CI 核对。人工测试按 ADR 0013 取消。
## M3-03b 目录规划移植

将原草稿 [#111](https://github.com/surface-user/StudyWorkbench/pull/111) 的[知识点目录设计](../../../docs/knowledge-catalog.md)移植到当前主线。目录、关系、接口和迁移仍为规划。现有统计继续按科目与文本标签计算，历史作答仍指向当时的确认版。本次交付仅含文档。

执行 `python -m pytest -q backend/tests/test_learning.py backend/tests/test_learning_records.py backend/tests/test_learning_scale.py`，39 项通过，3 项在读取本机测试后端监听归属时报 Windows 拒绝访问，退出 1。以独立样本目录原样重跑这 3 项均通过，退出 0。未访问个人库，未执行已取消的人工测试。
