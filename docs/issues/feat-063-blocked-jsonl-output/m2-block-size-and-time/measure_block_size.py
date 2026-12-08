"""feat-063 M2: ブロック行数の測定（FR-001）。

旧形式の JSON ディレクトリを候補ごとのブロック行数で新形式に書き、
ファイルサイズ・順読み・逆読み・ランダム取り出しの時間を測って判定する。
"""
import argparse
import json
import logging
import os
import random
import re
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))

from pose_store import PoseStoreReader, PoseStoreWriter  # noqa: E402

SIZE_RATIO_MAX = 1.05
REVERSE_RATIO_MAX = 1.2
RANDOM_MS_MAX = 50.0


def main() -> int:
    logging.basicConfig(level=logging.WARNING)
    parser = argparse.ArgumentParser(description="ブロック行数の測定")
    parser.add_argument("--json-dir", type=str, required=True, help="旧形式の JSON ディレクトリ")
    parser.add_argument("--stem", type=str, required=True, help="ファイル名の動画名部分")
    parser.add_argument("--fps", type=float, required=True, help="ヘッダの公称 fps")
    parser.add_argument("--out-dir", type=str, required=True, help="出力先ディレクトリ")
    parser.add_argument("--summary", type=str, required=True, help="集計の JSON の出力パス")
    parser.add_argument("--candidates", type=str, default="100,300,1000,3000,10000",
                        help="候補のブロック行数（カンマ区切り）")
    parser.add_argument("--repeats", type=int, default=3, help="時間の測定の繰り返し回数")
    parser.add_argument("--random-count", type=int, default=1000,
                        help="ランダム取り出しのフレーム数")
    parser.add_argument("--seed", type=int, default=0, help="乱数の種")
    parser.add_argument("--limit", type=int, default=None,
                        help="先頭から使う最大ファイル数（動作確認用）")
    args = parser.parse_args()

    try:
        candidates = [int(x) for x in args.candidates.split(",")]
        if any(c < 1 for c in candidates):
            raise ValueError
    except ValueError:
        print(f"invalid candidates: {args.candidates}", file=sys.stderr)
        return 1
    if args.repeats < 1:
        print(f"invalid repeats: {args.repeats}", file=sys.stderr)
        return 1
    if args.random_count < 1:
        print(f"invalid random-count: {args.random_count}", file=sys.stderr)
        return 1

    # 1. 入力の列挙
    pattern = re.compile(rf"^{re.escape(args.stem)}_(\d{{6}})\.json$")
    found: list[tuple[int, str]] = []
    for name in os.listdir(args.json_dir):
        m = pattern.match(name)
        if m:
            found.append((int(m.group(1)), name))
    found.sort()
    if args.limit is not None:
        found = found[:args.limit]
    if not found:
        print("no input json", file=sys.stderr)
        return 1
    frame_list = [f for f, _ in found]

    # 2. 書き出し
    results: dict[int, dict] = {}
    bases: dict[int, str] = {}
    for n in candidates:
        block_dir = os.path.join(args.out_dir, f"block_{n}")
        os.makedirs(block_dir, exist_ok=True)
        base = os.path.join(block_dir, args.stem)
        bases[n] = base
        t0 = time.perf_counter()
        with PoseStoreWriter(base, video=args.stem, fps=args.fps,
                             block_lines=n, overwrite=True) as w:
            for frame_idx, name in found:
                with open(os.path.join(args.json_dir, name), encoding="utf-8") as fj:
                    frame = json.load(fj)
                w.write(frame_idx, frame_idx / args.fps, frame)
        write_sec = time.perf_counter() - t0
        body_bytes = os.path.getsize(f"{base}.jsonl.gz")
        index_bytes = os.path.getsize(f"{base}.idx.jsonl")
        with PoseStoreReader(base) as r:
            if len(r) != len(found):
                print(f"frame count mismatch: block_lines={n}", file=sys.stderr)
                return 1
        results[n] = {
            "block_lines": n,
            "body_bytes": body_bytes,
            "index_bytes": index_bytes,
            "size_bytes": body_bytes + index_bytes,
            "write_sec": write_sec,
            "forward_sec": [],
            "reverse_sec": [],
            "random_ms": [],
        }

    # 3. ランダム取り出しのフレーム番号
    k = min(args.random_count, len(frame_list))
    random_frames = random.Random(args.seed).sample(frame_list, k)

    # 4. 時間の測定
    for _ in range(args.repeats):
        for n in candidates:
            base = bases[n]
            res = results[n]
            with PoseStoreReader(base) as r:
                t0 = time.perf_counter()
                for _ in r.iter_frames():
                    pass
                t1 = time.perf_counter()
            res["forward_sec"].append(t1 - t0)
            with PoseStoreReader(base) as r:
                t0 = time.perf_counter()
                for _ in r.iter_frames_reverse():
                    pass
                t1 = time.perf_counter()
            res["reverse_sec"].append(t1 - t0)
            with PoseStoreReader(base) as r:
                t0 = time.perf_counter()
                for f in random_frames:
                    if r.get(f) is None:
                        print(f"get returned None: block_lines={n} frame={f}", file=sys.stderr)
                        return 1
                t1 = time.perf_counter()
            res["random_ms"].append((t1 - t0) / k * 1000)

    # 5. 集計
    for n in candidates:
        res = results[n]
        res["forward_median"] = statistics.median(res["forward_sec"])
        res["reverse_median"] = statistics.median(res["reverse_sec"])
        res["random_median_ms"] = statistics.median(res["random_ms"])
    min_size = min(results[n]["size_bytes"] for n in candidates)

    # 6. 判定
    for n in candidates:
        res = results[n]
        res["size_ratio"] = res["size_bytes"] / min_size
        res["reverse_ratio"] = res["reverse_median"] / res["forward_median"]
        res["pass_size"] = res["size_ratio"] <= SIZE_RATIO_MAX
        res["pass_reverse"] = res["reverse_ratio"] <= REVERSE_RATIO_MAX
        res["pass_random"] = res["random_median_ms"] <= RANDOM_MS_MAX
        res["passed"] = res["pass_size"] and res["pass_reverse"] and res["pass_random"]
    passed_lines = [n for n in candidates if results[n]["passed"]]
    adopted = min(passed_lines) if passed_lines else None

    # 7. 出力
    keys = ["block_lines", "body_bytes", "index_bytes", "size_bytes", "write_sec",
            "forward_sec", "reverse_sec", "random_ms", "forward_median", "reverse_median",
            "random_median_ms", "size_ratio", "reverse_ratio", "pass_size", "pass_reverse",
            "pass_random", "passed"]
    summary = {
        "json_dir": args.json_dir,
        "stem": args.stem,
        "fps": args.fps,
        "input_frames": len(found),
        "limit": args.limit,
        "repeats": args.repeats,
        "random_count": k,
        "seed": args.seed,
        "thresholds": {"size_ratio_max": SIZE_RATIO_MAX,
                       "reverse_ratio_max": REVERSE_RATIO_MAX,
                       "random_ms_max": RANDOM_MS_MAX},
        "candidates": [{key: results[n][key] for key in keys} for n in candidates],
        "adopted": adopted,
    }
    summary_parent = os.path.dirname(args.summary)
    if summary_parent:
        os.makedirs(summary_parent, exist_ok=True)
    with open(args.summary, "w", encoding="utf-8") as fs:
        json.dump(summary, fs, indent=2)
    for n in candidates:
        res = results[n]
        print(res["block_lines"], res["size_bytes"], f"{res['size_ratio']:.4f}",
              f"{res['forward_median']:.4f}", f"{res['reverse_median']:.4f}",
              f"{res['reverse_ratio']:.4f}", f"{res['random_median_ms']:.4f}", res["passed"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
