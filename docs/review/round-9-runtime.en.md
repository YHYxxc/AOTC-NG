# Round 9 integration · Target invalidation and app recovery

[中文](round-9-runtime.md) · [Original PR results](round-9.en.md) · [Review ledger](ledger.tsv) · [Round 8](round-8.en.md)

After [PR #10](https://github.com/YHYxxc/AOTC-NG/pull/10), **63 of 120 apps** executed ARM64 and resumed cleanly on both Android 16 QPR2 and 17, up five from round 8. Ten of those also changed the screen after a feature tap on both images. Fanqie passed the player checks on both. Bilibili video playback remains unverified.

## Builds and changes

| Build | Contents | First 12 digits of the bridge SHA-256 |
|---|---|---|
| C | Round 8 mainline `d07253b` | `9590d1c88223` |
| D | [Cached CPU probes](https://github.com/2026March7th/AOTC-NG/actions/runs/53283858332), same bridge digest as the [previous build](https://github.com/2026March7th/AOTC-NG/actions/runs/53246127467) | `bf81a226a108` |
| P | [PR sources rebuilt with the pinned toolchain](https://github.com/2026March7th/AOTC-NG/actions/runs/53284832869), before integration fixes | `2d0ce4d85751` |
| G | [Integrated build](https://github.com/2026March7th/AOTC-NG/actions/runs/53285161324), runtime and checked-in binaries from `c5ca2cd` | `ebf9f079b21a` |

The [merge](https://github.com/YHYxxc/AOTC-NG/commit/ab1297e) preserves the author's four commits. The submitted bridge `4cbd9972e4bc` matched its manifest. Its linker differed from CI and the rebuild was not byte-identical. P and G use NDK 26.3.11579264 and ScarletNX `0f247545850ba123ba0e30045d08fa2c74bbc99e`. All 103 files in the G prebuilt match the CI package. Regenerate prepared objects before using `load-only` after upgrading the dispatch policy.

- **Direct and tail calls** look up their targets in the dispatch table so existing callers can see replacements after an ELF page is invalidated. Sparse objects retain the stale map. In `hybrid`, private executable file mappings made through guest libc are tracked. Shared executable file mappings and raw SVC requests to execute files remain unsupported. See [runtime scope](../HYBRID.en.md).
- **System interfaces** retain the submitted system library lookup, `stpcpy` and `wcstol`. Integration checks the entire control header before reading its size, uses Bionic's locked `readdir_r` copy on Android and routes LP64 `utimensat`. ARM64 tests cover out-of-range pointers, length overflow, directory EOF, timestamps, invalid descriptors and string end pointers.
- **Compilation** caches hardware features for the last CPU on each compiler thread. A failed CPU query or observed migration during probing prevents publication. Each call applies live ABI and feature masks and preserves `errno`.
- **APK and JNI** tests [on API 30, 36.1 and 37.0](https://github.com/2026March7th/AOTC-NG/actions/runs/53288709067) exercised in-APK ARM64 libraries, JNI, NativeActivity and executable pages. A function on the second page of a private file returned 42, then 43 after a private patch, then 42 after remapping. Static and load-only modes rejected dynamic execution. The harness used to retain the previous 42 on some unload failures. A [positive and negative test on 16 QPR2](https://github.com/2026March7th/AOTC-NG/actions/runs/53289398812) completed normally, then requested a nonexistent unload symbol and verified that the test failed.

**Three-binary check**. The [same test](https://github.com/2026March7th/AOTC-NG/actions/runs/53290335098) ran C, the submitted PR binary and G in that order on both systems, with C's I/O fixture and the call probe from `3927850`. The target occupies a separate 16 KiB-aligned ELF page. The result encodes `100 × direct call + tail call`. Every build started at 4141. After changing the target from 41 to 42 and restoring execute permission, C still returned 4141 twice. The submitted binary and G returned 4242 twice. [All six results](../measurements/round-9-rewrite.tsv) retain both expected failures on C.

## Fixed sample of 120 YingYongBao apps

The [manifest](../../tests/store/daily120.tsv) pins versions and SHA-256 digests. Each run used 34 isolated x86-64 emulator shards with four virtual CPUs, public web access, `hybrid`, preparation and counters. Every column has a denominator of 120. The last column counts packages that met the criterion on both images.

| G observation | 16 QPR2 | 17 | Both |
|---|---:|---:|---:|
| Foreground | 99 | 97 | 96 |
| Any tap, including consent | 70 | 73 | 70 |
| Feature control tapped | 13 | 14 | 12 |
| Same-process resume without crash or ANR | 70 | 71 | 65 |
| Clean resume with ARM64 execution | 68 | 69 | 63 |
| Also changed at least 2% of pixels after a feature tap | 10 | 13 | 10 |
| ARM64, clean resume and all expected destinations | 2 | 4 | 2 |

Execution requires `arm64-v8a` and a positive sum of AOT and JIT dispatch counts. Loading screens and animations can change pixels. Destination checks separately verified a round trip between local files and the shelf in Xiaobai PDF and navigation through Discover and Featured to the regular-script filter in the calligraphy dictionary. A redraw alone cannot establish task completion.

| Build and evidence | ARM64 resume, 16 / 17 | ARM64 resume on both | Crashes, 16 / 17 | ANRs, 16 / 17 | Incomplete, 16 / 17 |
|---|---:|---:|---:|---:|---:|
| [C](../measurements/daily-d07253b.tsv) | 66 / 64 | 58 | 15 / 14 | 12 / 11 | 8 / 5 |
| [D initial](../measurements/daily-3ec79f5.tsv) · [retry](../measurements/retry-3ec79f5.tsv) · [actions](../measurements/actions-3ec79f5.tsv) | 65 / 72 | 61 | 15 / 16 | 11 / 9 | 5 / 5 |
| [G initial](../measurements/daily-c5ca2cd.tsv) · [retry](../measurements/retry-c5ca2cd.tsv) · [actions](../measurements/actions-c5ca2cd.tsv) | 68 / 69 | 63 | 15 / 13 | 11 / 12 | 7 / 5 |

[D](https://github.com/2026March7th/AOTC-NG/actions/runs/53283330557) and [G](https://github.com/2026March7th/AOTC-NG/actions/runs/53286353780) each had 240 initial assignments. [D retries](https://github.com/2026March7th/AOTC-NG/actions/runs/53286476054) and [G retries](https://github.com/2026March7th/AOTC-NG/actions/runs/53289455478) covered exactly 18 incomplete assignments per build with no recorded crash or ANR. The G retries added one crash and one ANR. Eight unavailable downloads, two missing process IDs, one missing log and one failed install remain. Three G assignments had both a crash and an ANR.

Across the 112 / 115 assignments complete on C and G, ARM64 recovery went from 66 to 68 and from 64 to 69. Six apps gained and four lost recovery on 16 QPR2. Six gained and one lost it on 17. The G driver recognizes an extra Fanqie overlay and allows 14 seconds instead of eight for Bilibili's UI dump. Live content and host scheduling also vary. The totals cannot isolate a runtime effect.

Among the 114 / 116 assignments with counters, G logged 85.045% / 92.245% static dispatches and 95.636% / 93.243% dynamic link hits. These aggregates include dynamic code. Routing direct calls through dispatch changes what gets counted. These figures cannot establish ELF instruction coverage or CPU time shares.

The [48 assignments with crashes or ANRs](../measurements/round-9-failures.tsv) include 12 startup timeouts, ten input timeouts and one service timeout. We captured main-thread traces for 22 of 23 ANRs. No tombstone matched the historical `0xc` read signature in `fault_cluster.py`. This cannot rule out the original causes. Eight assignments reported `NO_CODE`. Kuaikan, Jiakaobaodian and Sohu Video each reported `linker64+0x18f8f0` on 16 QPR2 and `linker64+0x19bff0` on 17. The reporter previously recognized only names ending in `.so`. It now retains the system linker's relative offset. Both Faceu observations lack a resolved platform offset. The next priorities are the shared cross-module call in those three apps and separate measurements of compilation, dynamic execution and JNI during Keep startup.

The [24 cross-build records](../measurements/round-9-no-code.tsv) cover the same four apps on both images in C, D and G. The most recent `[LOAD]` event on the failing process and thread was `enter libmsaoaidsec.so` for Kuaikan and Sohu Video, `enter libxloader.so` for Jiakaobaodian and `OK libmetasec_ml.so` for Faceu. Each image retained the same phase, library and available platform offset across all three builds. This pattern predates PR #10. The last load helps select a reproduction point but cannot identify the caller. Host offsets must never become dispatch targets.

Run `python3 tests/store/fault_cluster.py evidence misses.tsv --no-code` once per extracted artifact set, with `evidence` pointing to the directory containing `store-*`. Expect 8, 8, 0, 7 and 1 rows for C, D, D retry, G and G retry respectively. Match each row to the daily tables by bridge digest, API and package. The driver retains the first 20 app failure records. No assignment in these five sets exceeded 16.

## Loading delays in Bilibili and iQIYI

The [189 assignments with a load of libmsaoaidsec.so](../measurements/round-9-loads.tsv) include successful cases across all three builds. Matching `[LOAD] enter` to `OK` by app process and system thread gives 51/61 completed assignments for C, 53/63 for D and 54/65 for G. In the remaining 31 assignments the log ended without `OK` or `FAIL`. There were no partial completions.

Filtering the three daily tables for `dynamic_calls=59` and `dynamic_builds=51` returns exactly those 31 assignments. These counters cover the app as a whole. This correlation cannot identify one library's work or serve as a runtime decision rule.

- Kuaikan and Sohu Video account for 12 assignments with the system linker offsets described above. SMZDM left the app in six. The 12 ANRs across iQIYI and iQIYI Lite all had a loading thread sampled in `pthread_join`. The remaining assignment was Bilibili on 16 QPR2 with G.
- In that Bilibili sample, the main thread was in `DefaultGripper.trigger` after consent. Three workers waited on a single `java.lang.Runtime` monitor. Its owner was in `Runtime.nativeLoad` with an outstanding load. The trace does not establish a direct dependency between the main thread and these workers. In a separate G comparison on 17 the initialization stack for the same library included `miss` and `signals_fault`. Another process timed out in that run as well. No single cause explains all observed ANRs on this evidence.
- Next, measure initialization boundaries, wait targets and repeated signals in isolated tests. Keep completed loads as controls and check whether the waits disappear after each change.

For replay, join the daily results after retries by bridge digest, API, package, version and shard. Use the driver's process ownership rules for raw logs. Count `[ART] DumpJavaStack` events only on the loading thread during that load in `stack_dumps`. For outstanding loads, match worker samples by process ID and system thread ID. Record the presence of `pthread_join` in `join_sample`. Count `runtime_waiters` only when process, ART owner thread and monitor identity all agree. A dash means no matching sample or monitor evidence.

## App observations

- **Jump 3.30.47** crashed on both images with C and D. G recorded a feature tap, redraw and clean resume on both. A [four-app check](https://github.com/2026March7th/AOTC-NG/actions/runs/53287710497) ran stock NDK Translation first and G second. Jump resumed on both again. The [16 observations](../measurements/round-9-controls.tsv) use a fixed order and provide no speed ranking. Stock NDK has no AOTC dispatch counters.
- **Fanqie 6.8.6.32** showed package audio activity, pause, replay, background audio and resume on both images. Playback position advanced by 6,323 and 7,122 ms before pausing. Replay checks the play control and all required observations in the same assignment. Translation requires a query, a verified response and no reported error. Neither image passed that task.
- **Bilibili 9.24.0** timed out on a focus event after 5,003 ms on 16 QPR2. The main stack included `DefaultGripper.trigger`. On 17 we observed consent and resume only. Neither run verified video playback. WPS resumed on both without an edit/save check. Edge hit an ANR on both. Tencent Video left the app.
- **File and string interfaces**. An [isolated fix](https://github.com/2026March7th/AOTC-NG/actions/runs/53284706072) removed the observed missing `utimensat` and `stpcpy` imports in a [dual-image test](https://github.com/2026March7th/AOTC-NG/actions/runs/53285514911). [Maoyan resumed and MotorFans lost focus](../measurements/round-9-symbols.tsv). Maoyan on G showed a feature redraw on both images. MotorFans on 16 QPR2 still had one null read at `strlen+17` from `hle_pass`. Both bridges left the app or lost focus in the separate check. Baidu on 16 QPR2 first timed out at `PAGAnimator.nativeFinalize`, then failed to resume on retest. The cause remains open.
- **KOReader v2026.07.1** matched nine frames on both systems with [D](../measurements/round-9-reader-D.tsv), [P](../measurements/round-9-reader-P.tsv) and [G](../measurements/round-9-reader-G.tsv). The sequence opened the document, turned pages in both directions, opened the menu and resumed. G recorded 25,300,827 and 25,396,905 static dispatches with zero JIT dispatches or fills. Coverage is limited to the offline fixture.
- **Xiaobai PDF 5.13.0** used four virtual CPUs in [four separate runs](https://github.com/2026March7th/AOTC-NG/actions/runs/53290014798). The test checks pages 1, 2, 3, 2, then 2 after resume, 3 and the bookshelf. G passed both with 735,317 / 780,356 additional ARM64 dispatches in the reader process. Stock NDK hit an OpenCV empty input exception on 16 QPR2 and a first-page digest mismatch on 17. The [page digests](../measurements/round-9-pdf.tsv) cover one run per configuration. Earlier results varied.

## Keep and dynamic compilation

Keep timed out during startup on G on both images. Stock NDK resumed on both in the separate check. The first 16 QPR2 stack included `GetMethodShorty`. Both additional G stacks included `host_features` and `sched_getcpu`. A stack sample cannot determine time shares.

1. The [capacity trial](https://github.com/2026March7th/AOTC-NG/actions/runs/53284881452) raised D's dynamic entry limit and bucket count from 4,096 / 2,048 to 8,192 / 4,096. In [eight observations](../measurements/round-9-hot.tsv), Keep's dynamic builds dropped from 1,788,012 to 977,661 and from 163,578 to 141,141. All Keep attempts still timed out. Top Widgets resumed without a control in all four. Hosts varied. The larger allocation was left out.
2. The [same-host trial](https://github.com/2026March7th/AOTC-NG/actions/runs/53289234950) compared G with a diagnostic H that probed only once per compiler thread, on emulators where four virtual CPUs reported identical features. Both started from clean images. G ran first on 16 QPR2, H first on 17. Across [12 rows](../measurements/round-9-uniform.tsv), Keep timed out on all four attempts. Top Widgets and Bilibili resumed on G on 17. H crashed and timed out respectively. We retained migration checks and excluded H from the package.

## Call costs

[C vs G](https://github.com/2026March7th/AOTC-NG/actions/runs/53285757941) and [P vs G](https://github.com/2026March7th/AOTC-NG/actions/runs/53286734750) each used a shared temporary host per image. The first pair was randomized and the second reversed. Each run retained 14 rounds, with 2 million calls per ordinary call sample. Steady medians use 24 samples after discarding the first two rounds of each run. The first pass through 1,536 instructions on writable pages has only two samples and does not measure app cold start.

| Pair and image | First pass, ms | Steady reuse, µs | Static thread time, ns/call |
|---|---:|---:|---:|
| C → G · 16 QPR2 | 390.703 → 82.819 | 132.414 → 111.243 | 2.230 → 3.130 |
| C → G · 17 | 118.300 → 27.583 | 155.887 → 182.571 | 4.003 → 6.421 |
| P → G · 16 QPR2 | 78.685 → 32.119 | 121.000 → 121.231 | 4.212 → 4.247 |
| P → G · 17 | 69.859 → 33.400 | 140.694 → 143.728 | 3.676 → 3.361 |

[Mainline timings](../measurements/round-9-calls-cg.tsv) show faster initial generation of dynamic code, higher static thread time on both systems and slower steady reuse on 17. [P and G](../measurements/round-9-calls-pg.tsv) shared the direct-call policy. Static wall time went from 6.308 to 7.806 and from 3.948 to 3.594 ns. All eight runs produced [the same four object names and digests](../measurements/round-9-objects-pg.tsv). The probes include static calls, both crossing directions, dynamic calls, writable patches and reuse with self-modification checks enabled.

## Four-way compute comparison

Within each build and image the four modes ran on the same Intel host in randomized order, each starting with a wiped two-vCPU emulator. Each of smoothing, integer arithmetic, FP64, 128-bit vectors, memory, zlib, μ-law, threads and JNI ran 12 times. We checked outputs and both clocks, then excluded the first two warmups. These are geometric means of the nine median wall-time ratios. **Below 1 means AOTC took less time.** Each build has 864 samples. Hosts may differ across builds.

| Build and system | AOTC / native x86-64 | AOTC / NDK Translation | AOTC / Houdini |
|---|---:|---:|---:|
| C · 16 QPR2 | 1.1398 | 0.5477 | 1.3021 |
| C · 17 | 1.5191 | 0.8711 | 1.1657 |
| D · 16 QPR2 | 1.3421 | 0.5001 | 0.7794 |
| D · 17 | 1.1452 | 0.7128 | 0.8994 |
| G · 16 QPR2 | 1.1683 | 0.4895 | 1.3505 |
| G · 17 | 1.2706 | 0.7470 | 0.8445 |

G delivered an estimated 85.6% and 78.7% of native throughput. It took 35.1% longer than Houdini on 16 QPR2 and 15.6% less time on 17. On each image five workloads were more than 10% slower than the faster competing translator. FP64 was 165.19% and 177.88% slower. G's calling-thread CPU ratios to Houdini were 1.0424 and 0.9724. **The native and overall leadership targets remain open.** These results apply only to the compute probes. Graphics, full media decoding, app cold and warm starts, feature latency and three repeated stability rounds remain unmeasured in this comparison.

Omitting each workload in turn checks sensitivity to the sample. On Android 17 the eight-workload wall time ratios for G range from 0.7277 to 1.0067 against Houdini and 0.6350 to 1.0126 against NDK Translation. Both upper bounds come from omitting the JNI test, which calls `GetArrayLength` 50,000 times per sample. The 16 QPR2 range against Houdini is 1.2413 to 1.4814. The primary comparison retains all nine workloads.

- [C timings](../measurements/round-9-four-C.tsv) · [Hosts and order](../measurements/round-9-four-C-info.tsv) · [Apps](../measurements/round-9-four-C-apps.tsv) · [Round 8 replay](https://github.com/2026March7th/AOTC-NG/actions/runs/53246041051)
- [D timings](../measurements/round-9-four-D.tsv) · [Hosts and order](../measurements/round-9-four-D-info.tsv) · [Apps](../measurements/round-9-four-D-apps.tsv) · [16 QPR2](https://github.com/2026March7th/AOTC-NG/actions/runs/53284276026) · [17](https://github.com/2026March7th/AOTC-NG/actions/runs/53283619496)
- [G timings](../measurements/round-9-four-G.tsv) · [Hosts and order](../measurements/round-9-four-G-info.tsv) · [Apps](../measurements/round-9-four-G-apps.tsv) · [16 QPR2](https://github.com/2026March7th/AOTC-NG/actions/runs/53286532261) · [17](https://github.com/2026March7th/AOTC-NG/actions/runs/53288981394)

The [initial G attempt](https://github.com/2026March7th/AOTC-NG/actions/runs/53286384329) stopped before testing on 16 QPR2 because the host failed the Intel check. On 17, native sample 7 had zero thread time in both vector and memory workloads. We retained [all 432 timing rows](../measurements/round-9-four-G-invalid37.tsv) and [12 app records](../measurements/round-9-four-G-invalid37-apps.tsv), excluded that group and repeated the complete comparison. The [pinned Houdini build](https://github.com/YHYxxc/vendor_intel_proprietary_houdini/commit/95e26fc3b261e480761c5e3994467131cef0e2f4) ran only in a licensed temporary environment. The package contains no third-party translator.

Separate app comparisons cover only Keep, Top Widgets, Fanqie and Bilibili. They never replace daily assignments. In the G group, AOTC, NDK and Houdini resumed 2, 1 and 3 apps respectively on 16 QPR2 and two each on 17. Bilibili hit an ANR in all six runs. Fanqie on AOTC failed with zero progress on 16 QPR2 and passed on 17. **The two daily passes alone cannot establish reliable playback.**

## Replay and review

Run from the root of a complete clone. These commands validate counts, outputs, timings and object digests. Mount evidence, screenshots and app logs depend on temporary CI artifacts. Published data omit APKs, device paths and return addresses.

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

New integration [review entries](ledger.tsv) cover 3,187 lines across 20 files in the current tree. The [inventory](inventory.tsv) counts 30,721 of 40,397 lines (76.05%) against 27,968 of 39,766 in round 8. Only line ranges matching current Git blobs count, which lowers coverage from the PR snapshot. Downloaded upstream dependencies and binaries without sources are excluded. The upstream [repository checks](https://github.com/YHYxxc/AOTC-NG/actions/runs/53289968446) passed six jobs and the [prebuilt workflow](https://github.com/YHYxxc/AOTC-NG/actions/runs/53291020610) passed five. All 103 files rebuilt at `bb1ca6c` match G's tested package in contents and modes. Archive order and timestamps differ. The upstream `prebuilt.zip` SHA-256 is `6cecd6bca1b7c15edaab48aef1702a2bcba4878450a306afa514f00b1e77861c`.
