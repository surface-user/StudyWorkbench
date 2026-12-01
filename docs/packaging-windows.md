# Windows构建、安装与数据

## 发行版本

发布验签使用 `packaging/windows/verify-release-signature.ps1` 核对最终安装器的文件摘要、Windows 信任结果、发布方及时间戳证书。冻结后端入口为 `packaging/windows/verify-backend-signature.ps1`。[验签工具记录](../dev/records/2026-11-26-installer-signature/report.md)

仓库根目录 `pubspec.yaml` 的 `version` 是唯一版本来源，格式为 `主版本.次版本.修订号+构建号`。首版为 `1.0.0+1`，GitHub 标签为 `v1.0.0`。Windows 应用及安装器都从根版本读取版本名和构建号。

正式发版前同步 GitHub 标签，然后执行 `python scripts/release.py prepare` 校验根版本和既往标签。首版维持 `1.0.0+1`。后续小改动和修复可用 `prepare --bump patch` 推进修订号，新功能可用 `--bump minor`，大版本变更可用 `--bump major`。三种方式均将上次正式构建号加一。版本名和构建号都必须高于之前的正式版。此命令只检查或更新根版本，正式标签和发布在发行门槛通过后执行。

## 当前已实现

可对单次冻结后端调用 `tools/export_frozen_file_sbom.py`，用同次覆盖报告和 Python 来源证据导出文件路径、哈希及库身份。交付范围和复验命令见[文件清单记录](../dev/records/2026-11-20-patched-backend-sbom/report.md)。

构建基线Flutter/Dart、独立CPython3.13.17/PyInstaller onedir、Inno Setup portable工具、app-local CRT和WebView2离线安装器；不打包开发Anaconda。版本/来源/许可见[依赖](dependencies.md)。

仓库根先执行packaging/windows/prepare-tools.ps1验证固定下载SHA256/签名并建立.local/release-venv，再执行packaging/windows/build-release.ps1。构建从pubspec.yaml读取版本，写全新staging，收集Python/Dart/Flutter/native许可证、文件hash与PE依赖。Windows构建串行；只能交付配套前端data/app.so与冻结backend，不能只拿exe或旧runner后端。

编译安装器前核对暂存文件路径集合和 SHA-256，拒绝链接或重解析点、非 x64 入口及包含本地安装路径的 Python 包元数据。校验失败时停止编译并保留暂存目录。可选组件继续按各自加载域核对。

固定 CPython 3.13.17 的 `libcrypto-3.dll`、`libssl-3.dll`、`libffi-8.dll` 在暂存时按仓库的来源清单逐件核对。三份 DLL 齐备且匹配时，将两份对应许可原文写入 `licenses/_native/cpython-native-3.13.17/`，并在 `build-inventory.json` 记录 `native_license_texts`。部分 DLL、摘要冲突或已有许可字节不匹配会拒绝构建。发行校验从来源清单独立复验暂存字节和记录。完整许可、分发义务、漏洞与发行状态仍分别验证。

可选LibreOffice26.8.1组件以prepare-office-runtime.ps1 -Package <固定MSI> -Destination <新目录>管理镜像解包，不注册系统安装或关联。build-release.ps1默认不带组件；显式-OfficeRuntime <已核目录>才经tools/stage_office_runtime.py复制清单/许可并校验。拒绝覆盖现有组件目录。历史清单19417文件/约1.47GiB（不含MSI/清单），体积属于当时固定版本；默认主包不增加此组件。

后端相对安装根定位组件，仅启动环境可用STUDY_OFFICE_RUNTIME指定可信绝对路径，HTTP不接受转换器路径/命令。完整核验运行时会增加耗时，90秒限制只约束引擎执行。

安装与数据目录分离。每用户安装默认LocalAppData/Programs/StudyWorkbench，安装器允许选择目录。数据由Known Folder定位：普通进程LocalAppData/StudyWorkbench/data，低完整性进程LocalAppDataLow；已有明确配置/同profile旧m0库优先。配置定位LocalLow并兼容旧LocalAppData设置，具体见[ADR0006](adr/0006-default-user-storage.md)。首次自动用默认/已保存位置，选择入口位于设置/失败恢复；不因权限失败静默切空库。

数据迁移：保存页面/释放WebView→停写和后端→本地路径/空间/非嵌套/空目标校验→SQLite backup和文件复制→hash/数量/逻辑内容/integrity/外键检查→原子配置切换→重启确认。失败保留旧数据/配置和目标现场，不伪装跨卷原子move，不执行破坏性downgrade。卸载无个人数据删除规则，默认保留学习资料。

## 规划中

自动升级/完整回滚产品流程、下载/转码组件、正式签名发行按专项实施。FFmpeg须先锁定实际构建开关与LGPL/GPL/nonfree及来源义务；本地生成样本不等于可随产品分发。开发机可用 `tools/prepare_ffmpeg_component.py` 离线验证并解包固定的 FFmpeg 9.0.2 源码。来源校验、两条命令和剩余发行条件见[下载记录](../dev/records/2026-11-05-lw07-downloads/report.md#固定-ffmpeg-源码离线准备)。

## 待验证

实际setup安装/升级/卸载、无Python/无WebView2干净机、普通用户/中文空格路径、睡眠和硬件矩阵、完整传递依赖许可/SBOM/漏洞/代码签名仍待验。编译出setup、本机清单检查、专项冻结通过不代替它们。发布和合并必须取得对应授权。

本机历史测试包路径与hash仅在[任务报告](../dev/README.md)记录，不在本指南维护多个“最新”入口；本轮未生成或替换测试包。
### 可选 Temurin 离线开发工具

`tools/prepare_java_runtime.py` 接收固定 Temurin JRE Windows x64 ZIP，验证完整摘要并解包到新目录，生成逐文件清单。可用 `tools/temurin_sources.py --help` 查看对应 JRE、源码、构建脚本和两份发行元数据输入。工具均只读取提供的归档，不安装或执行 Java。基础安装器继续排除 JRE。Office 增强包的组件配置、签名、再分发义务与实际安装验证随增强包审查。
