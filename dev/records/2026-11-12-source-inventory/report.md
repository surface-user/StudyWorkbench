# 源码锁文件 SBOM 和漏洞查询

从 [#25](https://github.com/surface-user/StudyWorkbench/pull/25) 与 [#32](https://github.com/surface-user/StudyWorkbench/pull/32) 独立提取锁文件 SBOM 与公共漏洞库查询工具。使用首发主线 `9c45726` 的 Python 和 Dart 锁文件。常规应用业务离线运行，只有发行人员显式运行查询工具时访问漏洞库。

Windows Python 3.13.17 的专项 `python -m pytest -q backend/tests/test_source_sbom.py backend/tests/test_source_vulnerabilities.py` 77 项通过，Ruff 退出 0。用固定的 Syft 1.57.1 运行 `tools/source_sbom.py`，匹配 136 个源锁组件，退出 0。运行 `tools/source_vulnerabilities.py`，收据显示实际查询 135 项、无返回匹配、排除 9 项，状态码为 3，表示扫描范围仍不完整；外层 PowerShell 命令报告非零。完整查询和生成的 SBOM 保留在本地。最终 Windows 成品仍需要从实物重新生成清单及复扫。
