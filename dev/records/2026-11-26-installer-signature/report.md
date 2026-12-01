# Windows 基础版验签工具

从 [#85](https://github.com/surface-user/StudyWorkbench/pull/85) 和 [#130](https://github.com/surface-user/StudyWorkbench/pull/130) 提取只读验签入口和测试，基于首发主线 `9c45726`。核对冻结后端或成品安装器的 SHA-256、Windows 信任结果、固定签名者和时间戳证书。冻结后端兼容入口与安装器入口保持各自的文件名要求。

独立评审通过这两份脚本和测试。Windows Python 3.13.17 执行 `python -m pytest -q backend/tests/test_backend_signature.py`，4 项通过，退出 0。真实 Windows SDK 签名的测试样本覆盖正确身份、内容变更、错误身份和缺少外层安装器。Ruff 和 Git 差异检查均退出 0。正式安装器的签名与同一文件摘要仍需在发行时核对。
