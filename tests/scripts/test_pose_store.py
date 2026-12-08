"""feat-063 M1: pose_store モジュールの自動テスト"""
import gc
import gzip
import json
import logging
import math
import os
import shutil
import weakref

import pytest

import pose_store
from pose_store import PoseStoreReader, PoseStoreWriter

FPS = 30.0
HEADER = {"format": "pose-store-jsonl", "format_version": 1, "video": "cam01",
          "fps": 30.0, "block_lines": 1000}


def make_frame(i: int) -> dict:
    people = [] if i % 3 == 0 else [{
        "person_id": [-1],
        "pose_keypoints_2d": [float(i), float(i) + 0.5, 0.9],
        "bbox": [1.0, 2.0, 3.0, 4.0],
    }]
    return {"version": 1.3, "people": people}


def expected(i: int) -> dict:
    return {**make_frame(i), "frame_idx": i, "elapsed_sec": i / FPS}


def write_frames(base, n: int, block_lines: int | None = None) -> None:
    kwargs = {} if block_lines is None else {"block_lines": block_lines}
    with PoseStoreWriter(str(base), "cam01", FPS, **kwargs) as w:
        for i in range(n):
            w.write(i, i / FPS, make_frame(i))


def read_index(tmp_path) -> list[dict]:
    lines = (tmp_path / "cam01.idx.jsonl").read_text().splitlines()
    return [json.loads(x) for x in lines[1:]]


@pytest.fixture
def t1(tmp_path):
    write_frames(tmp_path / "cam01", 2500, 1000)
    return tmp_path


def test_t1_files_and_index(t1):
    assert sorted(os.listdir(t1)) == ["cam01.idx.jsonl", "cam01.jsonl.gz"]
    blocks = read_index(t1)
    assert len(blocks) == 3
    assert [b["count"] for b in blocks] == [1000, 1000, 500]
    assert [(b["first_frame"], b["last_frame"]) for b in blocks] == [
        (0, 999), (1000, 1999), (2000, 2499)]


def test_t2_default_block_lines(tmp_path):
    write_frames(tmp_path / "cam01", 1500)
    with PoseStoreReader(str(tmp_path / "cam01")) as r:
        assert r.header["block_lines"] == pose_store.DEFAULT_BLOCK_LINES
    assert len(read_index(tmp_path)) == math.ceil(1500 / pose_store.DEFAULT_BLOCK_LINES)


def test_t3_iter_frames(t1):
    with PoseStoreReader(str(t1 / "cam01")) as r:
        frames = list(r.iter_frames())
    assert len(frames) == 2500
    assert frames == [expected(i) for i in range(2500)]


def test_t4_iter_frames_range(t1):
    with PoseStoreReader(str(t1 / "cam01")) as r:
        a = [f["frame_idx"] for f in r.iter_frames(998, 1001)]
        b = [f["frame_idx"] for f in r.iter_frames(2400, None)]
    assert a == [998, 999, 1000, 1001]
    assert b == list(range(2400, 2500))


def test_t5_iter_frames_reverse(t1):
    with PoseStoreReader(str(t1 / "cam01")) as r:
        frames = list(r.iter_frames_reverse())
    assert frames == [expected(i) for i in reversed(range(2500))]


def test_t6_iter_frames_reverse_range(t1):
    with PoseStoreReader(str(t1 / "cam01")) as r:
        a = [f["frame_idx"] for f in r.iter_frames_reverse(998, 1001)]
    assert a == [1001, 1000, 999, 998]


def test_t7_get(t1):
    with PoseStoreReader(str(t1 / "cam01")) as r:
        for i in (0, 999, 1000, 1234, 2499):
            assert r.get(i) == expected(i)


def test_t8_get_missing(tmp_path):
    base = tmp_path / "cam01"
    with PoseStoreWriter(str(base), "cam01", FPS, block_lines=2) as w:
        for i in (0, 1, 5, 6):
            w.write(i, i / FPS, make_frame(i))
    with PoseStoreReader(str(base)) as r:
        for i in (2, 4, 7, 100):
            assert r.get(i) is None
        assert r.get(5) == expected(5)


def test_t9_header(t1, tmp_path):
    with PoseStoreReader(str(t1 / "cam01")) as r:
        assert r.header == HEADER
    base = tmp_path / "empty"
    with PoseStoreWriter(str(base), "cam01", FPS, block_lines=7):
        pass
    with PoseStoreReader(str(base)) as r:
        assert r.header == {**HEADER, "block_lines": 7}
        assert len(r) == 0
        assert list(r.iter_frames()) == []


def test_t10_copy_before_close(tmp_path):
    base = tmp_path / "cam01"
    cp = tmp_path / "copy"
    w = PoseStoreWriter(str(base), "cam01", FPS, block_lines=1000)
    for i in range(1500):
        w.write(i, i / FPS, make_frame(i))
    shutil.copyfile(f"{base}.jsonl.gz", f"{cp}.jsonl.gz")
    shutil.copyfile(f"{base}.idx.jsonl", f"{cp}.idx.jsonl")
    w.close()
    with PoseStoreReader(str(cp)) as r:
        assert len(r) == 1000
        assert list(r.iter_frames()) == [expected(i) for i in range(1000)]


def test_t11_truncated(t1, caplog):
    body = t1 / "cam01.jsonl.gz"
    idx = t1 / "cam01.idx.jsonl"
    body.write_bytes(body.read_bytes()[:-100])
    idx.write_bytes(idx.read_bytes()[:-10])
    with caplog.at_level(logging.WARNING, logger="pose_store"):
        with PoseStoreReader(str(t1 / "cam01")) as r:
            assert len(r) == 2000
            assert list(r.iter_frames()) == [expected(i) for i in range(2000)]
    msgs = [x for x in caplog.records
            if x.name == "pose_store" and x.levelno == logging.WARNING
            and "truncated or corrupt block" in x.getMessage()]
    assert len(msgs) == 1


def test_t12_gzip_compat(t1):
    with gzip.open(t1 / "cam01.jsonl.gz", "rt") as f:
        lines = f.read().splitlines()
    assert len(lines) == 2501
    assert json.loads(lines[0]) == HEADER
    assert [json.loads(x) for x in lines[1:]] == [expected(i) for i in range(2500)]


def test_t13_no_index(t1, caplog):
    (t1 / "cam01.idx.jsonl").unlink()
    with caplog.at_level(logging.WARNING, logger="pose_store"):
        with PoseStoreReader(str(t1 / "cam01")) as r:
            assert r.header == HEADER
            assert list(r.iter_frames()) == [expected(i) for i in range(2500)]
            assert list(r.iter_frames_reverse()) == [expected(i) for i in reversed(range(2500))]
            assert r.get(1234) == expected(1234)
            assert len(r) == 2500
    msgs = [x for x in caplog.records if "index not found" in x.getMessage()]
    assert len(msgs) == 1


def test_t14_order(tmp_path):
    w = PoseStoreWriter(str(tmp_path / "a"), "cam01", FPS)
    w.write(5, 0.0, make_frame(5))
    with pytest.raises(ValueError):
        w.write(5, 0.0, make_frame(5))
    w.close()
    w = PoseStoreWriter(str(tmp_path / "b"), "cam01", FPS)
    w.write(5, 0.0, make_frame(5))
    with pytest.raises(ValueError):
        w.write(3, 0.0, make_frame(3))
    w.close()


def test_t15_exists(tmp_path):
    base = str(tmp_path / "cam01")
    PoseStoreWriter(base, "cam01", FPS).close()
    with pytest.raises(FileExistsError):
        PoseStoreWriter(base, "cam01", FPS)
    PoseStoreWriter(base, "cam01", FPS, overwrite=True).close()


def test_t16_block_lines(tmp_path):
    with pytest.raises(ValueError):
        PoseStoreWriter(str(tmp_path / "cam01"), "cam01", FPS, block_lines=0)


def test_t17_conflicting_keys(tmp_path):
    w = PoseStoreWriter(str(tmp_path / "cam01"), "cam01", FPS)
    with pytest.raises(ValueError):
        w.write(5, 1.0, {"version": 1.3, "people": [], "frame_idx": 4})
    with pytest.raises(ValueError):
        w.write(5, 1.0, {"version": 1.3, "people": [], "elapsed_sec": 2.0})
    w.close()


def test_t18_elapsed_none(tmp_path):
    base = str(tmp_path / "cam01")
    with PoseStoreWriter(base, "cam01", FPS) as w:
        w.write(0, None, make_frame(0))
    with PoseStoreReader(base) as r:
        assert r.get(0)["elapsed_sec"] is None


def test_t19_roundtrip_rewrite(t1, tmp_path):
    with PoseStoreReader(str(t1 / "cam01")) as r:
        recs = list(r.iter_frames())
    base2 = str(tmp_path / "again")
    with PoseStoreWriter(base2, "cam01", FPS, block_lines=1000) as w:
        for rec in recs:
            w.write(rec["frame_idx"], rec["elapsed_sec"], rec)
    with PoseStoreReader(base2) as r:
        assert list(r.iter_frames()) == [expected(i) for i in range(2500)]


def test_t20_io_error(tmp_path, monkeypatch, caplog):
    base = str(tmp_path / "cam01")
    w = PoseStoreWriter(base, "cam01", FPS, block_lines=1000)

    def fail(record):
        raise OSError("simulated")

    monkeypatch.setattr(w, "_append_index_record", fail)
    for i in range(999):
        w.write(i, i / FPS, make_frame(i))
    with pytest.raises(OSError):
        w.write(999, 999 / FPS, make_frame(999))
    w.close()
    with pytest.raises(ValueError):
        w.write(1000, 1000 / FPS, make_frame(1000))
    with caplog.at_level(logging.WARNING, logger="pose_store"):
        with PoseStoreReader(base) as r:
            assert len(r) == 1000
            assert list(r.iter_frames()) == [expected(i) for i in range(1000)]
    msgs = [x for x in caplog.records if "index is incomplete" in x.getMessage()]
    assert len(msgs) == 1


def _patch_memory(monkeypatch, check) -> list:
    refs: list = []
    orig_decompress = pose_store._decompress_member
    orig_load = PoseStoreReader._load_block

    def decompress(f, pos, length):
        gc.collect()
        check(refs)
        return orig_decompress(f, pos, length)

    def load(self, block_no):
        result = orig_load(self, block_no)
        refs.append(weakref.ref(result))
        return result

    monkeypatch.setattr(pose_store, "_decompress_member", decompress)
    monkeypatch.setattr(PoseStoreReader, "_load_block", load)
    return refs


def test_t21_memory(t1, monkeypatch):
    def check(refs):
        assert all(ref() is None for ref in refs)

    _patch_memory(monkeypatch, check)
    with PoseStoreReader(str(t1 / "cam01")) as r:
        fwd = [rec["frame_idx"] for rec in r.iter_frames()]
        rev = [rec["frame_idx"] for rec in r.iter_frames_reverse()]
    assert fwd == list(range(2500))
    assert rev == list(reversed(range(2500)))


def test_t22_memory_mixed(t1, monkeypatch):
    def check(refs):
        assert sum(1 for ref in refs if ref() is not None) <= 1

    _patch_memory(monkeypatch, check)
    with PoseStoreReader(str(t1 / "cam01")) as r:
        it = r.iter_frames()
        seen = [next(it)["frame_idx"]]
        assert r.get(1000) == expected(1000)
        assert r.get(2000) == expected(2000)
        seen.extend(rec["frame_idx"] for rec in it)
    assert seen == list(range(2500))


def test_t23_invalid_index_header(t1, caplog):
    idx = t1 / "cam01.idx.jsonl"
    lines = idx.read_bytes().split(b"\n")
    lines[0] = b"not json"
    idx.write_bytes(b"\n".join(lines))
    with caplog.at_level(logging.WARNING, logger="pose_store"):
        with PoseStoreReader(str(t1 / "cam01")) as r:
            assert len(r) == 2500
            assert list(r.iter_frames()) == [expected(i) for i in range(2500)]
    warns = [x for x in caplog.records
             if x.name == "pose_store" and x.levelno == logging.WARNING]
    assert len(warns) == 1
    assert "index header is invalid" in warns[0].getMessage()


def test_t24_block_lines_bool(tmp_path):
    for i, value in enumerate((True, False)):
        with pytest.raises(ValueError):
            PoseStoreWriter(str(tmp_path / f"cam{i}"), "cam01", FPS, block_lines=value)


@pytest.mark.parametrize("first_line", [
    b'{"format":"pose-store-index","format_version":1}',
    b'{"format":"pose-store-index","format_version":1,"header_length":-1}',
])
def test_t25_index_header_length_invalid(t1, caplog, first_line):
    idx = t1 / "cam01.idx.jsonl"
    lines = idx.read_bytes().split(b"\n")
    lines[0] = first_line
    idx.write_bytes(b"\n".join(lines))
    with caplog.at_level(logging.WARNING, logger="pose_store"):
        with PoseStoreReader(str(t1 / "cam01")) as r:
            assert len(r) == 2500
            assert list(r.iter_frames()) == [expected(i) for i in range(2500)]
    warns = [x for x in caplog.records
             if x.name == "pose_store" and x.levelno == logging.WARNING]
    assert len(warns) == 1
    assert "index header is invalid" in warns[0].getMessage()


def _record_open(monkeypatch) -> list:
    opened: list = []
    real_open = open

    def recording_open(*args, **kwargs):
        f = real_open(*args, **kwargs)
        opened.append(f)
        return f

    monkeypatch.setattr(pose_store, "open", recording_open, raising=False)
    return opened


def test_t26_writer_init_closes_files(tmp_path, monkeypatch):
    (tmp_path / "cam01.idx.jsonl").mkdir()
    opened = _record_open(monkeypatch)
    with pytest.raises(IsADirectoryError):
        PoseStoreWriter(str(tmp_path / "cam01"), "cam01", FPS, overwrite=True)
    assert len(opened) >= 1
    assert all(f.closed for f in opened)


def test_t27_reader_init_closes_files(t1, monkeypatch):
    opened = _record_open(monkeypatch)

    def fail(self):
        raise RuntimeError("simulated")

    monkeypatch.setattr(PoseStoreReader, "_build_blocks", fail)
    with pytest.raises(RuntimeError):
        PoseStoreReader(str(t1 / "cam01"))
    assert len(opened) >= 1
    assert all(f.closed for f in opened)
