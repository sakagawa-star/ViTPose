"""2D ポーズ推定結果のブロック圧縮 JSONL 形式の読み書きモジュール（feat-063 M1）。

本体ファイル `{base}.jsonl.gz`（gzip メンバーを連結したもの）と
索引ファイル `{base}.idx.jsonl` の 2 ファイルを扱う。標準ライブラリのみを使う。
"""
import bisect
import gzip
import json
import logging
import os
import zlib
from typing import BinaryIO, Iterator

DEFAULT_BLOCK_LINES: int = 100
FORMAT_NAME = "pose-store-jsonl"
INDEX_FORMAT_NAME = "pose-store-index"
FORMAT_VERSION = 1
COMPRESS_LEVEL = 6

_READ_CHUNK = 1024 * 1024
_INDEX_KEYS = ("offset", "length", "first_frame", "last_frame", "count")

logger = logging.getLogger("pose_store")


def _dumps(obj: object) -> str:
    return json.dumps(obj, separators=(",", ":"))


def _compress(text: str) -> bytes:
    return gzip.compress(text.encode("utf-8"), compresslevel=COMPRESS_LEVEL, mtime=0)


def _decompress_member(f: BinaryIO, pos: int, length: int | None) -> tuple[bytes, int]:
    """位置 pos の gzip メンバー 1 個を展開し、(展開後のバイト列, 消費バイト数) を返す。
    length が None のときはメンバーの終端を探しながら読む。展開できない場合は ValueError。"""
    d = zlib.decompressobj(wbits=31)
    f.seek(pos)
    fed = 0
    out: list[bytes] = []
    try:
        if length is not None:
            chunk = f.read(length)
            fed += len(chunk)
            out.append(d.decompress(chunk))
        else:
            while not d.eof:
                chunk = f.read(_READ_CHUNK)
                if not chunk:
                    break
                fed += len(chunk)
                out.append(d.decompress(chunk))
    except zlib.error as e:
        raise ValueError(f"cannot decompress member at offset {pos}: {e}") from e
    if not d.eof:
        raise ValueError(f"incomplete gzip member at offset {pos}")
    consumed = fed - len(d.unused_data)
    if length is not None and consumed != length:
        raise ValueError(f"member length mismatch at offset {pos}: {consumed} != {length}")
    return b"".join(out), consumed


class PoseStoreWriter:
    def __init__(self, base: str, video: str, fps: float,
                 block_lines: int = DEFAULT_BLOCK_LINES,
                 overwrite: bool = False) -> None:
        if not isinstance(block_lines, int) or isinstance(block_lines, bool) or block_lines < 1:
            raise ValueError(f"block_lines must be an integer >= 1: {block_lines!r}")
        body_path = f"{base}.jsonl.gz"
        index_path = f"{base}.idx.jsonl"
        if not overwrite:
            for path in (body_path, index_path):
                if os.path.exists(path):
                    raise FileExistsError(f"output already exists: {path}")
        self._body = open(body_path, "wb")
        self._index = None
        try:
            self._index = open(index_path, "wb")
            header = {
                "format": FORMAT_NAME,
                "format_version": FORMAT_VERSION,
                "video": video,
                "fps": fps,
                "block_lines": block_lines,
            }
            header_member = _compress(_dumps(header) + "\n")
            self._body.write(header_member)
            self._body.flush()
            index_header = {
                "format": INDEX_FORMAT_NAME,
                "format_version": FORMAT_VERSION,
                "header_length": len(header_member),
            }
            self._index.write((_dumps(index_header) + "\n").encode("utf-8"))
            self._index.flush()
        except BaseException:
            for f in (self._body, self._index):
                if f is not None:
                    try:
                        f.close()
                    except OSError:
                        pass
            raise
        self._block_lines = block_lines
        self._offset = len(header_member)
        self._buffer: list[str] = []
        self._buf_first: int | None = None
        self._buf_last: int | None = None
        self._last_frame_idx: int | None = None
        self._closed = False
        self._failed = False

    def write(self, frame_idx: int, elapsed_sec: float | None, frame: dict) -> None:
        if self._closed:
            raise ValueError("writer is closed")
        if not isinstance(frame_idx, int) or isinstance(frame_idx, bool) or frame_idx < 0:
            raise ValueError(f"frame_idx must be a non-negative integer: {frame_idx!r}")
        if self._last_frame_idx is not None and frame_idx <= self._last_frame_idx:
            raise ValueError(
                f"frame_idx must be strictly increasing: {frame_idx} after {self._last_frame_idx}")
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
        self._buffer.append(_dumps(record))
        if self._buf_first is None:
            self._buf_first = frame_idx
        self._buf_last = frame_idx
        self._last_frame_idx = frame_idx
        if len(self._buffer) >= self._block_lines:
            self._flush_block()

    def _append_index_record(self, record: dict) -> None:
        self._index.write((_dumps(record) + "\n").encode("utf-8"))
        self._index.flush()

    def _flush_block(self) -> None:
        if not self._buffer:
            return
        member = _compress("".join(line + "\n" for line in self._buffer))
        record = {
            "offset": self._offset,
            "length": len(member),
            "first_frame": self._buf_first,
            "last_frame": self._buf_last,
            "count": len(self._buffer),
        }
        try:
            self._body.write(member)
            self._body.flush()
            self._append_index_record(record)
        except OSError:
            self._failed = True
            self._buffer = []
            for f in (self._body, self._index):
                try:
                    f.close()
                except OSError:
                    pass
            self._closed = True
            raise
        self._offset += len(member)
        self._buffer = []
        self._buf_first = None
        self._buf_last = None

    def close(self) -> None:
        if self._closed:
            return
        self._flush_block()
        self._body.close()
        self._index.close()
        self._closed = True

    def __enter__(self) -> "PoseStoreWriter":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


class _BlockRecords(list):
    pass


def _parse_records(data: bytes) -> list[dict]:
    return [json.loads(line) for line in data.decode("utf-8").splitlines()]


class PoseStoreReader:
    def __init__(self, base: str) -> None:
        self._body_path = f"{base}.jsonl.gz"
        self._index_path = f"{base}.idx.jsonl"
        self._f = open(self._body_path, "rb")
        try:
            try:
                data, header_size = _decompress_member(self._f, 0, None)
                header = json.loads(data.decode("utf-8").splitlines()[0])
            except (ValueError, IndexError):
                raise ValueError("cannot read header") from None
            if (not isinstance(header, dict)
                    or header.get("format") != FORMAT_NAME
                    or header.get("format_version") != FORMAT_VERSION):
                fmt = header.get("format") if isinstance(header, dict) else None
                ver = header.get("format_version") if isinstance(header, dict) else None
                raise ValueError(f"unsupported format: {fmt!r} version {ver!r}")
            self._header = header
            self._header_size = header_size
            self._blocks: list[dict] = self._build_blocks()
        except BaseException:
            self._f.close()
            raise
        self._firsts = [b["first_frame"] for b in self._blocks]
        self._cache_no: int | None = None
        self._cache: _BlockRecords | None = None

    def _build_blocks(self) -> list[dict]:
        body_size = os.path.getsize(self._body_path)
        blocks: list[dict] = []
        index_exists = os.path.exists(self._index_path)
        use_index = False
        index_header_invalid = False
        scan_from = self._header_size
        if index_exists:
            with open(self._index_path, "rb") as fi:
                lines = fi.read().split(b"\n")
            index_header = None
            try:
                index_header = json.loads(lines[0])
            except ValueError:
                pass
            header_length = (index_header.get("header_length")
                             if isinstance(index_header, dict) else None)
            if (isinstance(index_header, dict)
                    and index_header.get("format") == INDEX_FORMAT_NAME
                    and index_header.get("format_version") == FORMAT_VERSION
                    and isinstance(header_length, int)
                    and not isinstance(header_length, bool)
                    and header_length >= 0):
                use_index = True
                scan_from = header_length
                for line in lines[1:]:
                    if not line:
                        break
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        break
                    if not isinstance(rec, dict) or any(k not in rec for k in _INDEX_KEYS):
                        break
                    if rec["offset"] + rec["length"] > body_size:
                        break
                    blocks.append({k: rec[k] for k in _INDEX_KEYS})
                if blocks:
                    scan_from = blocks[-1]["offset"] + blocks[-1]["length"]
            else:
                index_header_invalid = True
                logger.warning("index header is invalid; rebuilding from body")
        recovered = 0
        pos = scan_from
        while pos < body_size:
            try:
                data, consumed = _decompress_member(self._f, pos, None)
                records = _parse_records(data)
                frames = [r["frame_idx"] for r in records]
                block = {
                    "offset": pos,
                    "length": consumed,
                    "first_frame": min(frames),
                    "last_frame": max(frames),
                    "count": len(records),
                }
            except (ValueError, KeyError, TypeError):
                logger.warning(
                    f"truncated or corrupt block at offset {pos}; ignored {body_size - pos} bytes")
                break
            blocks.append(block)
            recovered += 1
            pos += consumed
        if recovered >= 1 and not index_header_invalid:
            if index_exists:
                logger.warning(f"index is incomplete; recovered {recovered} blocks from body")
            else:
                logger.warning(f"index not found; rebuilt {recovered} blocks from body")
        return blocks

    @property
    def header(self) -> dict:
        return dict(self._header)

    def __len__(self) -> int:
        return sum(b["count"] for b in self._blocks)

    def _load_block(self, block_no: int) -> _BlockRecords:
        if self._cache_no == block_no and self._cache is not None:
            return self._cache
        self._cache_no = None
        self._cache = None
        block = self._blocks[block_no]
        try:
            data, _ = _decompress_member(self._f, block["offset"], block["length"])
        except ValueError:
            raise ValueError(f"corrupt block {block_no} at offset {block['offset']}") from None
        records = _BlockRecords(_parse_records(data))
        del data
        self._cache_no = block_no
        self._cache = records
        return records

    def _target_blocks(self, start: int | None, end: int | None) -> list[int]:
        if start is not None and end is not None and start > end:
            return []
        return [
            i for i, b in enumerate(self._blocks)
            if (start is None or b["last_frame"] >= start)
            and (end is None or b["first_frame"] <= end)
        ]

    def iter_frames(self, start: int | None = None,
                    end: int | None = None) -> Iterator[dict]:
        records = None
        for block_no in self._target_blocks(start, end):
            records = None
            records = self._load_block(block_no)
            for rec in records:
                idx = rec["frame_idx"]
                if (start is None or idx >= start) and (end is None or idx <= end):
                    yield rec
        records = None

    def iter_frames_reverse(self, start: int | None = None,
                            end: int | None = None) -> Iterator[dict]:
        records = None
        for block_no in reversed(self._target_blocks(start, end)):
            records = None
            records = self._load_block(block_no)
            for rec in reversed(records):
                idx = rec["frame_idx"]
                if (start is None or idx >= start) and (end is None or idx <= end):
                    yield rec
        records = None

    def get(self, frame_idx: int) -> dict | None:
        pos = bisect.bisect_right(self._firsts, frame_idx) - 1
        if pos < 0 or self._blocks[pos]["last_frame"] < frame_idx:
            return None
        records = self._load_block(pos)
        for rec in records:
            if rec["frame_idx"] == frame_idx:
                return rec
        return None

    def close(self) -> None:
        if not self._f.closed:
            self._f.close()

    def __enter__(self) -> "PoseStoreReader":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
