# LW-07 本地媒体获取与下载

## 下载历史的首发主线集成复核

从 [#27](https://github.com/surface-user/StudyWorkbench/pull/27) 提取完整历史分页和刷新，在首发 `9c45726` 上验证。历史分页按空间及创建时间、任务 ID 锚定。默认列表继续优先显示活动任务，状态改变靠刷新读取。Windows Python 3.13.17 执行 `python -m pytest -q backend/tests/test_media_downloads.py`，11 项通过，退出 0。当前提交的 Flutter 和 Windows 检查由 CI 验证。

2026-11-05，用户授权持续推进直到额度用尽；按路线接续LW-06/09，人工及阶段验收继续待验。无子Agent。本任务仅本地实现/测试/自审，不要求本批提交或新PR，未授权推送/合并/发行。原始产物artifacts/lw07-20261105/；同任务重试继续本报告。

## 首批需求和设计

来源限定用户有权获取的直接HTTPS媒体文件，UI须明确权利确认；源质量仅原始文件，不解析站点、不登录、不处理DRM/播放列表或转码。首批只支持MP4/WebM/M4A，复用既有512MiB媒体预算、容器头校验和媒体资源身份。固定组件为现有CPython标准库http.client/ssl/socket/ipaddress，不引入yt-dlp/FFmpeg或额外依赖，既有FFmpeg样本生成器不随产品发行。

先实施有界传输，再接持久队列和普通UI，不能把传输模块当成已交付下载能力。目标固定受管目录、文件名由业务校验/ID生成，不提供HTTP任意目标路径。未来队列单worker/有界待办，进度/取消/重试/重启恢复、媒体去重和磁盘预算均须完成；新增表时追加迁移、LW-05全库覆盖/摘要核对及旧库保留，不提前登记不存在的接口。

传输边界：仅HTTPS/443、ASCII DNS域名（路径/query可编码中文），不接受凭据/fragment/控制字符；IPv4首批，DNS结果须全部为允许公网IPv4，限制答案数并将连接固定到已核地址，TLS证书/主机名校验和SNI仍用原域名。拒绝内网/loopback/link-local/保留/多播等，重定向每跳重新校验和固定，最多3次；不读取系统代理、cookies或业务令牌。IPv6/代理网络首批不支持，不冒充任意网络可用。

逐块写入和预算检查，不以Content-Length代替实际字节限制；拒绝压缩内容、歧义长度/传输编码、错误MIME/容器头。只在强ETag、精确206 Content-Range和已存长度一致时追加恢复；服务端返回200/版本变化时停止，旧部分不覆盖。取消/失败保留字节；普通日志/错误不含完整URL及query，签名URL只进入个人库（后续UI须说明全库未加密备份范围）。网络I/O每次有10秒超时，整体期限/不可取消DNS由固定工作子进程负责，尚未接入之前不视为已有限时产品任务。

依据现有技术栈及Python官方[HTTPSConnection](https://docs.python.org/3.13/library/http.client.html)、[TLS默认校验](https://docs.python.org/3.13/library/ssl.html)、[IP分类](https://docs.python.org/3.13/library/ipaddress.html)细化实现；使用3.12/3.13共有API，不采用最新文档中3.15新增参数。真实授权来源/错误网络/Windows播放和窗口验收按实际结果分列。

## 持久队列实施设计

0015新增media_download_jobs，空间/目标父目录复合约束、空间内request_id幂等；source_url/name/parent固定，进度/ETag/部分hash、attempt及结果分列。queued/running在启动时改interrupted，不自动联网；单worker、全库最多32待办。每次尝试使用独占ID路径，最终文件直接成为受管媒体原件，不复制/移动或覆盖；同空间完整hash相同且旧媒体实际字节有效时复用媒体身份，下载副本仍作为任务历史保留，不承诺释放空间。

固定子进程接stdin配置，不在命令行/错误中暴露URL；stdout受限进度/结果，父进程15分钟硬期限、取消先关闭stdin，2秒仍未响应才终止本任务所属子进程，以处理阻塞DNS/网络。进度附前缀hash；恢复只在文件实际长度/hash、强ETag及Range全符时追加。retry明确resume或restart；restart分配新attempt文件，旧字节不删。子进程/父进程崩溃导致进度和文件不符时拒绝resume，须显式重新开始。归档/目标移除、空间不足等停止，已存部分保留。

普通UI输入直链、文件名及权利确认，列表展示进度/暂停/断点重试/保留旧部分重新开始/打开完成媒体；不显示敏感query、不自动展开外部站点。API不接受目标路径、不注册Agent下载工具。迁移、离线备份schema/新表/部分文件、重启/取消/恢复/去重/失败/跨空间均须测试；最终退出仍含真实来源/窗口与用户验收。

## 实施与当前验证

传输、固定worker、持久业务队列及资源管理器普通入口已接入。0015保留既有表与数据，后台关闭下载子进程后才能整库备份；离线支持schema同步0015，ready任务的原件/结果节点媒体关系另验，暂停/未知部分照实际字节保留。生产恢复旧schema时发现只允许study-before-0014备份名的旧守卫，已改为严格匹配当前SUPPORTED_SCHEMA，未放宽未知文件拒绝规则。下载最终文件直接由媒体引用；去重复用身份但副本留存，不删除任务或旧部分。

自审补齐可验证完整断点的本地收尾（不再从EOF请求Range）、每块前缀hash、目标目录删除/归档检查、独占新attempt、已知总量按实际剩余磁盘预留；未知长度仍按512MiB。入库hash扫描有字节上限及取消检查。worker/父进程期限、无窗口创建和只终止所属子进程已有针对性测试，不能代替真实来源或浏览器播放。普通UI显式权利确认、相同参数断连重试复用request_id、关闭不取消任务、重启需手动恢复，来源移除不打开旧媒体；当前列表最多100条且优先进行中，历史仍保存在库中。

P=.venv/Scripts/python.exe，仓库根；Flutter命令在apps/desktop执行，D=D:/computer_work/Tools_work/flutter/bin/cache/dart-sdk/bin/dart.exe，F=D:/computer_work/Tools_work/flutter/bin/cache/flutter_tools.snapshot，入口D F --suppress-analytics。原始日志均在artifacts/lw07-20261105，后续测试使用新basetemp，不覆盖初次失败。

| 实际命令 | 退出码/结果 | 产物 |
|---|---|---|
| P -m pytest backend/tests/test_media_download_http.py -q --basetemp=.local/lw07-http-20261105-01 --junitxml=artifacts/lw07-20261105/http-01.xml | 0，47通过，2.15秒；传输第一版 | http-01.log/xml |
| P -m pytest backend/tests/test_media_download_http.py backend/tests/test_media_downloads.py backend/tests/test_spreadsheet_view.py -q --basetemp=.local/lw07-queue-20261105-01 --junitxml=artifacts/lw07-20261105/queue-01.xml | 0，87通过，12.18秒；含前缀篡改拒绝 | queue-01.log/xml |
| P -m pytest backend/tests/test_media_downloads.py -q --basetemp=.local/lw07-queue-20261105-02 --junitxml=artifacts/lw07-20261105/queue-02.xml | 1，6通过/1失败：测试误写manifest字段count，实际协议为rows | queue-02.log/xml |
| P -m pytest backend/tests/test_media_downloads.py backend/tests/test_backup_archive.py -q --basetemp=.local/lw07-queue-20261105-03 --junitxml=artifacts/lw07-20261105/queue-03.xml | 0，53通过，13.33秒；改正确字段，仍严格核对2行及恢复后字节/URL/关系 | queue-03.log/xml |
| P -m pytest backend/tests -q --basetemp=.local/lw07-backend-20261105-01 --junitxml=artifacts/lw07-20261105/backend-01.xml | 1，435通过/2失败，259.03秒；未来版本fixture仍用0015、生产恢复守卫仍写死0014 | backend-01.log/xml |
| P -m pytest backend/tests/test_media_downloads.py backend/tests/test_media_download_http.py backend/tests/test_backup_store.py -q --basetemp=.local/lw07-queue-20261105-04 --junitxml=artifacts/lw07-20261105/queue-04.xml | 1，71通过/1失败，39.13秒；未扩展权限运行时Windows mklink真实junction被拒绝，未删或跳过测试 | queue-04.log/xml |
| P -m pytest backend/tests -q --basetemp=.local/lw07-backend-20261105-02 --junitxml=artifacts/lw07-20261105/backend-02.xml | 0，440通过，242.76秒；扩展权限含junction；之后补完整断点/磁盘及目标移除检查，末轮另记 | backend-02.log/xml |
| D F --suppress-analytics test --no-pub test/media_download_dialog_test.dart | 0，2通过 | flutter-download-01.log |
| D F --suppress-analytics analyze --no-pub | 1，4处花括号info/1处冗余cast warning；单文件dart fix及移除冗余cast修正，待末轮 | analyze-01.log |

旧库迁移测试中的当前head/升级备份名由0014改0015，故障注入0014本身保持，未改旧断言为宽松范围；只读包测试仍保留schema0014作为向后兼容样本，未来版本拒绝样本改0016。ruff初次仅import排序，--fix后通过。Starlette/anyio旧warning保留，无新增运行依赖。

## 真实公网来源尝试与限制

使用已核CC0公开源：[Media.webm](https://commons.wikimedia.org/wiki/File:Media.webm)，作者SounDany18，页面版本oldid=1205920199，标明CC0 1.0、6501273字节、SHA1=e0c41415959164afa4584379fda17dec95616d95；原文件直链https://upload.wikimedia.org/wikipedia/commons/0/0f/Media.webm。仅作测试下载到Git忽略的隔离库，不转发/发布。尝试前Blender官方候选页面在web工具返回402，未将该工具错误当成站点付费或下载许可证明，改用上述可核来源。

P tools/check_learning_workbench.py --test-root .local/lw07-public-20261105-01 --download-url https://upload.wikimedia.org/wikipedia/commons/0/0f/Media.webm --expected-download-sha1 e0c41415959164afa4584379fda17dec95616d95退出1（public-flow-01.log）：实际任务failed，域名未解析到允许公网IPv4。只读诊断确认1个答案、all_global=false、benchmark_fake_ip_seen=true（198.18.0.0/15测试用地址），不记录实际本机/代理地址。保留防SSRF拒绝，没有改代理/DNS/证书设置或放行私网；这是当前网络环境与首批“不使用代理”范围限制，未取得真实公网下载或播放通过，整条恢复检查也因前置下载失败未执行。

该工具只在显式传公开无query URL及独立SHA1时增加下载/恢复验证，不进入默认pytest网络依赖；成功才设置public_download_and_restore_verified。签名私有URL不可作为此CLI测试参数。下载部分、故障、用户人工/阶段、实际窗口、发行/CI仍分列，任务继续进行中，未提交/推送/合并/发布。

## 当批末轮结果

后补完整断点收尾/剩余量磁盘检查/目标删除停止后，P -m pytest backend/tests -q --basetemp=.local/lw07-backend-20261105-03 --junitxml=artifacts/lw07-20261105/backend-03.xml退出0，442通过、237.13秒；这是后补预检标签之前的全套。随后LW-06修复统一添加对TXT/JSON/CSV/LOG/VTT/SRT/XLSX“无查看器”的旧提示，保留超预算/坏签名警告，P -m pytest backend/tests/test_resource_inspections.py backend/tests/test_readonly_text.py -q --basetemp=.local/lw06-inspect-20261105-02 --junitxml=artifacts/lw06-matrix-20261105/inspect-02.xml退出0，18通过、7.66秒（其中新增7项）；不将旧442冒充449项全套重跑。

Flutter全套参数同前述STUDY_ROOT，隔离STUDY_DATA_DIR分别.local/lw07-flutter-20261105-01/-02，flutter-full-01.log退出0、144通过；补600×450测试后flutter-download-02.log为2通过/1失败（底部RenderFlex溢出85像素），改成单一CustomScrollView/sliver表单和懒加载列表，flutter-download-03.log退出0、3通过，原断言保留。末轮D F test全套退出0、145通过（flutter-full-02.log），D F analyze --no-pub退出0/10.4秒（analyze-02.log），D F build windows --release --no-pub --dart-define=STUDY_DATA_DIR=D:/computer_work/project/StudyWorkbench/.local/lw07-window/data退出0/57.0秒（windows-01.log）。组件布局不代替真实DPI/中文IME窗口验收。

Q=.local/release-venv/Scripts/python.exe；Q -m PyInstaller --noconfirm --clean --distpath artifacts/lw07-20261105/frozen/dist --workpath artifacts/lw07-20261105/frozen/build artifacts/lw07-20261105/frozen/spec/study_backend.spec退出0，约147.9秒（frozen-01.log）。先确认新目标不存在，复用上一已核spec和固定依赖/metadata，不覆盖原dist。P tools/check_learning_workbench.py --exe artifacts/lw07-20261105/frozen/dist/study_backend/study_backend.exe --test-root .local/lw07-window --media-fixture artifacts/lw09-20261104/fixture.webm退出0（frozen-flow-01.log）：0015启动、XLSX转义/代理对、固定download worker拒绝HTTP并不回显敏感query、重启/整库恢复/源hash与SQLite行摘要一致；媒体仅导入，未公网下载/窗口播放。public_download_and_restore_verified/user_acceptance/phase_acceptance明确false。

Windows前端排除其旧backend后与本批冻结后端配成全新window-bundle，编译固定库.local/lw07-window/data；SHA256及固定目录保存在window-bundle-hashes.json，不碰个人配置或旧包。Computer Use重新list_apps无目标，sky.launch_app新包仍返回computer-use request timed out: launch_app，刷新list_windows目标0；无点击/键入，window-status.json记录。授权不缺失，不再盲重试，不将helper故障写成产品窗口通过或启动失败。

本批实现与自审完成，自动化边界如上；真实无代理公网TLS下载/Range/错误网络与媒体解码、普通窗口、用户/阶段、安装/干净机、独立审查和PR/CI仍待验。用户随后选择LW-08“先完善授权和审核，暂不接模型”，后续工作保持无模型/无远端，不据默认Ollama设计自动接入。


### 2026-11-06 网络前置复核

继续任务时只读重查socket.getaddrinfo(upload.wikimedia.org,443,AF_INET,SOCK_STREAM)，退出0；仍仅1个答案、all_public=false、benchmark_fake_ip_seen=true，摘要artifacts/lw06-native-20261106/public-dns-recheck.json。不再启动必然被同一门禁拒绝的完整公网流程，不改代理/DNS/证书或放行网段；原public-flow-01失败与公网下载/窗口待验保持。新Office包的本地媒体导入、download worker负面拒绝及整库恢复已在LW-06对应闭环复验，通过范围不包含公网下载或播放。

## 2026-11-12：LW-07a 下载完整历史分页

任务沿主 Agent 的并行调度进入 IN_PROGRESS；以 #23 的 2645366ca4f37cced53f41119ccebd732239a123 为父基线，独立目录 .local/goal-20261112/downloads。根工作区/个人库保持，后续提交独立草稿 PR，主 Agent 核验当前 head CI 和退出条件前维持 REVIEW；此处 REVIEW 为交付证据核验，代码审查仍按 ADR0014 暂缓，人工测试取消。

原界面仅列100条；直接将活动优先列表按offset连续翻页，会因完成/暂停后的排序移动而重复或漏掉历史。本切片保留默认API兼容，显式history=true按created_at倒序、id升序，newest_id校验同空间后限定首次时间/ID上界。复用offset/limit，无数据库迁移或新增依赖；不改传输、许可、来源权限或任务数据。上界不是事务快照：系统时钟回拨而产生的较早时间新任务可能进入范围，须显式刷新重新开始浏览，不声称覆盖这一快照语义。

普通UI每页50条，取51条判定下一页。自动轮询保留当前页/上界，显式刷新、创建成功与重新打开从第一页开始；加载期间禁重复翻页，翻页失败保留原页可重试，操作递增请求代次拒绝迟到轮询。列表加载错误与操作错误分开，目标移除仍拒绝打开，完整URL/query不渲染。调用方仅现有对话框和既有下载路由，无新导出/配置；API及学习契约对应段已同步。

### 实际验证与失败保留

工作目录为独立源码，Q为根.local/release-venv/Scripts/python.exe（3.13.17），P为根.venv/Scripts/python.exe（3.12），D为已安装Flutter SDK的bin/cache/dart-sdk/bin/dart.exe，F为同SDK的bin/cache/flutter_tools.snapshot。原始结果在本目录artifacts/lw07a，未纳入Git。

- Q -m pytest backend/tests/test_media_downloads.py -q：首轮默认临时目录权限失败11 errors，backend.xml保留；加basetemp首轮遗漏.local父目录，backend-rerun.xml保留。创建独立.local父目录后进入用例。
- 新历史夹具首轮用2026-11-12日期晚于本机UTC，插入新任务落在旧范围，断言失败；改为固定2000年旧历史。下一轮重启断言选了第二页的ID却在第三页查找，保留失败后改用明确第三页ID30，不降低125项唯一/全集断言。backend-rerun02/03.xml保留。
- Q -m pytest backend/tests/test_media_downloads.py -q --basetemp=.local/lw07a-test04 --junitxml=artifacts/lw07a/backend-rerun04.xml：退出0，11通过。Q -m ruff check backend tools：退出0，全量通过。
- P -m pytest backend/tests/test_media_downloads.py -q --basetemp=.local/lw07a-p312 --junitxml=artifacts/lw07a/backend312.xml：11通过、JUnit无失败；同一命令单元后接D analyze错误相对路径使单元退出1，该路径错误不当作静态检查通过，另在apps/desktop执行检查。
- flutter pub get --offline：受SDK缓存锁文件写权限阻断，停止本任务会话后使用D F --no-version-check pub get --offline。依赖解析成功但本机插件symlink支持检查退出1；未改系统Developer Mode、上游库或锁文件，后续--no-pub组件测试实际可运行。
- D format lib/media_download_dialog.dart test/media_download_dialog_test.dart：退出0，两文件格式化。
- D F --no-version-check test --no-pub test/media_download_dialog_test.dart --reporter expanded：首轮5通过/1失败，测试ensureVisible将刷新文本贴近被裁边缘，真实tap未命中；改居中滚动等待后原断言保持，flutter-target.txt保留。第二轮退出0，6通过，flutter-target02.txt。
- 新增后端2项覆盖125条、同时间ID顺序、状态变化/新插入/重启、私有URL不出响应、跨空间/缺失/非法边界、分页预算及Origin拒绝。新增Flutter3项覆盖123条、第三页/末页/返回、失败原页保留、轮询当前页、重开/显式刷新重置、迟到轮询/关闭与重复翻页禁用。原暂停/恢复/重新开始/目标移除、600×450布局和幂等创建测试保留通过。

完整桌面/当前head CI另核，不用专项数代替；人工窗口/播放未执行。LW-07整体及DL-01公网证据是独立任务，不据历史分页交付标记整个下载能力完成。历史失败/下载原件/attempt保持。

### LW-07a 本地完整回归

D F --no-version-check analyze --no-pub：退出0，无问题，101.6秒，analyze.txt。初次完整test未传STUDY_ROOT/STUDY_DATA_DIR，188通过/5跳过/3备份对话框失败（缺测试根导致选择路径校验未完成），flutter-full.txt保留。给独立源码新建.venv目录链接至既有Q环境，不修改依赖；设PYTHONPATH为该源码backend，在apps/desktop运行D F --no-version-check test --no-pub --dart-define=STUDY_ROOT=<独立源码绝对路径> --dart-define=STUDY_DATA_DIR=<独立源码>/.local/flutter-full02 --reporter expanded：退出0，196全通过、45秒，包含真实后端备份恢复/配置/管道退出，flutter-full02.txt。未改失败测试或降低断言。

最终D format --output=none --set-exit-if-changed lib test integration_test首次指出新增居中滚动行未格式化，退出1；按原格式器修正后退出0，87文件0变化。仅空白修正，不重复功能测试；当前head CI继续执行全套。此切片仍REVIEW，等待独立PR和主Agent验收，Windows本地发行构建未重跑，由当前head CI验证。
## 固定 FFmpeg 源码离线准备

从 [#61](https://github.com/surface-user/StudyWorkbench/pull/61) 移植 DL-03b1 的固定 FFmpeg 9.0.2 源码验证及解包。工具以固定的归档字节数和 SHA-256 验证归档，校验成员路径、数量与展开大小，匹配固定源码提交的四个关键文件。完整读取并核对解包树后才生成验证快照。复验失败保留部分文件及错误，供诊断。

| 命令或操作 | 结果 |
| --- | --- |
| `python -m ruff check tools/prepare_ffmpeg_component.py backend/tests/test_ffmpeg_component.py` | 退出 0 |
| `python -m pytest -q backend/tests/test_ffmpeg_component.py` | 初次 26 项通过、1 项跳过、1 项 Windows 联接夹具权限失败，退出 1。在独立测试目录以允许建立联接的权限原样重跑，27 项通过、文件符号链接权限不足跳过 1 项，退出 0。 |
| `python tools/prepare_ffmpeg_component.py prepare-source --package <固定归档> --directory <新目录>` | 退出 0，实际准备 10399 个源码文件。 |
| `python tools/prepare_ffmpeg_component.py verify-source --package <固定归档> --directory <已准备目录>` | 退出 0，文件树和快照摘要均一致。 |

独立复核确认最终文件核对失败时保留部分内容，且不会生成快照。历史签名证据保留在 #61，本轮使用固定摘要验证归档。工具未运行配置脚本、构建二进制或安装组件。实际编译选项及对应源码随 #67 和最终分发范围审查。

## 2026-12-02 受管 MP4/M4A 静态预检

从 [#73](https://github.com/surface-user/StudyWorkbench/pull/73) 的 `ec9afd6` 提取静态解析和只读媒体 API，基于当前主线 `3aa9594`。入口按同空间媒体 ID 和预期 SHA-256 绑定原件。在现有查看并发预算内读取受管导入文件或已入库的下载尝试，复核实际摘要和文件身份，仅返回声明的轨道和编解码器。媒体哈希和结构扫描共用 30 秒协作限时，最终文件检查后再次核对截止时间。现有导入、播放器及 Range 保持原兼容性；接口能力见 [API 契约](../../../docs/api-spec.md)。

在独立工作树运行自动化，原始结果留在忽略的 `artifacts/20261202-media-preview`。两套环境与当前后端锁中 70 个包版本一致。Python 3.12.7 使用现有测试解释器，冻结包使用独立 CPython 3.13.17。

| 命令或操作 | 结果 |
| --- | --- |
| `python -X utf8 -m pytest -q backend/tests/test_media_inputs.py -k completed_metadata_scan` | 原实现退出 1，错过截止时间仍返回成功。补丁后同一断言纳入专项通过。 |
| `python -X utf8 -m pytest -q backend/tests/test_media_inputs.py backend/tests/test_media_library.py backend/tests/test_media_download_http.py backend/tests/test_media_downloads.py backend/tests/test_api_errors.py` | Python 3.12.7 和 3.13.17 各 120 项通过，退出 0。初轮各 119 项通过，1 项因沙箱禁止创建 Windows 联接而失败。使用允许创建联接的独立测试目录原样复跑，联接拒绝及文件留存断言通过。 |
| `python -m ruff check backend tools`、`git diff --check` | 退出 0。 |
| `packaging/windows/build-backend.ps1 -Python <固定 CPython 3.13.17>` | 退出 0，48 个冻结业务模块与源码一致。 |
| `python -X utf8 tools/check_api_errors.py --test-root .local/api-source-media`，及加 `--exe dist/study_backend/study_backend.exe --test-root .local/api-frozen-media` 的独立运行 | 源码和冻结版各退出 0，各 47 项及 26 个独立错误关联 ID。实际 HTTP 验证重启、受管媒体摘要和只读性、结构化错误、权限及旧媒体 Range。 |

下载来源回归使用合成媒体和受控传输替身，媒体发布、查询和静态检查经过现有业务入口。此次验证覆盖结构声明。实际解码、原生探测、桌面入口和新 PR 的远端 CI 仍另行核验。

复审后在打开前检查最终路径的 `lstat` 文件类型，同时保留打开后的 `fstat`。新增目录夹具将 `open` 替换为失败断言。用 `-k nonregular_source` 在修复前复现进入 `open`，退出 1。补丁后上述五套用例在 Python 3.12.7 和 3.13.17 各通过 121 项，退出 0。Ruff 和 Git 空白检查通过。源码与重新构建的冻结包各重新通过 47 项 HTTP 检查和 26 个关联 ID，48 个冻结业务模块与源码一致。复跑日志和 JUnit 保存在同一忽略的产物目录，文件名带 `r2`。
