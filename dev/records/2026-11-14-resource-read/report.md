# R6-01 本地资料读取授权

从 [#58](https://github.com/surface-user/StudyWorkbench/pull/58)、[#63](https://github.com/surface-user/StudyWorkbench/pull/63)、[#64](https://github.com/surface-user/StudyWorkbench/pull/64)、[#74](https://github.com/surface-user/StudyWorkbench/pull/74) 和 [#77](https://github.com/surface-user/StudyWorkbench/pull/77) 提取资料授权、PDF/Office 单页及路径边界回归。沿用 [#66](https://github.com/surface-user/StudyWorkbench/pull/66) 的空间隔离：先核对受管路径所属空间，再解析或打开原件、工作副本和已就绪预览。保留当前主线 API 错误响应形状。单页文字通过固定子进程读取，普通资料确认 UI 另行交付。

Windows Python 3.13.17 运行 `python -m pytest -q backend/tests/test_resource_grants.py backend/tests/test_resource_pdf.py backend/tests/test_analysis_context.py backend/tests/test_analysis_review.py`。首次 95 项通过，Windows 目录联接夹具创建因沙箱拒绝退出 1。使用支持本地临时联接的测试目录原样复跑，96 项通过，退出 0。Ruff 和差异检查退出 0。当前提交 CI 与独立评审用于集成交付。人工测试按 ADR 0013 取消。
