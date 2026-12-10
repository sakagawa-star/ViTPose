"""feat-063 M3: 変換結果を旧形式の JSON・動画・取得済み経過時間の記録と突き合わせる（FR-004）。"""
import argparse
import csv
import itertools
import json
import logging
import os
import re
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))

from pose_store import PoseStoreReader  # noqa: E402

_JSON_NAME_RE = re.compile(r"^.+_(\d{6,})\.json$")
_MAX_EXAMPLES = 10


def main() -> int:
    logging.basicConfig(level=logging.WARNING)
    parser = argparse.ArgumentParser(description="変換結果の確認")
    parser.add_argument("--json-dir", type=str, required=True)
    parser.add_argument("--video", type=str, required=True)
    parser.add_argument("--base", type=str, required=True)
    parser.add_argument("--elapsed-csv", type=str, required=True)
    parser.add_argument("--block-lines", type=int, required=True)
    parser.add_argument("--summary", type=str, required=True)
    args = parser.parse_args()

    video_name = Path(args.video).stem
    cap = cv2.VideoCapture(args.video)
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    half = 0.5 / fps

    json_files = []
    for name in os.listdir(args.json_dir):
        m = _JSON_NAME_RE.fullmatch(name)
        if m is not None:
            json_files.append((int(m.group(1)), name))
    json_files.sort()

    elapsed_csv = {}
    with open(args.elapsed_csv, newline="") as f:
        for row in csv.DictReader(f):
            elapsed_csv[int(row["frame_idx"])] = float(row["pos_msec"]) / 1000.0

    basename = os.path.basename(args.base)
    names = sorted(os.listdir(os.path.dirname(args.base)))
    files_ok = set(names) == {basename + ".jsonl.gz", basename + ".idx.jsonl"}

    reader = PoseStoreReader(args.base)
    header = reader.header
    expected_header = {"format": "pose-store-jsonl", "format_version": 1, "video": video_name,
                       "fps": fps, "block_lines": args.block_lines}
    header_ok = header == expected_header
    count = len(reader)
    count_ok = count == len(json_files)

    keys = ("frame_idx", "content", "elapsed_csv", "elapsed_nominal")
    mismatch = {k: 0 for k in keys}
    examples: dict[str, list[int]] = {k: [] for k in keys}
    record_count = 0
    max_dev = 0.0

    def bad(key: str, num: int) -> None:
        mismatch[key] += 1
        if len(examples[key]) < _MAX_EXAMPLES:
            examples[key].append(num)

    for rec, jf in itertools.zip_longest(reader.iter_frames(), json_files, fillvalue=None):
        if rec is not None:
            record_count += 1
        if rec is None or jf is None:
            num = jf[0] if jf is not None else rec["frame_idx"]
            for k in keys:
                bad(k, num)
            continue
        num, name = jf
        if rec["frame_idx"] != num:
            bad("frame_idx", num)
        with open(os.path.join(args.json_dir, name), encoding="utf-8") as f:
            orig = json.load(f)
        body = {k: v for k, v in rec.items() if k not in ("frame_idx", "elapsed_sec")}
        if body != orig:
            bad("content", num)
        if num not in elapsed_csv or rec["elapsed_sec"] != elapsed_csv[num]:
            bad("elapsed_csv", num)
        dev = abs(rec["elapsed_sec"] - num / fps)
        if dev > max_dev:
            max_dev = dev
        if not dev < half:
            bad("elapsed_nominal", num)
    reader.close()

    iterated_ok = record_count == len(json_files)
    checks = {
        "files": {"pass": files_ok, "actual": names},
        "header": {"pass": header_ok, "actual": header},
        "count": {"pass": count_ok, "actual": count},
        "iterated": {"pass": iterated_ok, "actual": record_count},
    }
    for k in keys:
        checks[k] = {"pass": mismatch[k] == 0, "mismatch": mismatch[k], "examples": examples[k]}
    passed = all(c["pass"] for c in checks.values())
    summary = {
        "json_dir": args.json_dir, "video": args.video, "base": args.base,
        "elapsed_csv": args.elapsed_csv, "fps": fps, "block_lines": args.block_lines,
        "json_count": len(json_files), "record_count": record_count,
        "checks": checks, "max_abs_dev_nominal_sec": max_dev, "passed": passed,
    }
    with open(args.summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"passed: {passed}")
    for k, c in checks.items():
        print(f"{k}: {c['pass']}")
    return 0 if passed else 2


if __name__ == "__main__":
    sys.exit(main())
