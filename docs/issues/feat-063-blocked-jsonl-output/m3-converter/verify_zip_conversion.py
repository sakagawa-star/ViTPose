"""feat-063 M3: 動画を使わない変換（旧形式の zip）の結果を旧形式の zip と突き合わせる（FR-005）。

本番データの名前（ヘッダの video・接頭辞・ファイル名・パス）は標準出力にも結果の JSON にも書かない。
"""
import argparse
import itertools
import json
import os
import re
import sys
import zipfile
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))

from pose_store import PoseStoreReader  # noqa: E402

_JSON_NAME_RE = re.compile(r"^(.+)_(\d{6,})\.json$")
_MAX_EXAMPLES = 10


def main() -> int:
    parser = argparse.ArgumentParser(description="変換結果の確認（zip）")
    parser.add_argument("--json-zip", type=str, required=True)
    parser.add_argument("--fps", type=str, default=None)
    parser.add_argument("--base", type=str, required=True)
    parser.add_argument("--block-lines", type=int, required=True)
    parser.add_argument("--summary", type=str, required=True)
    args = parser.parse_args()

    q = Fraction(args.fps) if args.fps is not None else None
    zf = zipfile.ZipFile(args.json_zip)
    try:
        json_files = []
        prefixes = set()
        for info in zf.infolist():
            if info.is_dir():
                continue
            m = _JSON_NAME_RE.fullmatch(info.filename.rsplit("/", 1)[-1])
            if m is not None:
                json_files.append((int(m.group(2)), info.filename))
                prefixes.add(m.group(1))
        json_files.sort()

        basename = os.path.basename(args.base)
        names = sorted(os.listdir(os.path.dirname(args.base)))
        files_ok = set(names) == {basename + ".jsonl.gz", basename + ".idx.jsonl"}
        prefix_single = len(prefixes) == 1

        reader = PoseStoreReader(args.base)
        header = reader.header
        video_matches = prefix_single and header.get("video") == next(iter(prefixes))
        header_ok = (video_matches
                     and header == {"format": "pose-store-jsonl", "format_version": 1,
                                    "video": next(iter(prefixes)),
                                    "fps": float(q) if q is not None else None,
                                    "block_lines": args.block_lines})
        count = len(reader)
        count_ok = count == len(json_files)

        elapsed_key = "elapsed_exact" if q is not None else "elapsed_null"
        keys = ("frame_idx", "content", elapsed_key)
        mismatch = {k: 0 for k in keys}
        examples: dict[str, list[int]] = {k: [] for k in keys}
        record_count = 0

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
            orig = json.loads(zf.read(name).decode("utf-8"))
            body = {k: v for k, v in rec.items() if k not in ("frame_idx", "elapsed_sec")}
            if body != orig:
                bad("content", num)
            if q is not None:
                if rec["elapsed_sec"] != float(Fraction(num) / q):
                    bad("elapsed_exact", num)
            elif rec["elapsed_sec"] is not None:
                bad("elapsed_null", num)
        reader.close()
    finally:
        zf.close()

    iterated_ok = record_count == len(json_files)
    checks = {
        "files": {"pass": files_ok, "count": len(names)},
        "prefix_single": {"pass": prefix_single},
        "header": {"pass": header_ok, "video_matches_prefix": video_matches,
                   "actual_fps": header.get("fps"),
                   "actual_block_lines": header.get("block_lines")},
        "count": {"pass": count_ok, "actual": count},
        "iterated": {"pass": iterated_ok, "actual": record_count},
    }
    for k in keys:
        checks[k] = {"pass": mismatch[k] == 0, "mismatch": mismatch[k], "examples": examples[k]}
    passed = all(c["pass"] for c in checks.values())
    summary = {"fps_arg": args.fps, "block_lines": args.block_lines,
               "json_count": len(json_files), "record_count": record_count,
               "prefix_count": len(prefixes), "checks": checks, "passed": passed}
    with open(args.summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"passed: {passed}")
    for k, c in checks.items():
        print(f"{k}: {c['pass']}")
    return 0 if passed else 2


if __name__ == "__main__":
    sys.exit(main())
