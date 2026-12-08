"""feat-063 M2: CAP_PROP_POS_MSEC による経過時間の測定（FR-002）。

動画を先頭から read() で読み、成功直後の CAP_PROP_POS_MSEC を記録して判定する。
"""
import argparse
import csv
import json
import os
import sys
import time

import cv2


def main() -> int:
    parser = argparse.ArgumentParser(description="経過時間（CAP_PROP_POS_MSEC）の測定")
    parser.add_argument("--video", type=str, required=True, help="入力動画のパス")
    parser.add_argument("--out", type=str, required=True, help="測定値の CSV の出力パス")
    parser.add_argument("--summary", type=str, required=True, help="集計の JSON の出力パス")
    parser.add_argument("--expected-frames", type=int, default=None,
                        help="期待するフレーム数。与えた場合だけ FR-002 基準 1 を判定する")
    parser.add_argument("--limit", type=int, default=None,
                        help="先頭から読む最大フレーム数（動作確認用）")
    args = parser.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        print(f"cannot open video: {args.video}", file=sys.stderr)
        return 1
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        print(f"invalid fps: {fps}", file=sys.stderr)
        return 1

    for path in (args.out, args.summary):
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    t: list[float] = []
    t0 = time.perf_counter()
    with open(args.out, "w", newline="", encoding="utf-8") as fout:
        writer = csv.writer(fout)
        writer.writerow(["frame_idx", "pos_msec"])
        i = 0
        while True:
            if args.limit is not None and i >= args.limit:
                break
            ok, _ = cap.read()
            if not ok:
                break
            ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            writer.writerow([i, ms])
            t.append(ms / 1000.0)
            i += 1
    cap.release()
    elapsed_wall = time.perf_counter() - t0

    n = len(t)
    if n == 0:
        print("no frames read", file=sys.stderr)
        return 1
    half = 0.5 / fps
    diffs = [t[i] - t[i - 1] for i in range(1, n)]
    dev = [abs(t[i] - i / fps) for i in range(n)]
    max_dev = max(dev)

    pass_count = None if args.expected_frames is None else (n == args.expected_frames)
    pass_first_zero = t[0] == 0.0
    pass_increasing = all(d > 0 for d in diffs)
    pass_within_half_frame = max_dev < half
    flags = [pass_count, pass_first_zero, pass_increasing, pass_within_half_frame]
    passed = all(f for f in flags if f is not None)

    summary = {
        "video": args.video,
        "fps": fps,
        "half_frame_sec": half,
        "frames_read": n,
        "expected_frames": args.expected_frames,
        "limit": args.limit,
        "first_elapsed_sec": t[0],
        "diff_min_sec": min(diffs) if diffs else None,
        "diff_max_sec": max(diffs) if diffs else None,
        "non_increasing_count": sum(1 for d in diffs if d <= 0),
        "max_abs_dev_sec": max_dev,
        "max_abs_dev_frame": dev.index(max_dev),
        "wall_sec": elapsed_wall,
        "pass_count": pass_count,
        "pass_first_zero": pass_first_zero,
        "pass_increasing": pass_increasing,
        "pass_within_half_frame": pass_within_half_frame,
        "passed": passed,
    }
    with open(args.summary, "w", encoding="utf-8") as fs:
        json.dump(summary, fs, indent=2)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
