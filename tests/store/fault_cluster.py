"""Correlate 0xc tombstones or NO_CODE failures with same-thread ELF load events."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import re

from report import PLATFORM_MISS, read_results

HEADER = re.compile(r"\bpid: (\d+), (?:ppid: \d+, )?tid: (\d+), name: .*? >>> ([^ ]+) <<<")
FAULT = re.compile(r"\bsignal 11 \(SIGSEGV\).*fault addr 0x0*c \(read\)", re.I)
LIB = re.compile(r"\[LOAD\] OK (?:.*/)?([\w.+-]+\.so)\s*$")
FRAME = re.compile(r"#00\s+pc\s+[a-fA-F0-9]+\s+(\S+)")
FIELDS = ("api", "package", "process", "last_load", "frame")
MISS_FIELDS = ("api", "package", "version", "shard", "load_event", "load_library", "platform_miss", "bridge_sha256")
MISS = re.compile(r"^\S+\s+\S+\s+\d+\s+\d+\s+[EF] aotc-fatal: NO_CODE(?: |$)")
LOAD = re.compile(r"aotc-diag: \[LOAD\] (enter|OK) (?:.*/)?([A-Za-z0-9_][A-Za-z0-9_.+-]*\.so)")
START = re.compile(r"ActivityManager: Start proc (\d+):")


def faults(lines, package):
    """Keep independent debuggerd streams apart, including interleaved tombstones."""
    recent = {}
    active = {}
    for line in lines:
        parts = line.split(maxsplit=4)
        if len(parts) < 5:
            continue
        thread = tuple(parts[2:4])
        if match := LIB.search(line):
            recent[thread] = match[1]
        if "DEBUG" not in parts[-1]:
            continue
        if header := HEADER.search(line):
            pid, tid, name = header.groups()
            active.pop(thread, None)
            if name.split(":", 1)[0] == package:
                active[thread] = (name, recent.get((pid, tid), "-"), False)
        elif thread in active:
            process, library, seen = active[thread]
            if FAULT.search(line):
                active[thread] = (process, library, True)
            elif frame := FRAME.search(line):
                del active[thread]
                if seen:
                    yield process, library, "snx" if frame[1] == "/memfd:snx-jit-code" else "other"


def no_code(lines, failures):
    """Use only the app-owned failures retained by drive.py. A load is context, not a call site."""
    pending = Counter(line for line in failures if MISS.match(line))
    recent = {}
    for line in lines:
        line = line.rstrip("\r\n")
        parts = line.split(maxsplit=5)
        if len(parts) < 6:
            continue
        thread, body = tuple(parts[2:4]), parts[5]
        # drive.py retains the first 360 characters of each failure.
        key = line[:360]
        if start := START.match(body):
            recent = {k: v for k, v in recent.items() if k[0] != start[1]}
        elif body.startswith("aotc-diag: [LOAD] "):
            # A failed, truncated or unparseable load must supersede any older event.
            match = LOAD.fullmatch(body)
            recent[thread] = match.groups() if match else ("-", "-")
        elif pending[key]:
            pending[key] -= 1
            target = PLATFORM_MISS.match(body)
            yield (*recent.get(thread, ("-", "-")), target[1] if target else "-")
    if any(pending.values()):
        raise ValueError("NO_CODE evidence missing from event log")


def collect(folder, *, misses=False):
    for (mode, package, api), row in read_results(folder, include_timings=False).items():
        if mode != "aotc":
            continue
        shard = folder / row["shard"]
        log = shard / mode / package / "events.txt"
        if misses:
            failures = row.get("failures", [])
            if not any(MISS.match(line) for line in failures):
                continue
            mount = (shard / "mount.txt").read_text().strip()
            digest = re.fullmatch(r"Bridge mounted in emulator: ([0-9a-f]{64})", mount)
            if not digest:
                raise ValueError(f"missing bridge digest: {api} {package}")
            with log.open(encoding="utf-8") as data:
                for event, library, platform in no_code(data, failures):
                    yield api, package, row["version"], shard.name, event, library, platform, digest[1]
            continue
        if not log.is_file():
            if row.get("crash"):
                raise ValueError(f"missing crash evidence: {api} {package}")
            continue
        with log.open(encoding="utf-8") as data:
            for process, library, frame in faults(data, package):
                # The nearest entry and exact instruction are independent
                # evidence. Do not impute either from a recent library load.
                yield api, package, process, library, frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--no-code", action="store_true", help="match app-owned NO_CODE lines instead of 0xc reads")
    args = parser.parse_args()
    rows = sorted(collect(args.folder, misses=args.no_code))
    with args.output.open("w", encoding="utf8", newline="") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(MISS_FIELDS if args.no_code else FIELDS)
        writer.writerows(rows)
    kind = "NO_CODE failures" if args.no_code else "matching tombstones"
    print(len(rows), kind, "in", len({row[1] for row in rows}), "packages")


if __name__ == "__main__":
    main()
