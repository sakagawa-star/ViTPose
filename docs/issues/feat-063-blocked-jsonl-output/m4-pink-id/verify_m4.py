"""M4 の実データの出力の確認スクリプト（feat-063 M4 FR-002・FR-004）。

サブコマンド:
  compare-old  基準実行の出力と、改修後の旧形式の入力の出力の比較
  check-new    改修後の新形式の入力の出力の確認
"""
import argparse
import hashlib
import itertools
import json
import os
import re
import sys
from pathlib import Path

import cv2

_SCRIPTS = str(Path(__file__).resolve().parents[4] / "scripts")
sys.path.insert(0, _SCRIPTS)
from pose_zip import PoseZipReader  # noqa: E402

ADDED = ("pink_id", "pink_ratio", "bb_index", "iou_with_prev", "selection_score",
         "roi_mode", "roi_bbox")


class Checks:
    def __init__(self) -> None:
        self.results = {}
        self.info = {}

    def add(self, cid: str, desc: str, passed: bool, reason: str | None = None) -> None:
        self.results[cid] = {"passed": bool(passed), "reason": None if passed else reason}
        if passed:
            print(f"PASS {cid} {desc}")
        else:
            print(f"FAIL {cid} {desc}: {reason}")

    def finish(self, summary_path: str) -> int:
        ok = all(r["passed"] for r in self.results.values())
        print("ALL PASS" if ok else "NOT ALL PASS")
        with open(summary_path, "w") as f:
            json.dump({"checks": self.results, "info": self.info, "passed": ok},
                      f, indent=2)
        return 0 if ok else 2


def md5_of(path: str) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def dir_zip_stats(path: str) -> tuple[int, int]:
    names = [n for n in os.listdir(path) if n.endswith(".zip")]
    total = sum(os.path.getsize(os.path.join(path, n)) for n in names)
    return len(names), total


def compare_old(args: argparse.Namespace) -> int:
    ck = Checks()
    old_list = []
    for name in os.listdir(args.old_dir):
        m = re.fullmatch(r"^(.+)_(\d{6,})\.json$", name)
        if m:
            old_list.append((int(m.group(2)), name, m.group(1)))
    old_list.sort(key=lambda x: x[0])
    new = PoseZipReader(args.new_dir)

    cap = cv2.VideoCapture(args.video)
    elapsed = []
    while True:
        ret, _ = cap.read()
        if not ret:
            break
        elapsed.append(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
    cap_fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    video_fps = float(cap_fps) if cap_fps > 0 else None

    prefixes = {p for _, _, p in old_list}
    ok = len(prefixes) == 1 and new.video_name in prefixes
    ck.add("O1", "video_name matches old file prefix", ok,
           f"new={new.video_name!r}, old prefixes={sorted(prefixes)[:3]}")

    ck.add("O2", "fps equals video fps", new.fps == video_fps,
           f"new={new.fps}, video={video_fps}")

    new_idx = {r["frame_idx"] for r in new.iter_frames()}
    old_idx = {n for n, _, _ in old_list}
    reason = None
    if new_idx != old_idx:
        diff = sorted(new_idx ^ old_idx)
        reason = f"first differing frame {diff[0]}"
    ck.add("O3", "frame index sets match", reason is None, reason)

    reason = None
    for rec, old in itertools.zip_longest(new.iter_frames(), old_list, fillvalue=None):
        if rec is None or old is None:
            reason = "length mismatch" + (f" at frame {old[0]}" if old else "")
            break
        with open(os.path.join(args.old_dir, old[1])) as f:
            old_d = json.load(f)
        new_d = {k: v for k, v in rec.items() if k not in ("frame_idx", "elapsed_sec")}
        if new_d != old_d:
            reason = f"first mismatch at frame {rec['frame_idx']}"
            break
    ck.add("O4", "records equal old JSON excluding frame_idx/elapsed_sec", reason is None, reason)

    reason = None
    for rec in new.iter_frames():
        fi = rec["frame_idx"]
        if fi >= len(elapsed) or rec["elapsed_sec"] != elapsed[fi]:
            reason = f"first mismatch at frame {fi}"
            break
    ck.add("O5", "elapsed_sec equals acquired elapsed time", reason is None, reason)

    md5_old = md5_of(args.old_vis)
    md5_new = md5_of(args.new_vis)
    ck.add("O6", "visualization MD5 match", md5_old == md5_new,
           f"old={md5_old}, new={md5_new}")

    vc = cv2.VideoCapture(args.old_vis)
    old_vis_frames = int(vc.get(cv2.CAP_PROP_FRAME_COUNT))
    vc.release()
    zcount, zbytes = dir_zip_stats(args.new_dir)
    ck.info.update({
        "old_count": len(old_list),
        "new_count": len(new_idx),
        "old_vis_md5": md5_old,
        "new_vis_md5": md5_new,
        "old_vis_frame_count": old_vis_frames,
        "old_vis_bytes": os.path.getsize(args.old_vis),
        "new_vis_bytes": os.path.getsize(args.new_vis),
        "new_zip_count": zcount,
        "new_zip_total_bytes": zbytes,
    })
    new.close()
    return ck.finish(args.summary)


def check_new(args: argparse.Namespace) -> int:
    ck = Checks()
    inp = PoseZipReader(args.in_dir)
    out = PoseZipReader(args.out_dir)

    ck.add("N1", "video_name and fps match",
           out.video_name == inp.video_name and out.fps == inp.fps,
           f"in=({inp.video_name!r}, {inp.fps}), out=({out.video_name!r}, {out.fps})")

    in_names = {n for n in os.listdir(args.in_dir) if n.endswith(".zip")}
    out_names = set(os.listdir(args.out_dir))
    ck.add("N2", "output file names match input zip names", out_names == in_names,
           f"only in input={sorted(in_names - out_names)[:3]}, "
           f"only in output={sorted(out_names - in_names)[:3]}")

    reason = None
    for a, b in itertools.zip_longest(inp.iter_frames(), out.iter_frames(), fillvalue=None):
        if a is None or b is None:
            fi = (a or b)["frame_idx"]
            reason = f"length mismatch at frame {fi}"
            break
        b2 = dict(b)
        b2["people"] = [{k: v for k, v in p.items() if k not in ADDED}
                        for p in b.get("people", [])]
        if b2 != a:
            reason = f"first mismatch at frame {a['frame_idx']}"
            break
    ck.add("N3", "output equals input excluding added keys", reason is None, reason)

    required = ("pink_id", "pink_ratio", "bb_index", "iou_with_prev", "selection_score")
    reason = None
    out_count = 0
    pink1_frames = 0
    for rec in out.iter_frames():
        out_count += 1
        fi = rec["frame_idx"]
        n1 = 0
        for p in rec.get("people", []):
            if any(k not in p for k in required):
                reason = reason or f"missing key at frame {fi}"
            elif p["pink_id"] not in (1, -1):
                reason = reason or f"invalid pink_id at frame {fi}"
            elif p["pink_id"] == 1:
                n1 += 1
        if n1 > 1:
            reason = reason or f"multiple pink_id=1 at frame {fi}"
        if n1 >= 1:
            pink1_frames += 1
    ck.add("N4", "added keys present and pink_id valid", reason is None, reason)

    in_count = sum(1 for _ in inp.iter_frames())
    zcount, zbytes = dir_zip_stats(args.out_dir)
    ck.info.update({
        "in_count": in_count,
        "out_count": out_count,
        "pink1_frames": pink1_frames,
        "out_zip_count": zcount,
        "out_zip_total_bytes": zbytes,
    })
    inp.close()
    out.close()
    return ck.finish(args.summary)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify M4 outputs")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("compare-old", help="Compare baseline output with new output from old-format input")
    p1.add_argument("--video", required=True)
    p1.add_argument("--old-dir", required=True, help="Baseline output directory of old-format JSON")
    p1.add_argument("--new-dir", required=True, help="Output directory after modification")
    p1.add_argument("--old-vis", required=True)
    p1.add_argument("--new-vis", required=True)
    p1.add_argument("--summary", required=True)
    p1.set_defaults(func=compare_old)

    p2 = sub.add_parser("check-new", help="Check output from new-format input")
    p2.add_argument("--in-dir", required=True)
    p2.add_argument("--out-dir", required=True)
    p2.add_argument("--summary", required=True)
    p2.set_defaults(func=check_new)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
