"""旧形式（1 フレーム 1 ファイル）の JSON（ディレクトリまたは zip）を新形式（pose_store）に変換する（feat-063 M3）。

使い方:
    uv run python scripts/convert_json_to_pose_store.py (--json-dir DIR | --json-zip ZIP) \
        [--video PATH | --fps FPS] --out BASE [--block-lines N] [--overwrite]
"""
import argparse
import fractions
import json
import os
import re
import sys
import time
import zipfile
import zlib
from pathlib import Path

import cv2

from pose_store import DEFAULT_BLOCK_LINES, PoseStoreWriter

_JSON_NAME_RE = re.compile(r"^(.+)_(\d{6,})\.json$")

_EPILOG = """\
例 1（fps が分からない場合。zip を展開せずに変換し、fps と経過時間は null にする）:
  uv run python scripts/convert_json_to_pose_store.py --json-zip IN/NAME_json.zip --out OUT/NAME
例 2（動画がなく、fps が分かっている場合。経過時間はフレーム番号 ÷ fps）:
  uv run python scripts/convert_json_to_pose_store.py --json-zip IN/NAME_json.zip --fps 60000/1001 --out OUT/NAME
例 3（動画がある場合。fps と経過時間を動画から取る）:
  uv run python scripts/convert_json_to_pose_store.py --json-dir IN/NAME_json --video IN/NAME.mp4 --out OUT/NAME

--fps には動画の fps を書く。59.94 fps の動画は、ふつう 60000/1001 fps である。
そのときは --fps 60000/1001 と書く（--fps 59.94 は 59.94 ちょうどとして扱う）。
"""


class ConversionError(Exception):
    """入力の誤りを表す例外。メッセージは利用者向けの 1 行。"""


def _sort_and_check(frames: list[tuple[int, str]]) -> list[tuple[int, str]]:
    frames = sorted(frames)
    for i in range(1, len(frames)):
        if frames[i][0] == frames[i - 1][0]:
            raise ConversionError(
                f"duplicate frame number {frames[i][0]}: {frames[i - 1][1]}, {frames[i][1]}")
    return frames


def list_json_frames(json_dir: str) -> tuple[list[tuple[int, str]], int]:
    """旧形式の JSON を列挙する。

    戻り値は「(フレーム番号, ファイル名) のフレーム番号昇順のリスト」と
    「旧形式の JSON に当たらなかったディレクトリ内の項目の数」。
    """
    try:
        entries = os.listdir(json_dir)
    except OSError:
        raise ConversionError(f"cannot list json dir: {json_dir}") from None
    frames: list[tuple[int, str]] = []
    ignored = 0
    for name in entries:
        m = _JSON_NAME_RE.fullmatch(name)
        if m is None:
            ignored += 1
        else:
            frames.append((int(m.group(2)), name))
    return _sort_and_check(frames), ignored


def list_zip_frames(zf: zipfile.ZipFile) -> tuple[list[tuple[int, str]], int]:
    """旧形式の zip の旧形式の JSON を列挙する。

    戻り値は「(フレーム番号, zip の中の項目名) のフレーム番号昇順のリスト」と
    「ディレクトリでない項目のうち、旧形式の JSON に当たらなかったものの数」。
    """
    found: list[tuple[int, str, str]] = []
    ignored = 0
    for info in zf.infolist():
        if info.is_dir():
            continue
        head, sep, base = info.filename.rpartition("/")
        dir_part = head + sep
        m = _JSON_NAME_RE.fullmatch(base)
        if m is None:
            ignored += 1
        else:
            found.append((int(m.group(2)), info.filename, dir_part))
    dirs = sorted({d for _, _, d in found})
    if len(dirs) >= 2:
        raise ConversionError(
            f"json files are in multiple directories in zip: {dirs[0]!r}, {dirs[1]!r}")
    return _sort_and_check([(n, name) for n, name, _ in found]), ignored


def prefix_of(name: str) -> str:
    """ファイル名または zip の中の項目名から接頭辞を返す。"""
    return _JSON_NAME_RE.fullmatch(name.rsplit("/", 1)[-1]).group(1)


def parse_fps(text: str) -> fractions.Fraction:
    """指定 fps を有理数にする。誤りは ConversionError。"""
    try:
        q = fractions.Fraction(text)
    except (ValueError, ZeroDivisionError):
        q = None
    if q is None or q <= 0:
        raise ConversionError(
            f"invalid --fps {text!r}: give a positive number such as 30 or 60000/1001")
    return q


def _remove_outputs(body_path: str, index_path: str) -> None:
    for path in (body_path, index_path):
        if os.path.isfile(path):
            os.remove(path)


def main(argv: list[str] | None = None) -> int:
    start = time.perf_counter()
    parser = argparse.ArgumentParser(
        description="旧形式の JSON（ディレクトリまたは zip）を新形式に変換する",
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=_EPILOG)
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--json-dir", type=str, help="旧形式の JSON ディレクトリ")
    src_group.add_argument("--json-zip", type=str, help="旧形式の zip")
    fps_group = parser.add_mutually_exclusive_group(required=False)
    fps_group.add_argument("--video", type=str, help="対応する動画ファイル")
    fps_group.add_argument("--fps", type=str,
                           help="指定 fps（動画を使わない変換）。10 進数または分数（例: 30、60000/1001）")
    parser.add_argument("--out", type=str, required=True, help="出力ベースパス（拡張子なし）")
    parser.add_argument("--block-lines", type=int, default=DEFAULT_BLOCK_LINES,
                        help="ブロック行数")
    parser.add_argument("--overwrite", action="store_true",
                        help="既存の本体ファイル・索引ファイルを置き換える")
    args = parser.parse_args(argv)
    if args.block_lines < 1:
        print(f"ERROR: --block-lines must be >= 1: {args.block_lines}", file=sys.stderr)
        return 1

    body_path = f"{args.out}.jsonl.gz"
    index_path = f"{args.out}.idx.jsonl"
    cap = None
    zf = None
    try:
        try:
            fps_q = parse_fps(args.fps) if args.fps is not None else None
            if args.json_dir is not None:
                src = args.json_dir
                frames, ignored = list_json_frames(args.json_dir)
            else:
                src = args.json_zip
                try:
                    zf = zipfile.ZipFile(args.json_zip)
                except (OSError, zipfile.BadZipFile):
                    raise ConversionError(f"cannot open zip: {args.json_zip}") from None
                frames, ignored = list_zip_frames(zf)
            if not frames:
                raise ConversionError(
                    f"no json files matching <prefix>_<frame>.json in {src}")
            if args.video is not None:
                video_name = Path(args.video).stem
            else:
                prefixes = sorted({prefix_of(name) for _, name in frames})
                if len(prefixes) >= 2:
                    raise ConversionError(
                        f"json files have multiple prefixes: {prefixes[0]}, {prefixes[1]}")
                video_name = prefixes[0]
            if not args.overwrite:
                for path in (body_path, index_path):
                    if os.path.exists(path):
                        raise ConversionError(f"output already exists: {path}")
            if args.video is not None:
                cap = cv2.VideoCapture(args.video)
                if not cap.isOpened():
                    raise ConversionError(f"cannot open video: {args.video}")
                fps = cap.get(cv2.CAP_PROP_FPS)
                if fps <= 0:
                    raise ConversionError(f"invalid fps {fps} in video: {args.video}")
            elif fps_q is not None:
                fps = float(fps_q)
            else:
                fps = None
        except ConversionError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1

        parent = os.path.dirname(args.out)
        if parent != "":
            os.makedirs(parent, exist_ok=True)
        try:
            writer = PoseStoreWriter(args.out, video=video_name, fps=fps,
                                     block_lines=args.block_lines, overwrite=args.overwrite)
        except FileExistsError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 1
        except BaseException as e:
            _remove_outputs(body_path, index_path)
            if isinstance(e, OSError):
                print(f"ERROR: {e}", file=sys.stderr)
                return 1
            raise

        try:
            pos = -1
            elapsed = None
            for frame_idx, name in frames:
                if cap is not None:
                    while pos < frame_idx:
                        ret, _ = cap.read()
                        if not ret:
                            raise ConversionError(
                                f"video has only {pos + 1} frames but json has frame {frame_idx}")
                        pos += 1
                        elapsed = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                elif fps_q is not None:
                    elapsed = float(fractions.Fraction(frame_idx) / fps_q)
                else:
                    elapsed = None
                try:
                    if zf is None:
                        with open(os.path.join(args.json_dir, name), encoding="utf-8") as f:
                            frame = json.load(f)
                    else:
                        try:
                            data = zf.read(name)
                        except (zipfile.BadZipFile, zlib.error):
                            raise ConversionError(f"cannot read zip entry: {name}") from None
                        frame = json.loads(data.decode("utf-8"))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    raise ConversionError(f"cannot parse json: {name}") from None
                if not isinstance(frame, dict):
                    raise ConversionError(f"json top level is not an object: {name}")
                writer.write(frame_idx, elapsed, frame)
            writer.close()
        except BaseException as e:
            try:
                writer.close()
            except BaseException:
                pass
            _remove_outputs(body_path, index_path)
            if isinstance(e, (ConversionError, ValueError, OSError)):
                print(f"ERROR: {e}", file=sys.stderr)
                return 1
            raise

        written = len(frames)
        print(f"written frames: {written}")
        print(f"missing frame numbers: {frames[-1][0] + 1 - written}")
        print(f"ignored entries: {ignored}")
        print(f"fps: {fps}")
        print(f"block_lines: {args.block_lines}")
        print(f"output: {body_path}, {index_path}")
        print(f"wall_sec: {time.perf_counter() - start:.1f}")
        print(f"video: {video_name}")
        if args.video is not None:
            print(f"fps source: video {args.video}")
        elif fps_q is not None:
            print(f"fps source: --fps {args.fps} (= {fps_q.numerator}/{fps_q.denominator})")
        else:
            print("fps source: none")
        return 0
    finally:
        if cap is not None:
            cap.release()
        if zf is not None:
            zf.close()


if __name__ == "__main__":
    sys.exit(main())
