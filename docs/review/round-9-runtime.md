# 第九轮集成验证 · 调用目标失效和应用恢复

[English](round-9-runtime.en.md) · [PR 原始记录](round-9.md) · [逐行审查](ledger.tsv) · [第八轮](round-8.md)

合入 [PR #10](https://github.com/YHYxxc/AOTC-NG/pull/10) 后，固定清单中有 **63/120** 款在 Android 16 QPR2 和 17 上都执行了 ARM64 代码并从后台正常恢复，比第八轮增加 5 款。10 款在两个系统上都能观察到功能点击后画面变化并恢复。番茄畅听通过两边的播放器检查，哔哩哔哩仍未验证视频播放。

## 运行时和验证版本

| 代号 | 内容 | libaotc.so 的 SHA-256 前 12 位 |
|---|---|---|
| C | 第八轮主线 `d07253b` | `9590d1c88223` |
| D | [缓存 CPU 探测](https://github.com/2026March7th/AOTC-NG/actions/runs/53283858332)，[上次构建](https://github.com/2026March7th/AOTC-NG/actions/runs/53246127467)的桥摘要相同 | `bf81a226a108` |
| P | [固定工具链重建 PR 原始源码](https://github.com/2026March7th/AOTC-NG/actions/runs/53284832869)，未加集成补丁 | `2d0ce4d85751` |
| G | [集成构建](https://github.com/2026March7th/AOTC-NG/actions/runs/53285161324)，对应 `c5ca2cd` 的运行时和仓库预构建 | `ebf9f079b21a` |

[合并提交](https://github.com/YHYxxc/AOTC-NG/commit/ab1297e)保留了作者的四个提交。原包 `4cbd9972e4bc` 与作者清单一致，使用的链接器与 CI 不同，未能复现相同字节。P 和 G 均使用 NDK 26.3.11579264、ScarletNX `0f247545850ba123ba0e30045d08fa2c74bbc99e`。G 的 103 个预构建文件与 CI 整包一致。升级后请重新预编译，旧分派策略的对象不能供新版 `load-only` 使用。

- **直接调用和尾跳转**。跳转先查询分派表，撤销 ELF 页上的入口后，已有调用方也能看到替换目标。稀疏对象保留失效标记。`hybrid` 还跟踪来宾通过 libc 建立的私有可执行文件映射。共享可执行文件映射和原始 SVC 文件执行请求仍被拒绝。详见[混合模式范围](../HYBRID.md)。
- **系统接口**。保留作者的系统库解析、`stpcpy` 和 `wcstol` 改动。集成时在读取控制消息长度前验证整个头部，Android 上交给 Bionic 在目录流锁内复制 `readdir_r` 结果，接入 LP64 `utimensat`。ARM64 测试检查越界指针、长度溢出、目录结束、时间戳、无效描述符及字符串末尾地址。
- **编译成本**。每个编译线程缓存上一次所在 CPU 的硬件能力。探测前后观察到 CPU 变化或获取 CPU 失败时不写缓存。每次重新应用 ABI 和禁用掩码并保留 `errno`。这项改动不缓存动态分派结果。
- **APK 和 JNI**。[三套系统](https://github.com/2026March7th/AOTC-NG/actions/runs/53288709067)在 API 30、36.1、37.0 上验证了 APK 内 ARM64 库、JNI、NativeActivity 和代码页。私有文件的第二页执行得到 42，切为可写并修改后得到 43，重新映射原文件又得到 42。`static` 和 `load-only` 拒绝动态执行。修复了卸载检查失败仍可能返回上一步 42 的探针错误。[16 QPR2 正反测试](https://github.com/2026March7th/AOTC-NG/actions/runs/53289398812)先通过正常流程，再请求不存在的卸载符号，确认测试失败。

**三版直接对照**。[同一测试](https://github.com/2026March7th/AOTC-NG/actions/runs/53290335098)在两个系统分别按 C、PR 原包、G 的顺序运行，使用 C 版 I/O 夹具和 `3927850` 的调用探针。入口在另一个按 16 KiB 对齐的 ELF 页中。调用方执行一次直接调用和一次尾跳转，把两个返回值编码为 `100 × 直接调用 + 尾跳转`。初始均为 4141。把目标从 41 改为 42 并恢复执行权限后，C 连续两次仍为 4141，PR 原包和 G 均连续两次为 4242。[全部六组结果](../measurements/round-9-rewrite.tsv)包含旧版断言失败，两次失败均符合复现预期。

## 固定 120 款应用宝应用

[原清单](../../tests/store/daily120.tsv)按版本和 SHA-256 固定。每版 34 个分组，在隔离的 x86-64 模拟器上各用 4 个虚拟 CPU，允许公网访问。使用 `hybrid`、预编译和计数器。以下数字按应用计，每列分母均为 120。“两边均满足”只统计在两个系统上分别通过的同一个包。

| G 的实测条件 | 16 QPR2 | 17 | 两边均满足 |
|---|---:|---:|---:|
| 进入前台 | 99 | 97 | 96 |
| 记录到点击，含同意弹窗 | 70 | 73 | 70 |
| 点击过功能控件 | 13 | 14 | 12 |
| 进入后台后原进程恢复，无崩溃、无 ANR | 70 | 71 | 65 |
| 恢复且确认执行 ARM64 | 68 | 69 | 63 |
| 另有功能点击后至少 2% 的像素变化 | 10 | 13 | 10 |
| 确认 ARM64、恢复且完成预设导航路线 | 2 | 4 | 2 |

ARM64 执行要求安装 ABI 为 `arm64-v8a`，且 AOT 和 JIT 分派数之和大于零。动图和加载状态都可能改变像素。导航按控件和目标页面另行判断。两边都完成的是小白 PDF 的本地文件与书架往返、书法字典大全的发现、精选和楷书筛选。不能把这 10 款都列为核心功能通过。

| 版本与原始证据 | ARM64 恢复，16 / 17 | 双系统恢复且执行 ARM64 | 崩溃，16 / 17 | ANR，16 / 17 | 缺测，16 / 17 |
|---|---:|---:|---:|---:|---:|
| [C](../measurements/daily-d07253b.tsv) | 66 / 64 | 58 | 15 / 14 | 12 / 11 | 8 / 5 |
| [D 首测](../measurements/daily-3ec79f5.tsv) · [补测](../measurements/retry-3ec79f5.tsv) · [操作](../measurements/actions-3ec79f5.tsv) | 65 / 72 | 61 | 15 / 16 | 11 / 9 | 5 / 5 |
| [G 首测](../measurements/daily-c5ca2cd.tsv) · [补测](../measurements/retry-c5ca2cd.tsv) · [操作](../measurements/actions-c5ca2cd.tsv) | 68 / 69 | 63 | 15 / 13 | 11 / 12 | 7 / 5 |

[D 首测](https://github.com/2026March7th/AOTC-NG/actions/runs/53283330557)与 [G 首测](https://github.com/2026March7th/AOTC-NG/actions/runs/53286353780)各有 240 个分配项。[D 补测](https://github.com/2026March7th/AOTC-NG/actions/runs/53286476054)和 [G 补测](https://github.com/2026March7th/AOTC-NG/actions/runs/53289455478)各只补了 18 个缺测且无已知崩溃或 ANR 的分配项。G 的补测也记录了 1 次崩溃和 1 次 ANR。最终仍有 8 个固定链接下载失败、2 个缺进程标识、1 个缺日志、1 个安装失败。崩溃和 ANR 可以在同一项出现，G 有 3 项重叠。

限定 C 和 G 均完整的 112 / 115 组，ARM64 恢复分别从 66 到 68、64 到 69。16 QPR2 有 6 款新增、4 款失去恢复，17 有 6 款新增、1 款失去恢复。G 驱动额外识别一种番茄弹窗，并将哔哩哔哩的界面等待时间从 8 秒调到 14 秒。各次运行的网络内容和宿主调度也会变化，不能把差值全部归于运行时。

有完整计数的 114 / 116 组中，G 的静态分派占比分别为 85.045% / 92.245%，动态调用的链接命中率为 95.636% / 93.243%。这是按分派次数汇总，包含动态代码。直接调用经过分派表后，计数范围也变了。不能据此推算 ELF 指令覆盖率或 CPU 时间占比。

[48 组崩溃或 ANR 的证据](../measurements/round-9-failures.tsv)按包和系统列出。23 组 ANR 中有 12 组启动超时、10 组输入超时和 1 组服务超时，22 组取得主线程栈。`fault_cluster.py` 未发现符合旧版 `0xc` 读故障条件的墓碑，无法据此认定全部根因已消除。8 组出现 `NO_CODE`。其中快看漫画、驾考宝典和搜狐视频在 16 QPR2 均指向 `linker64+0x18f8f0`，在 17 均指向 `linker64+0x19bff0`。报告脚本之前只接受以 `.so` 结尾的名称，现已单独保留系统链接器的相对偏移。另两组来自 Faceu，未解析到平台偏移。下一步优先定位这三款应用共有的跨模块调用，并把 Keep 的启动时间拆分到编译、动态执行和 JNI。

[跨版本核对的 24 条记录](../measurements/round-9-no-code.tsv)来自 C、D、G 三版，每版均为同四款应用的八个系统分配项。按故障进程和线程回看最后一条 `[LOAD]` 事件，快看漫画和搜狐视频均为 `enter libmsaoaidsec.so`，驾考宝典为 `enter libxloader.so`，Faceu 为 `OK libmetasec_ml.so`。同一系统的加载阶段、库名和已知平台偏移在三版之间保持一致。该组现象早于 PR #10。最近一次加载记录只能帮助选择复现时机，无法确认实际调用方。不要按宿主偏移硬编码跳转。

在上述五组首测和补测产物各自的解压目录运行 `python3 tests/store/fault_cluster.py evidence misses.tsv --no-code`，其中 `evidence` 指包含 `store-*` 的目录。C、D 首测、D 补测、G 首测、G 补测应分别得到 8、8、0、7、1 条。按桥摘要、系统和包名与每日清单核对。驱动最多记录前 20 条应用错误，这五组每个分配项最多 16 条。

## 哔哩哔哩和爱奇艺的加载等待

为检查加载时间与故障的关系，我们保留了三版中所有观察到 `libmsaoaidsec.so` 开始加载的[189 个分配项](../measurements/round-9-loads.tsv)，包括成功样本。按应用进程与系统线程配对 `[LOAD] enter` 和 `OK`。C 有 51/61 组、D 有 53/63 组、G 有 54/65 组全部加载完成。其余 31 组在记录结束前均未见 `OK` 或 `FAIL`，也没有部分完成的分配项。

在三版每日清单中按 `dynamic_calls=59` 且 `dynamic_builds=51` 筛选，所得分配项与这 31 组完全相同。计数是应用级累计值，不能归入单个库。这是本轮数据中的关联，不能用作运行时判断条件。

- 这 31 组中，快看漫画和搜狐视频共 12 组出现上文的系统链接器偏移，什么值得买 6 组离开应用。爱奇艺和爱奇艺极速版共 12 组 ANR，加载线程的采样栈均含 `pthread_join`。另 1 组是 G 的哔哩哔哩 16 QPR2 测试。
- 哔哩哔哩该次采样中，主线程停在协议点击后的 `DefaultGripper.trigger`。3 个工作线程等待同一个 `java.lang.Runtime` 监视器，持锁线程在 `Runtime.nativeLoad`，其最近一次加载尚未返回。不能确认主线程直接依赖这 3 个线程。另一次 G 的 17 对照中，同名库的初始化栈经过 `miss` 和 `signals_fault`。该次运行还出现过其他进程的超时，不能据此解释所有 ANR。
- 下一步在隔离测试中记录初始化的起止、等待对象和重复信号次数。保留成功加载的应用作对照，逐项核实等待是否随修复消失。

复核时按桥摘要、API、包名、版本和分片关联首测与补测后的每日清单。原始日志按驱动的进程归属匹配，`stack_dumps` 只统计该线程加载期间的 `[ART] DumpJavaStack` 事件。对未完成加载的线程，用进程号和系统线程号关联 ANR 工作线程样本。`join_sample` 记录栈中是否出现 `pthread_join`，`runtime_waiters` 只统计同时匹配进程、ART 持锁线程和监视器标识的等待者。缺少可核对的栈或监视器时保留 `-`。

## 应用专项

- **Jump 3.30.47**。C 和 D 在两个系统上都记到崩溃，G 两边都记录了功能点击、画面变化和恢复。[独立的四款应用复测](https://github.com/2026March7th/AOTC-NG/actions/runs/53287710497)先用原厂 NDK Translation，再用 G，Jump 两边均再次恢复。[这 16 条记录](../measurements/round-9-controls.tsv)按固定顺序采集，不能用于速度排名。NDK 没有 AOTC 计数器。
- **番茄畅听 6.8.6.32**。两套系统都记录了本应用的音频活动、暂停、继续、后台音频和恢复。暂停前播放器位置分别前进 6,323 和 7,122 毫秒。复算同时核对真实播放控件和同一次测试的全部条件。翻译操作也必须有输入、结果和无错误记录，两边均未通过。
- **哔哩哔哩 9.24.0**。G 在 16 QPR2 等待焦点事件 5,003 毫秒后超时，主线程栈含 `DefaultGripper.trigger`。17 上只记录到同意弹窗和恢复。两边都没有视频播放证据。WPS 两边均恢复，未验证编辑保存。Edge 两边均 ANR，腾讯视频离开应用。
- **文件和字符串接口**。[单独补齐两个符号](https://github.com/2026March7th/AOTC-NG/actions/runs/53284706072)后，[双系统复测](https://github.com/2026March7th/AOTC-NG/actions/runs/53285514911)未再记录对应的 `utimensat` 和 `stpcpy` 缺口。[猫眼恢复，摩托范失焦](../measurements/round-9-symbols.tsv)。G 上猫眼两边都记录到功能点击后画面变化。摩托范在 16 QPR2 仍有一次 `strlen+17` 读取空指针，调用来自 `hle_pass`。独立复测时两种桥都出现离开应用或失焦。百度在 16 QPR2 首测出现 `PAGAnimator.nativeFinalize` 超时，复测恢复失败，根因未定。
- **KOReader v2026.07.1**。[D](../measurements/round-9-reader-D.tsv)、[P](../measurements/round-9-reader-P.tsv)、[G](../measurements/round-9-reader-G.tsv)在两个系统均匹配打开文档、连续翻页、返回、菜单及后台恢复的九帧。G 分别记录 25,300,827 和 25,396,905 次静态分派，JIT 分派和补编均为零。仅覆盖固定离线文档。
- **小白 PDF 5.13.0**。[四次独立运行](https://github.com/2026March7th/AOTC-NG/actions/runs/53290014798)使用四核 AVD，按 1、2、3、2、后台恢复后的 2、3 页校验后返回书架。G 两边均通过，阅读进程新增 735,317 / 780,356 次 ARM64 分派。原厂 NDK 组在 16 QPR2 发生 OpenCV 空图像异常，17 的第一页摘要不匹配。[含失败项的页面摘要](../measurements/round-9-pdf.tsv)各配置只有一次，历史结果有波动。

## Keep 和动态编译

Keep 在 G 两边均启动超时，独立复测中 NDK 均恢复。16 QPR2 首测的主线程栈经过 `GetMethodShorty`，独立复测的两份栈都经过 `host_features` 和 `sched_getcpu`。栈采样不能确定耗时占比。

1. [容量试验](https://github.com/2026March7th/AOTC-NG/actions/runs/53284881452)把 D 的动态入口上限和哈希桶从 4,096 / 2,048 提到 8,192 / 4,096。[八条记录](../measurements/round-9-hot.tsv)中 Keep 的动态构建数分别从 1,788,012 降到 977,661、从 163,578 降到 141,141，仍全部 ANR。Top Widgets 均恢复但未找到控件。各组宿主不同，未采用额外容量。
2. [同机对照](https://github.com/2026March7th/AOTC-NG/actions/runs/53289234950)在四个虚拟 CPU 报告相同特性的模拟器内，用每线程只探测一次的诊断版本 H 与 G 比较。两版每次都从干净镜像开始，16 QPR2 先跑 G，17 先跑 H。[12 条记录](../measurements/round-9-uniform.tsv)中 Keep 四次都超时。17 上 G 的 Top Widgets 和哔哩哔哩恢复，H 分别崩溃和超时。没有证据支持取消迁移检查，H 未随包发布。

## 调用成本

[C 与 G](https://github.com/2026March7th/AOTC-NG/actions/runs/53285757941)和 [P 与 G](https://github.com/2026March7th/AOTC-NG/actions/runs/53286734750)分别在每个系统的一台临时宿主上运行。随机选择首发版本，第二对逆序。每次保留 14 轮，每轮普通调用 200 万次。稳态取两次运行各去掉前两轮后的 24 个样本中位数。1,536 条可写页指令的首轮只有两个样本，不能代表应用冷启动。

| 版本与系统 | 1,536 条指令首轮，毫秒 | 复用稳态，微秒 | 静态调用线程时间，纳秒/次 |
|---|---:|---:|---:|
| C → G · 16 QPR2 | 390.703 → 82.819 | 132.414 → 111.243 | 2.230 → 3.130 |
| C → G · 17 | 118.300 → 27.583 | 155.887 → 182.571 | 4.003 → 6.421 |
| P → G · 16 QPR2 | 78.685 → 32.119 | 121.000 → 121.231 | 4.212 → 4.247 |
| P → G · 17 | 69.859 → 33.400 | 140.694 → 143.728 | 3.676 → 3.361 |

[两版主线计时](../measurements/round-9-calls-cg.tsv)显示首次生成动态代码加快，静态调用线程时间在两套系统均增加。17 的稳态复用也变慢。[固定直接调用策略的 P/G 计时](../measurements/round-9-calls-pg.tsv)中静态调用的墙钟时间分别从 6.308 到 7.806、从 3.948 到 3.594 纳秒。两版的四个静态对象在八次运行中[名称和摘要均一致](../measurements/round-9-objects-pg.tsv)。这些测试包含静态、双向跨界、动态互调、可写页补丁和复用，未关闭自修改代码检查。

## 四方计算对照

每版的每个系统使用同一台 Intel 宿主和同一镜像，随机排列四种模式，每种从清空数据的双核模拟器启动。图像平滑、整数、双精度、128 位向量、内存、zlib、μ-law、多线程和 JNI 各运行 12 次。每次核对计算结果和两种计时，前两次预热。下表为九项墙钟时间中位数比值的几何平均，**小于 1 表示 AOTC 耗时更短**。每版 864 条计时。不同版本不保证同一台宿主。

| 构建和系统 | AOTC / 原生 x86-64 | AOTC / NDK Translation | AOTC / Houdini |
|---|---:|---:|---:|
| C · 16 QPR2 | 1.1398 | 0.5477 | 1.3021 |
| C · 17 | 1.5191 | 0.8711 | 1.1657 |
| D · 16 QPR2 | 1.3421 | 0.5001 | 0.7794 |
| D · 17 | 1.1452 | 0.7128 | 0.8994 |
| G · 16 QPR2 | 1.1683 | 0.4895 | 1.3505 |
| G · 17 | 1.2706 | 0.7470 | 0.8445 |

G 对原生的吞吐量估计分别为 85.6% 和 78.7%。G 在 16 QPR2 比 Houdini 多用 35.1% 的时间，在 17 少用 15.6%。两套系统各有五项比单项较快的对照翻译器慢超过 10%，其中双精度分别慢 165.19% 和 177.88%。按调用线程 CPU 时间对比 Houdini，几何平均值为 1.0424 和 0.9724。**未达到接近原生或全面领先的目标。** 缺少图形、完整媒体解码、应用冷暖启动、功能响应及三轮稳定性对照，以上数字只适用于这些计算任务。

将九项各自轮流去掉一次，只用于检查结论对样本的敏感性。G 在 Android 17 上对 Houdini 的八项耗时比范围为 0.7277–1.0067，对 NDK Translation 为 0.6350–1.0126。两组上限均来自去掉 JNI 项，这一项连续调用 50,000 次 `GetArrayLength`。在 16 QPR2 上对 Houdini 的范围为 1.2413–1.4814。正式结果均保留全部九项。

- [C 计时](../measurements/round-9-four-C.tsv) · [宿主和顺序](../measurements/round-9-four-C-info.tsv) · [应用](../measurements/round-9-four-C-apps.tsv) · [第八轮运行复算](https://github.com/2026March7th/AOTC-NG/actions/runs/53246041051)
- [D 计时](../measurements/round-9-four-D.tsv) · [宿主和顺序](../measurements/round-9-four-D-info.tsv) · [应用](../measurements/round-9-four-D-apps.tsv) · [16 QPR2](https://github.com/2026March7th/AOTC-NG/actions/runs/53284276026) · [17](https://github.com/2026March7th/AOTC-NG/actions/runs/53283619496)
- [G 计时](../measurements/round-9-four-G.tsv) · [宿主和顺序](../measurements/round-9-four-G-info.tsv) · [应用](../measurements/round-9-four-G-apps.tsv) · [16 QPR2](https://github.com/2026March7th/AOTC-NG/actions/runs/53286532261) · [17](https://github.com/2026March7th/AOTC-NG/actions/runs/53288981394)

[G 首次运行](https://github.com/2026March7th/AOTC-NG/actions/runs/53286384329)的 16 QPR2 宿主未通过 Intel 检查，未开始测试。17 原生组的向量和内存样本 7 的线程时间均为零。保留此次的 [432 条计时](../measurements/round-9-four-G-invalid37.tsv)与 [12 条应用记录](../measurements/round-9-four-G-invalid37-apps.tsv)，不计入有效组，整组重跑。Houdini 取自[固定版本](https://github.com/YHYxxc/vendor_intel_proprietary_houdini/commit/95e26fc3b261e480761c5e3994467131cef0e2f4)，只在获许可的临时环境使用，未随项目分发。

独立应用对照只覆盖 Keep、Top Widgets、番茄畅听和哔哩哔哩，不回填日用矩阵。G 对照中，AOTC、NDK、Houdini 在 16 QPR2 分别恢复 2、1、3 款，在 17 各恢复 2 款。哔哩哔哩六次都出现 ANR。番茄畅听 16 QPR2 的 AOTC 组进度为零，未通过，17 通过。**双系统日用矩阵中两次成功不能证明稳定播放。**

## 复算与审查

在完整克隆的仓库根目录执行。复算可核对计数、结果一致性、时长和对象摘要。原始挂载、截图与应用日志依赖有保留期限的 CI 产物，公开数据不含 APK、设备路径和返回地址。

```sh
m=docs/measurements
python3 tests/store/replay_daily.py "$m/daily-d07253b.tsv" "$m/daily-c5ca2cd.tsv" \
    --retry - "$m/retry-c5ca2cd.tsv" --dispatch
for build in 3ec79f5 c5ca2cd; do
    python3 tests/store/interactions.py "$m/daily-$build.tsv" "$m/actions-$build.tsv" \
        --retry "$m/retry-$build.tsv"
done
for build in C D G; do
    python3 tests/store/suite.py "$m/round-9-four-$build.tsv" --replay
done
python3 tests/store/call_bench.py "$m/round-9-calls-cg.tsv" --long --reuse
python3 tests/store/call_bench.py "$m/round-9-calls-pg.tsv" --long --reuse \
    --objects "$m/round-9-objects-pg.tsv"
python3 scripts/review.py --check --verify-history
```

本次集成新增的[审查记录](ledger.tsv)在当前版本覆盖 20 个文件的 3,187 行。按[当前清单](inventory.tsv)累计 30,721 / 40,397 行（76.05%），第八轮为 27,968 / 39,766。只计匹配当前 Git 对象的行区间，故低于 PR 当时的覆盖率。上游依赖和无源码二进制未计入。上游[运行时检查](https://github.com/YHYxxc/AOTC-NG/actions/runs/53289968446)和[预构建流水线](https://github.com/YHYxxc/AOTC-NG/actions/runs/53291020610)分别通过 6 项和 5 项检查。上游在 `bb1ca6c` 重建，解压后 103 个文件的内容和权限均与 G 的测试包一致。两次打包的顺序和时间戳不同。上游 `prebuilt.zip` 的 SHA-256 为 `6cecd6bca1b7c15edaab48aef1702a2bcba4878450a306afa514f00b1e77861c`。
