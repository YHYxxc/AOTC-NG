"""Offline replay checks for thread-local NO_CODE evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import fault_cluster as fc


ENTER = "date time 31 34 I aotc-diag: [LOAD] enter /private/base.apk!/lib/arm64-v8a/libtest.so"
FATAL = "date time 31 34 E aotc-fatal: NO_CODE outside guest text: linker64+0xabc (unknown) LR=0xf"


class LoadEvidenceTest(unittest.TestCase):
    def test_thread_and_owner(self):
        events = [ENTER, ENTER.replace("31 34", "31 35").replace("test", "other"),
                  ENTER.replace("31 34", "32 34").replace("test", "other"),
                  FATAL.replace("31 34", "32 34"), FATAL, FATAL]
        self.assertEqual(list(fc.no_code(events, [FATAL])), [("enter", "libtest.so", "linker64+0xabc")])
        with self.assertRaisesRegex(ValueError, "evidence missing"):
            list(fc.no_code(events[:-2], [FATAL]))

    def test_replaced_context_and_unknown_target(self):
        for newer in [ENTER.replace("enter", "FAIL reason"), ENTER.replace("libtest.so", "bad\tname.so"),
                      ENTER.replace("libtest.so", "truncated"), "date time 1 2 I ActivityManager: Start proc 31:a/b"]:
            with self.subTest(newer=newer):
                self.assertEqual(list(fc.no_code([ENTER, newer, FATAL], [FATAL])), [("-", "-", "linker64+0xabc")])
        for target in ["pc=0x4000 LR=0xf", "outside guest text: /private/libtest.so+0xabc"]:
            line = "date time 31 34 E aotc-fatal: NO_CODE " + target
            events = [ENTER, ENTER.replace("enter", "OK"), line]
            self.assertEqual(list(fc.no_code(events, [line])), [("OK", "libtest.so", "-")])

    def test_store_artifact(self):
        with TemporaryDirectory() as root:
            shard = Path(root) / "store-1"
            app = shard / "aotc" / "a.b"
            app.mkdir(parents=True)
            fatal = FATAL + "x" * 500
            row = dict(mode="aotc", package=app.name, version="1", status="crash-log", failures=[fatal[:360]])
            (app.parent / "results.jsonl").write_text(json.dumps(row))
            (app / "events.txt").write_text(ENTER + "\n" + fatal + "\n")
            (shard / "props.txt").write_text("version\n36\n")
            (shard / "mount.txt").write_text("Bridge mounted in emulator: " + "f" * 64)
            self.assertEqual(list(fc.collect(Path(root), misses=True)), [
                ("36", "a.b", "1", "store-1", "enter", "libtest.so", "linker64+0xabc", "f" * 64)])
            self.assertEqual(list(fc.collect(Path(root))), [])
            (shard / "mount.txt").write_text("missing")
            with self.assertRaisesRegex(ValueError, "bridge digest"):
                list(fc.collect(Path(root), misses=True))
