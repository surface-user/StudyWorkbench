# 单页 PDF 双栏文字预览

2026-12-02 从主线 `3aa9594695952aed22946077dcf0a89fe55e87a1` 重建原 #76 的单页双栏文字预览。入口绑定当前空间、未移除的资料节点和托管 PDF 的 SHA-256，同页文字和坐标按可见 CropBox 计算。重复行保留。旋转、跨栏文字、跨栏图形和不能判断的行序返回不可用。

2026-12-02 在 Windows 隔离检出目录运行以下检查。使用首发的 CPython 3.13.17 锁定环境，另用本机 CPython 3.12.7 检查专项，两个环境均使用 PDFium 封装 `pypdfium2 5.14.0`。

| 实际命令 | 退出码 | 结果 |
|---|---|---|
| `python -B -m ruff check backend tools` | 0 | 静态检查通过 |
| `python -B -m pytest -p no:cacheprovider --basetemp .local/pdf-columns-3-13 --junitxml artifacts/pdf-columns-3-13.xml backend/tests/test_pdf_columns.py backend/tests/test_document_files.py backend/tests/test_word_outline.py backend/tests/test_document_merge.py` | 1 | 初次未建立临时目录的父级；一个坐标断言未把 Helvetica 降部计入 |
| `python -B -m pytest -p no:cacheprovider --basetemp .local/pdf-columns-3-13-retest --junitxml artifacts/pdf-columns-3-13-retest.xml backend/tests/test_pdf_columns.py backend/tests/test_document_files.py backend/tests/test_word_outline.py backend/tests/test_document_merge.py` | 0 | 49 项通过，覆盖源文件与数据库保持、两种偏移页框、重复文字、旋转、跨栏矢量与图像及原有文档流程 |
| `python -B -m pytest -p no:cacheprovider --basetemp .local/pdf-columns-3-12 --junitxml artifacts/pdf-columns-3-12.xml backend/tests/test_pdf_columns.py` | 0 | 13 项通过 |
| `python -B tools/check_document_workers.py` | 0 | 实际源码子进程验证双栏顺序，既有整篇 Word 和 PDF 样本仍通过 |

冻结后端复用同一个探针，当前候选尚未执行冻结构建和当前提交 CI。此次交付范围为后端只读 API；OCR、PDF 分块、裁图拆题、确认入库和桌面入口继续各自跟踪。
