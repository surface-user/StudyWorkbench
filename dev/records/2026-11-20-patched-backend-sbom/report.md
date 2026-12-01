# 冻结后端文件清单

从 [#100](https://github.com/surface-user/StudyWorkbench/pull/100) 移植文件级 CycloneDX 导出器。旧版 970 项制品清单在原草稿保留。本工具以一个实际冻结后端、该目录的覆盖报告和同批 Python 来源证据作为输入，核对目录指纹、文件哈希、报告摘要和声明的源码版本后导出。每条文件相对路径单独记哈希。同内容的不同路径各保留一项。

报告仅覆盖物理文件与来源证据中的 PyPI 和 NuGet 库身份，标记组成不完整、源码版本未独立认证。原生来源、第三方授权、依赖边和完整发行范围用各自证据核对。导出不复制构建主机路径，输出路径须位于冻结目录外。

## 复验

```shell
python tools/export_frozen_file_sbom.py --payload <实际冻结目录> --coverage <同次覆盖报告> --origins <同次来源目录> --output <新的清单文件>
```

首发保留快照 `9c45726a2a6519fcafed0295f378b6bd1a338fed` 实跑退出 0，得到 974 项文件、56 个 PyPI 库及 1 个 NuGet 库，输出 SHA-256 为 `8de9b5006757e52af9e3dcc6e1f2bf06dc2627e7d32c16b71c856497b5182f88`。使用固定的 CycloneDX 1.6 JSON Schema 和本地引用校验，通过独立逐文件哈希比对。真实输出及核对输入留在本机。

Python 3.12.7 首轮执行 `python -m pytest -q backend/tests/test_frozen_file_sbom.py backend/tests/test_frozen_sbom.py backend/tests/test_frozen_python_members.py backend/tests/test_frozen_python_origins.py`，132 项通过，退出 0。独立评审发现数字版本会生成无效记录，已补字符串校验与回归，重跑专项目标和真实导出均退出 0，摘要保持一致。Ruff 与 Git 差异检查通过。
