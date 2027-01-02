# AOTC-NG

[中文](README.md) · English · [Source review and crash evidence](docs/review/README.en.md)

AOTC-NG (Ahead-Of-Time Compilation, Next Generation) is an experimental open-source hybrid translation runtime for Android x86-64 using NativeBridge. ART handles Java and Kotlin. ScarletNX translates executable ARM64 ELF segments into x86-64 objects. The bridge loads the objects, publishes entry points and adapts calls between architectures.

By default compilation happens on first library load, before constructors run. The separate `aotc-prepare` tool can build objects before app startup. The cache key covers code, addresses, entry points and compiler configuration. The loader relocates and checks each object before making its entries callable.

[Translation modes and limits](docs/HOW-TO-EDIT.en.md) · The default `hybrid` mode loads or builds a static object first. The JIT handles missed entries in translated immutable ELF text and translates guest-owned private anonymous code pages and private executable files mapped through guest libc. Writable executable pages use instruction-level checks. Patching loaded ELF text remains limited. Set `AOTC_MODE=static` to disable both dynamic paths. See [runtime scope and tests](docs/HYBRID.en.md).

## Test results

**[Round 9 integration](docs/review/round-9-runtime.en.md)** uses the runtime and prebuilts from `c5ca2cd`. [PR #10](https://github.com/YHYxxc/AOTC-NG/pull/10) fixed stale direct and tail calls after a code page rewrite. The [two-image comparison](docs/measurements/round-9-rewrite.tsv) reproduced the failure on the old bridge. The submitted and integrated binaries both passed. Regenerate prepared objects before using `load-only`.

| Fixed set of 120 YingYongBao apps | Android 16 QPR2 | Android 17 | Both |
|---|---:|---:|---:|
| Foreground | 99 | 97 | 96 |
| ARM64 execution and same-process resume without crash or ANR | 68 | 69 | 63 |
| Also changed the screen after a feature tap | 10 | 13 | 10 |
| Completed the navigation route with clean ARM64 resume | 2 | 4 | 2 |

Dual-image ARM64 recovery rose from 58 in [round 8](docs/review/round-8.en.md) to 63. After [240 initial assignments](docs/measurements/daily-c5ca2cd.tsv) and [18 retries](docs/measurements/retry-c5ca2cd.tsv), 12 remained incomplete. Screen changes alone cannot confirm a feature. The [interaction records](docs/measurements/actions-c5ca2cd.tsv) show Fanqie passing play, pause, replay and background playback on both images. A separate control recorded zero progress once. Bilibili video playback remains unverified.

Across nine compute probes, wall times were 1.17 and 1.27 times native x86-64. Relative to Houdini, AOTC took 35.1% longer on 16 QPR2 and 15.6% less time on 17. See the [full report](docs/review/round-9-runtime.en.md) for scope and failures. The [Android 11 activity test](docs/review/activity-test.en.md) counts 4,113 components across 119 apps separately.

[All reports and source reviews](docs/review/README.en.md) · [Samples and replay](tests/store/README.md) · [Earlier tests](docs/STATIC-AOT.en.md)

## Include the bridge in a system image

Place this checkout at `vendor/aotc-ng` in the Android source tree. Use an x86-64 test product that already advertises `arm64-v8a`. Remove the previous bridge configuration and add this line to the product makefile.

```make
$(call inherit-product, vendor/aotc-ng/aotc-ng.mk)
```

The [product configuration](aotc-ng.mk) selects the bridge and preparation tool. The [module definitions](Android.mk) install `/system/lib64/libaotc.so`, `/system/bin/aotc-prepare` and ARM64 data files in `/system/lib64/aotc/guest/`. The inventory excludes libraries handled by HLE and the original bridge's vDSO. Preparation is opt-in.

Run `(cd prebuilt && sha256sum -c SHA256SUMS)` and `python3 tests/system_image.py` first. The latter uses GNU Make to verify modules, properties and destinations. Build the target ROM, check for property conflicts and verify SELinux labels and startup on the resulting image. To roll back, revert the product configuration and rebuild or restore the previous image. The device scripts only manage backups created by the installer.

## Try the bridge on a test device

Start with the [probe APK](docs/BUILD.en.md) or [store app tests](tests/store/README.md) on a disposable x86-64 emulator. The probe calls the bridge directly without writing to the system partition.

`prebuilt/` contains the bridge, guest libraries and device scripts. Run `sha256sum -c SHA256SUMS` inside it to verify the files. The scripts require an ARM64-enabled test image with root and a remountable `/system`. Save a recoverable image snapshot first. Changing the system bridge can prevent apps or Android from starting.

1. Copy the **contents** of `prebuilt/` to `/sdcard/aotc-ng/` on the device.
2. In the device shell, run `su -c 'sh /sdcard/aotc-ng/scripts/install.sh'` and reboot on success.
3. Open an app with ARM64 libraries and run `su -c 'sh /sdcard/aotc-ng/scripts/verify.sh'`. See `/sdcard/aotc-ng-verify.txt` for the report.
4. To roll back, run `su -c 'sh /sdcard/aotc-ng/scripts/restore.sh'` and reboot. The script restores the first backup of `build.prop` and removes only installed libraries that still match the manifest. It stops if the backup is missing.

If `getprop ro.dalvik.vm.native.bridge` still reports the previous bridge after reboot, check the ROM's boot properties. The scripts leave the ramdisk intact.

## Development

- [Build and test](docs/BUILD.en.md) lists the pinned ScarletNX revision, NDK and commands.
- [Source guide](docs/HOW-TO-EDIT.en.md) explains APK loading, JNI, graphics, compilation and diagnostics.
- The [test manifest](tests/store/yingyongbao.tsv) pins each package, version, source and SHA-256 digest.

See [LICENSE](LICENSE) and [CREDITS.md](CREDITS.md). Third-party binaries in `prebuilt/guest/` retain their respective licenses.
