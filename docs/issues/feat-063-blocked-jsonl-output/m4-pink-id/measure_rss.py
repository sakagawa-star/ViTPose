"""常駐メモリの測定スクリプト（feat-063 M4 FR-005）。

対象コマンドとその子孫プロセスの VmRSS の合計を 1 秒ごとに測り、
時系列の CSV と集計の JSON を書く。
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import threading
import time

PROGRESS_RE = re.compile(r"Processing frame (\d+)/")


def collect_rss_mb(root_pid: int) -> float:
    parent_of = {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open(f"/proc/{name}/stat") as f:
                data = f.read()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        rest = data.rpartition(")")[2].split()
        # rest[0] = state, rest[1] = ppid
        parent_of[int(name)] = int(rest[1])
    pids = {root_pid}
    changed = True
    while changed:
        changed = False
        for pid, ppid in parent_of.items():
            if ppid in pids and pid not in pids:
                pids.add(pid)
                changed = True
    total_kb = 0
    for pid in pids:
        try:
            with open(f"/proc/{pid}/status") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        total_kb += int(line.split()[1])
                        break
        except (FileNotFoundError, ProcessLookupError):
            continue
    return total_kb / 1024


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure RSS of a command and its descendants")
    parser.add_argument("--csv", required=True, help="Output CSV of RSS time series")
    parser.add_argument("--summary", required=True, help="Output summary JSON")
    parser.add_argument("--log", required=True, help="File for stdout/stderr of the command")
    parser.add_argument("--early-frame", type=int, required=True,
                        help="Progress frame number regarded as the end of the early phase")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- COMMAND...")
    args = parser.parse_args()
    command = args.command
    if command and command[0] == "--":
        command = command[1:]

    env = dict(os.environ, PYTHONUNBUFFERED="1")
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env=env, text=True)
    t0 = time.monotonic()
    state = {"t_early": None}

    def reader() -> None:
        with open(args.log, "w") as log:
            for line in proc.stdout:
                log.write(line)
                log.flush()
                m = PROGRESS_RE.search(line)
                if (m and state["t_early"] is None
                        and int(m.group(1)) >= args.early_frame):
                    state["t_early"] = time.monotonic() - t0

    th = threading.Thread(target=reader)
    th.start()

    samples = []
    with open(args.csv, "w", newline="") as fcsv:
        w = csv.writer(fcsv)
        w.writerow(["t_sec", "rss_mb"])
        while proc.poll() is None:
            t = time.monotonic() - t0
            rss_mb = collect_rss_mb(proc.pid)
            samples.append((t, rss_mb))
            w.writerow([t, rss_mb])
            fcsv.flush()
            time.sleep(1.0)
    th.join()
    exit_code = proc.returncode
    wall_sec = time.monotonic() - t0

    t_early = state["t_early"]
    peak_rss = max((r for _, r in samples), default=0.0)
    peak_t = max(samples, key=lambda s: s[1])[0] if samples else None
    early_peak = None
    if t_early is not None:
        early_vals = [r for t, r in samples if t <= t_early]
        early_peak = max(early_vals) if early_vals else None
    pass_growth = early_peak is not None and peak_rss <= early_peak + 100.0
    summary = {
        "command": command,
        "exit_code": exit_code,
        "wall_sec": wall_sec,
        "samples": len(samples),
        "early_frame": args.early_frame,
        "t_early_sec": t_early,
        "early_peak_rss_mb": early_peak,
        "peak_rss_mb": peak_rss,
        "peak_t_sec": peak_t,
        "growth_mb": (peak_rss - early_peak) if early_peak is not None else None,
        "pass_growth": pass_growth,
    }
    text = json.dumps(summary, indent=2)
    with open(args.summary, "w") as f:
        f.write(text)
    for line in text.splitlines():
        print(line)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
