"""M4b の実データの出力の確認スクリプト（feat-063 M4b FR-004 基準 3、FR-006 基準 1・3）。

サブコマンド:
  compare-dir  旧形式のディレクトリ 2 つの、ファイル名の集合と各ファイルのバイト列の比較
"""
import argparse
import hashlib
import json
import os
import sys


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


def compare_dir(args: argparse.Namespace) -> int:
    checks = Checks()
    old_names = set(os.listdir(args.old_dir))
    new_names = set(os.listdir(args.new_dir))
    checks.info["old_count"] = len(old_names)
    checks.info["new_count"] = len(new_names)

    only_old = sorted(old_names - new_names)
    only_new = sorted(new_names - old_names)
    if not only_old and not only_new:
        checks.add("D1", "directory entry names match", True)
    else:
        parts = [f"only in old: {len(only_old)}"
                 + (f" (first {only_old[0]})" if only_old else ""),
                 f"only in new: {len(only_new)}"
                 + (f" (first {only_new[0]})" if only_new else "")]
        checks.add("D1", "directory entry names match", False, ", ".join(parts))

    mismatched = []
    for name in sorted(old_names & new_names):
        with open(os.path.join(args.old_dir, name), "rb") as fa, \
                open(os.path.join(args.new_dir, name), "rb") as fb:
            if fa.read() != fb.read():
                mismatched.append(name)
    if not mismatched:
        checks.add("D2", "file bytes match", True)
    else:
        checks.add("D2", "file bytes match", False,
                   f"first mismatch {mismatched[0]}, {len(mismatched)} files differ")

    if args.old_vis is not None:
        a = md5_of(args.old_vis)
        b = md5_of(args.new_vis)
        checks.info["old_vis_md5"] = a
        checks.info["new_vis_md5"] = b
        if a == b:
            checks.add("D3", "visualization MD5 match", True)
        else:
            checks.add("D3", "visualization MD5 match", False, f"old {a}, new {b}")
    return checks.finish(args.summary)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("compare-dir")
    p.add_argument("--old-dir", required=True)
    p.add_argument("--new-dir", required=True)
    p.add_argument("--old-vis", default=None)
    p.add_argument("--new-vis", default=None)
    p.add_argument("--summary", required=True)
    args = parser.parse_args()
    if (args.old_vis is None) != (args.new_vis is None):
        parser.error("--old-vis and --new-vis must be given together")
    return compare_dir(args)


if __name__ == "__main__":
    sys.exit(main())
