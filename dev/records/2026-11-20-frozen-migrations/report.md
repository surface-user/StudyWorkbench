# 首发冻结后的迁移文件与请求边界回归

首发主线 `9c45726` 已经收录 [#107](https://github.com/surface-user/StudyWorkbench/pull/107) 的迁移源码收录和内容核对，并固定 [#40](https://github.com/surface-user/StudyWorkbench/pull/40) 的 Starlette 版本。本项带入两份草稿验证范围中缺少的专项回归。冻结版本文件校验保留，迁移比较提取为可直接检测的函数。

Windows Python 3.13.17 运行 `python -m pytest -q backend/tests/test_api.py backend/tests/test_frozen_migrations.py`，16 项通过，2 项依赖弃用警告，退出 0。覆盖迁移无缓存、额外缓存、缺失、字节变更，及异常 Host 与 Origin 的业务接口保护。使用首发实际冻结后端执行 `tools/check_frozen_sources.py`，40 个模块与源代码一致，退出 0。使用同一后端执行 `tools/check_backend_lifecycle.py`，真实后端的边界、启动、退出、追加、重启及搬迁检查通过，退出 0。Ruff 与 Git 差异检查均退出 0。
