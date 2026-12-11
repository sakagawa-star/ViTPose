"""2D ポーズ推定結果の zip 形式（1 フレーム 1 JSON を zip に入れたもの）の読み書きモジュール。

新形式の zip は出力ディレクトリに並べ、旧形式の zip（旧形式のディレクトリを丸ごと zip にしたもの）と旧形式のディレクトリも
同じ読み出し器で読める。標準ライブラリのみを使う。
"""

import bisect
import json
import os
import re
import zipfile
from typing import Callable, Iterator

DEFAULT_FRAMES_PER_ZIP: int = 36000
COMPRESS_LEVEL: int = 6
HEADER_NAME: str = "header.json"
MAX_FRAME_IDX: int = 99_999_999

_ZIP_NAME_RE = re.compile(r"^(?P<video>.+)_(?P<first>\d{8})-(?P<last>\d{8})\.zip$")
_TMP_NAME_RE = re.compile(r"^(?P<video>.+)_(?P<first>\d{8})\.zip\.tmp$")
_OLD_JSON_RE = re.compile(r"^(?P<prefix>.+)_(?P<frame>\d{6,})\.json$")


def _open_zipfile(path: str, mode: str = "r") -> zipfile.ZipFile:
    return zipfile.ZipFile(path, mode)


def _replace(src: str, dst: str) -> None:
    os.replace(src, dst)


def _dumps(obj: object) -> str:
    return json.dumps(obj, separators=(",", ":"))


class PoseZipWriter:
    """フレームレコードを新形式の zip に書き出す。"""

    def __init__(self, out_dir: str, video: str, fps: float | None,
                 frames_per_zip: int = DEFAULT_FRAMES_PER_ZIP,
                 overwrite: bool = False) -> None:
        if not isinstance(video, str) or video == "" or "/" in video:
            raise ValueError(f"video must be a non-empty string without '/': {video!r}")
        if (not isinstance(frames_per_zip, int) or isinstance(frames_per_zip, bool)
                or frames_per_zip < 1):
            raise ValueError(f"frames_per_zip must be an integer >= 1: {frames_per_zip!r}")
        os.makedirs(out_dir, exist_ok=True)
        existing = []
        for name in sorted(os.listdir(out_dir)):
            m = _ZIP_NAME_RE.fullmatch(name) or _TMP_NAME_RE.fullmatch(name)
            if m is not None and m.group("video") == video:
                existing.append(os.path.join(out_dir, name))
        if existing:
            if not overwrite:
                raise FileExistsError(f"output already exists: {existing[0]}")
            for path in existing:
                os.remove(path)
        self._out_dir = out_dir
        self._video = video
        self._fps = fps
        self._frames_per_zip = frames_per_zip
        self._zf: zipfile.ZipFile | None = None
        self._key: int | None = None
        self._first: int | None = None
        self._last: int | None = None
        self._tmp_path: str | None = None
        self.last_frame_idx: int | None = None
        self.closed = False

    def write(self, frame_idx: int, elapsed_sec: float | None, frame: dict) -> None:
        if self.closed:
            raise ValueError("writer is closed")
        if (not isinstance(frame_idx, int) or isinstance(frame_idx, bool)
                or frame_idx < 0 or frame_idx > MAX_FRAME_IDX):
            raise ValueError(f"frame_idx must be an integer in [0, 99999999]: {frame_idx!r}")
        if self.last_frame_idx is not None and frame_idx <= self.last_frame_idx:
            raise ValueError(
                f"frame_idx must be strictly increasing: {frame_idx} after {self.last_frame_idx}")
        if not isinstance(frame, dict):
            raise TypeError(f"frame must be a dict: {type(frame).__name__}")
        for key, value in (("frame_idx", frame_idx), ("elapsed_sec", elapsed_sec)):
            if key in frame and frame[key] != value:
                raise ValueError(f"frame has conflicting {key}: {frame[key]!r} != {value!r}")

        record = dict(frame)
        if "frame_idx" not in record:
            record["frame_idx"] = frame_idx
        if "elapsed_sec" not in record:
            record["elapsed_sec"] = elapsed_sec

        try:
            key = frame_idx // self._frames_per_zip
            if self._zf is not None and self._key != key:
                self._finish()
            if self._zf is None:
                self._first = frame_idx
                self._tmp_path = os.path.join(
                    self._out_dir, f"{self._video}_{frame_idx:08d}.zip.tmp")
                self._zf = _open_zipfile(self._tmp_path, "w")
                self._key = key
            name = f"{self._video}_{self._first:08d}/{self._video}_{frame_idx:08d}.json"
            self._zf.writestr(name, _dumps(record), compress_type=zipfile.ZIP_DEFLATED,
                              compresslevel=COMPRESS_LEVEL)
        except OSError:
            self._abort()
            raise
        self._last = frame_idx
        self.last_frame_idx = frame_idx

    def _finish(self) -> None:
        a = self._first
        b = self._last
        header = {"video": {"name": self._video, "fps": self._fps},
                  "zip": {"first_frame": a, "last_frame": b}}
        self._zf.writestr(f"{self._video}_{a:08d}/{HEADER_NAME}", _dumps(header),
                          compress_type=zipfile.ZIP_DEFLATED, compresslevel=COMPRESS_LEVEL)
        self._zf.close()
        _replace(self._tmp_path,
                 os.path.join(self._out_dir, f"{self._video}_{a:08d}-{b:08d}.zip"))
        self._zf = None

    def _abort(self) -> None:
        if self._zf is not None:
            try:
                self._zf.close()
            except Exception:
                pass
            self._zf = None
        self.closed = True

    def close(self) -> None:
        if self.closed:
            return
        try:
            if self._zf is not None:
                self._finish()
        except OSError:
            self._abort()
            raise
        self.closed = True

    def __enter__(self) -> "PoseZipWriter":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            self.close()
        else:
            self._abort()
        return None


class PoseZipReader:
    """新形式の出力ディレクトリ、旧形式の zip、または旧形式のディレクトリからフレームレコードを読む。"""

    def __init__(self, path: str, on_bad_json: Callable[[str, int], None] | None = None) -> None:
        if not os.path.exists(path):
            raise FileNotFoundError(path)
        self._path = path
        self._closed = False
        self._cache_i: int | None = None
        self._cache_zf: zipfile.ZipFile | None = None
        self._cache_frames: list[tuple[int, str]] | None = None
        self._on_bad_json = on_bad_json
        self._dir_frames: list[tuple[int, str]] | None = None
        self._parts: list[tuple[str, int, int]] = []
        self._firsts: list[int] = []
        self._video = ""
        self._fps: float | None = None
        names: list[str] = []
        if not os.path.isdir(path):
            self._kind = "old_zip"
        else:
            names = sorted(os.listdir(path))
            has_zip = any(_ZIP_NAME_RE.fullmatch(n) or _TMP_NAME_RE.fullmatch(n)
                          for n in names)
            has_json = any(_OLD_JSON_RE.fullmatch(n) and os.path.isfile(os.path.join(path, n))
                           for n in names)
            if has_zip and has_json:
                raise ValueError(f"both zip files and json frames in: {path}")
            self._kind = "old_dir" if has_json else "new"
        self._old = self._kind != "new"
        if self._kind == "new":
            self._init_new()
        elif self._kind == "old_zip":
            self._init_old()
        else:
            self._init_old_dir(names)
        self._firsts = [p[1] for p in self._parts]

    # ---- 初期化 ----

    def _init_new(self) -> None:
        names = sorted(os.listdir(self._path))
        for name in names:
            if _TMP_NAME_RE.fullmatch(name):
                raise ValueError(f"incomplete output (temporary zip exists): {name}")
        found = []
        for name in names:
            m = _ZIP_NAME_RE.fullmatch(name)
            if m is not None:
                found.append((m.group("video"), int(m.group("first")),
                              int(m.group("last")), name))
        if not found:
            raise ValueError(f"no zip files in: {self._path}")
        if len({f[0] for f in found}) >= 2:
            raise ValueError(f"multiple video names in: {self._path}")
        found.sort(key=lambda f: f[1])
        prev_last = None
        prev_name = None
        for _, first, last, name in found:
            if first > last:
                raise ValueError(f"overlapping or invalid frame ranges: {name}, {name}")
            if prev_last is not None and first <= prev_last:
                raise ValueError(f"overlapping or invalid frame ranges: {prev_name}, {name}")
            prev_last = last
            prev_name = name
        self._video = found[0][0]
        self._parts = [(os.path.join(self._path, f[3]), f[1], f[2]) for f in found]
        zf, frames, fps = self._load_new_part(0)
        self._fps = fps
        self._cache_i = 0
        self._cache_zf = zf
        self._cache_frames = frames

    def _init_old(self) -> None:
        zf = _open_zipfile(self._path)
        try:
            frames, prefix = self._scan_old(zf)
        except BaseException:
            zf.close()
            raise
        self._video = prefix
        self._fps = None
        self._parts = [(self._path, frames[0][0], frames[-1][0])]
        self._cache_i = 0
        self._cache_zf = zf
        self._cache_frames = frames

    def _init_old_dir(self, names: list[str]) -> None:
        found = []
        for name in names:
            m = _OLD_JSON_RE.fullmatch(name)
            if m is None or not os.path.isfile(os.path.join(self._path, name)):
                continue
            found.append((int(m.group("frame")), name, m.group("prefix")))
        if len({f[2] for f in found}) >= 2:
            raise ValueError(f"multiple prefixes in directory: {self._path}")
        seen = set()
        for f in found:
            if f[0] in seen:
                raise ValueError(f"duplicate frame number {f[0]} in directory: {self._path}")
            seen.add(f[0])
        frames = sorted(((f[0], f[1]) for f in found), key=lambda t: t[0])
        self._video = found[0][2]
        self._fps = None
        self._parts = [(self._path, frames[0][0], frames[-1][0])]
        self._dir_frames = frames

    def _scan_old(self, zf: zipfile.ZipFile) -> tuple[list[tuple[int, str]], str]:
        path = self._path
        entries = [info.filename for info in zf.infolist() if not info.is_dir()]
        for name in entries:
            if name[name.rfind("/") + 1:] == HEADER_NAME:
                raise ValueError(f"new-format zip; pass the output directory instead: {path}")
        found = []
        for name in entries:
            cut = name.rfind("/") + 1
            m = _OLD_JSON_RE.fullmatch(name[cut:])
            if m is not None:
                found.append((int(m.group("frame")), name, name[:cut], m.group("prefix")))
        if not found:
            raise ValueError(f"no json frames in zip: {path}")
        if len({f[2] for f in found}) >= 2:
            raise ValueError(f"json files are in multiple directories in zip: {path}")
        if len({f[3] for f in found}) >= 2:
            raise ValueError(f"multiple prefixes in zip: {path}")
        seen = set()
        for f in found:
            if f[0] in seen:
                raise ValueError(f"duplicate frame number {f[0]} in zip: {path}")
            seen.add(f[0])
        frames = sorted(((f[0], f[1]) for f in found), key=lambda t: t[0])
        return frames, found[0][3]

    # ---- 部分の読み込み ----

    def _load_new_part(self, i: int) -> tuple[zipfile.ZipFile, list[tuple[int, str]], float | None]:
        path, a, b = self._parts[i]
        v = self._video
        base = os.path.basename(path)
        zf = _open_zipfile(path)
        prefix = f"{v}_{a:08d}/"
        try:
            try:
                header = json.loads(zf.read(f"{prefix}{HEADER_NAME}"))
                ok = (header["video"]["name"] == v
                      and header["zip"]["first_frame"] == a
                      and header["zip"]["last_frame"] == b)
                fps = header["video"]["fps"]
            except (KeyError, TypeError, ValueError):
                ok = False
                fps = None
            if ok and i != 0 and fps != self._fps:
                ok = False
            if not ok:
                raise ValueError(f"header does not match zip: {base}")
            frame_re = re.compile(re.escape(prefix + v + "_") + r"(\d{8})\.json")
            frames = []
            for name in zf.namelist():
                m = frame_re.fullmatch(name)
                if m is not None:
                    frames.append((int(m.group(1)), name))
            frames.sort(key=lambda t: t[0])
        except BaseException:
            zf.close()
            raise
        return zf, frames, fps

    def _open_part(self, i: int) -> tuple[zipfile.ZipFile | None, list[tuple[int, str]]]:
        if self._kind == "old_dir":
            return None, self._dir_frames
        if self._cache_i == i and self._cache_zf is not None:
            return self._cache_zf, self._cache_frames
        if self._cache_zf is not None:
            self._cache_zf.close()
        self._cache_i = None
        self._cache_zf = None
        self._cache_frames = None
        if self._old:
            zf = _open_zipfile(self._path)
            try:
                frames, _ = self._scan_old(zf)
            except BaseException:
                zf.close()
                raise
        else:
            zf, frames, _ = self._load_new_part(i)
        self._cache_i = i
        self._cache_zf = zf
        self._cache_frames = frames
        return zf, frames

    # ---- 読み出し ----

    def _check_open(self) -> None:
        if self._closed:
            raise ValueError("reader is closed")

    def _decode(self, data: bytes, name: str, n: int) -> dict:
        try:
            obj = json.loads(data)
        except (json.JSONDecodeError, UnicodeDecodeError):
            if self._on_bad_json is None:
                raise ValueError(f"cannot parse json: {name}") from None
            self._on_bad_json(name, n)
            return {"version": 1.3, "people": [], "frame_idx": n, "elapsed_sec": None}
        if not isinstance(obj, dict):
            raise ValueError(f"frame is not a json object: {name}")
        if self._old:
            if "frame_idx" not in obj:
                obj["frame_idx"] = n
            elif obj["frame_idx"] != n:
                raise ValueError(f"frame_idx does not match entry name: {name}")
            if "elapsed_sec" not in obj:
                obj["elapsed_sec"] = None
        return obj

    def _read_frame(self, i: int, name: str, n: int) -> dict:
        if self._kind == "old_dir":
            with open(os.path.join(self._path, name), "rb") as f:
                data = f.read()
        else:
            data = self._open_part(i)[0].read(name)
        return self._decode(data, name, n)

    @property
    def format_kind(self) -> str:
        return self._kind

    @property
    def video_name(self) -> str:
        return self._video

    @property
    def fps(self) -> float | None:
        return self._fps

    @property
    def first_frame(self) -> int:
        return self._parts[0][1]

    @property
    def last_frame(self) -> int:
        return self._parts[-1][2]

    def _target_parts(self, start: int | None, end: int | None) -> list[int]:
        if start is not None and end is not None and start > end:
            return []
        result = []
        for i, (_, first, last) in enumerate(self._parts):
            if start is not None and last < start:
                continue
            if end is not None and first > end:
                continue
            result.append(i)
        return result

    @staticmethod
    def _bounds(frames: list[tuple[int, str]], start: int | None,
                end: int | None) -> tuple[int, int]:
        lo = 0 if start is None else bisect.bisect_left(frames, (start, ""))
        hi = len(frames) if end is None else bisect.bisect_left(frames, (end + 1, ""))
        return lo, hi

    def iter_frames(self, start: int | None = None,
                    end: int | None = None) -> Iterator[dict]:
        self._check_open()
        frames = None
        for i in self._target_parts(start, end):
            frames = None
            frames = self._open_part(i)[1]
            lo, hi = self._bounds(frames, start, end)
            for k in range(lo, hi):
                self._check_open()
                n, name = frames[k]
                yield self._read_frame(i, name, n)

    def iter_frames_reverse(self, start: int | None = None,
                            end: int | None = None) -> Iterator[dict]:
        self._check_open()
        frames = None
        for i in reversed(self._target_parts(start, end)):
            frames = None
            frames = self._open_part(i)[1]
            lo, hi = self._bounds(frames, start, end)
            for k in range(hi - 1, lo - 1, -1):
                self._check_open()
                n, name = frames[k]
                yield self._read_frame(i, name, n)

    def get(self, frame_idx: int) -> dict | None:
        self._check_open()
        if not isinstance(frame_idx, int):
            return None
        i = bisect.bisect_right(self._firsts, frame_idx) - 1
        if i < 0:
            return None
        _, first, last = self._parts[i]
        if not first <= frame_idx <= last:
            return None
        if self._kind == "old_dir":
            frames = self._dir_frames
            k = bisect.bisect_left(frames, (frame_idx, ""))
            if k >= len(frames) or frames[k][0] != frame_idx:
                return None
            return self._read_frame(0, frames[k][1], frame_idx)
        zf, frames = self._open_part(i)
        if self._old:
            k = bisect.bisect_left(frames, (frame_idx, ""))
            if k >= len(frames) or frames[k][0] != frame_idx:
                return None
            name = frames[k][1]
        else:
            name = f"{self._video}_{first:08d}/{self._video}_{frame_idx:08d}.json"
        try:
            zf.getinfo(name)
        except KeyError:
            return None
        return self._decode(zf.read(name), name, frame_idx)

    def close(self) -> None:
        if self._closed:
            return
        if self._cache_zf is not None:
            self._cache_zf.close()
        self._cache_i = None
        self._cache_zf = None
        self._cache_frames = None
        self._dir_frames = None
        self._closed = True

    def __enter__(self) -> "PoseZipReader":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
