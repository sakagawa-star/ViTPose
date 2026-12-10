"""feat-063 M3: convert_json_to_pose_store の自動テスト"""
import json
import os
import zipfile
from fractions import Fraction

import cv2
import numpy as np
import pytest

import convert_json_to_pose_store as conv
import pose_store
from pose_store import PoseStoreReader

N_FRAMES = 12


def make_video(path) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (32, 32))
    for i in range(N_FRAMES):
        w.write(np.full((32, 32, 3), i * 10, dtype=np.uint8))
    w.release()


def expected_elapsed(path) -> list[float]:
    cap = cv2.VideoCapture(str(path))
    out = []
    while True:
        ret, _ = cap.read()
        if not ret:
            break
        out.append(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
    cap.release()
    return out


def make_frame(i: int) -> dict:
    return {"version": 1.3, "people": [{"person_id": [-1],
            "pose_keypoints_2d": [float(i), float(i) + 0.5, 0.9], "pink_id": i % 2}]}


def write_json(json_dir, i: int, prefix: str = "cam01") -> None:
    os.makedirs(json_dir, exist_ok=True)
    with open(os.path.join(json_dir, f"{prefix}_{i:06d}.json"), "w") as f:
        json.dump(make_frame(i), f)


@pytest.fixture
def env(tmp_path):
    video = tmp_path / "video" / "cam01.mp4"
    make_video(video)
    return tmp_path, str(video), str(tmp_path / "json"), str(tmp_path / "out" / "cam01")


def run(json_dir, video, out, *extra) -> int:
    return conv.main(["--json-dir", json_dir, "--video", video, "--out", out, *extra])


def assert_failed_clean(rc, capsys, out) -> None:
    assert rc == 1
    assert capsys.readouterr().err.startswith("ERROR: ")
    assert not os.path.exists(out + ".jsonl.gz")
    assert not os.path.exists(out + ".idx.jsonl")


def fill(json_dir, frames, prefix="cam01") -> None:
    for i in frames:
        write_json(json_dir, i, prefix)


def test_c1_convert(env, capsys):
    tmp, video, jdir, out = env
    frames = [i for i in range(12) if i != 5]
    fill(jdir, frames)
    with open(os.path.join(jdir, "notes.txt"), "w") as f:
        f.write("x")
    with open(os.path.join(jdir, "cam01_00012.json"), "w") as f:
        f.write("{}")
    assert run(jdir, video, out) == 0
    assert sorted(os.listdir(tmp / "out")) == ["cam01.idx.jsonl", "cam01.jsonl.gz"]
    el = expected_elapsed(video)
    with PoseStoreReader(out) as r:
        assert len(r) == 11
        recs = list(r.iter_frames())
        assert [x["frame_idx"] for x in recs] == frames
        for rec in recs:
            i = rec["frame_idx"]
            body = {k: v for k, v in rec.items() if k not in ("frame_idx", "elapsed_sec")}
            assert body == make_frame(i)
            assert rec["elapsed_sec"] == el[i]
        assert r.header == {"format": "pose-store-jsonl", "format_version": 1,
                            "video": "cam01", "fps": 30.0,
                            "block_lines": pose_store.DEFAULT_BLOCK_LINES}


def test_c2_block_lines(env):
    tmp, video, jdir, out = env
    fill(jdir, [i for i in range(12) if i != 5])
    assert run(jdir, video, out, "--block-lines", "4") == 0
    with PoseStoreReader(out) as r:
        assert r.header["block_lines"] == 4
    lines = (tmp / "out" / "cam01.idx.jsonl").read_text().splitlines()
    assert [json.loads(x)["count"] for x in lines[1:]] == [4, 4, 3]


def test_c3_empty(env, capsys):
    tmp, video, jdir, out = env
    os.makedirs(jdir)
    assert_failed_clean(run(jdir, video, out), capsys, out)


def test_c4_duplicate(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    write_json(jdir, 1, "cam02")
    assert_failed_clean(run(jdir, video, out), capsys, out)


def test_c5_too_many_frames(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, range(13))
    assert_failed_clean(run(jdir, video, out), capsys, out)


def test_c6_video_missing(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    assert_failed_clean(run(jdir, str(tmp / "video" / "none.mp4"), out), capsys, out)


@pytest.mark.parametrize("content", ["{", "[]"])
def test_c7_bad_json(env, capsys, content):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    with open(os.path.join(jdir, "cam01_000007.json"), "w") as f:
        f.write(content)
    assert_failed_clean(run(jdir, video, out), capsys, out)


def prepare_old(tmp, jdir):
    fill(jdir, [i for i in range(12) if i != 5])
    os.makedirs(tmp / "out")
    (tmp / "out" / "cam01.jsonl.gz").write_bytes(b"old")


def test_c8_exists_no_overwrite(env, capsys):
    tmp, video, jdir, out = env
    prepare_old(tmp, jdir)
    assert run(jdir, video, out) == 1
    assert capsys.readouterr().err.startswith("ERROR: ")
    assert (tmp / "out" / "cam01.jsonl.gz").read_bytes() == b"old"
    assert not (tmp / "out" / "cam01.idx.jsonl").exists()


def test_c9_overwrite(env):
    tmp, video, jdir, out = env
    prepare_old(tmp, jdir)
    assert run(jdir, video, out, "--overwrite") == 0
    with PoseStoreReader(out) as r:
        assert len(r) == 11


def test_c10_list_json_frames(tmp_path):
    d = str(tmp_path)
    for name in ["cam01_000003.json", "cam01_1000000.json", "cam01_000001.json",
                 "x_y_000005.json", "cam01_00002.json", "cam01_000004.txt"]:
        with open(os.path.join(d, name), "w") as f:
            f.write("{}")
    assert conv.list_json_frames(d) == (
        [(1, "cam01_000001.json"), (3, "cam01_000003.json"), (5, "x_y_000005.json"),
         (1000000, "cam01_1000000.json")], 2)


def test_c11_writer_io_error(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, [i for i in range(12) if i != 5])
    os.makedirs(tmp / "out" / "cam01.idx.jsonl")
    assert run(jdir, video, out, "--overwrite") == 1
    assert capsys.readouterr().err.startswith("ERROR: ")
    assert not os.path.exists(out + ".jsonl.gz")
    assert os.path.isdir(out + ".idx.jsonl")


def test_c12_other_prefix(env):
    tmp, video, jdir, out = env
    fill(jdir, range(12), prefix="other")
    assert run(jdir, video, out) == 0
    with PoseStoreReader(out) as r:
        assert len(r) == 12
        assert r.header["video"] == "cam01"


def make_zip(json_dir, zip_path, arcdir="cam01_json", compression=zipfile.ZIP_DEFLATED) -> None:
    with zipfile.ZipFile(zip_path, "w", compression) as zf:
        zf.writestr(f"{arcdir}/", b"")
        for name in sorted(os.listdir(json_dir)):
            zf.write(os.path.join(json_dir, name), f"{arcdir}/{name}")


def run_zip(zip_path, out, *extra) -> int:
    return conv.main(["--json-zip", str(zip_path), "--out", out, *extra])


def make_c1_json(jdir) -> None:
    fill(jdir, [i for i in range(12) if i != 5])
    with open(os.path.join(jdir, "notes.txt"), "w") as f:
        f.write("x")
    with open(os.path.join(jdir, "cam01_00012.json"), "w") as f:
        f.write("{}")


def test_c13_zip_equals_dir(env, capsys):
    tmp, video, jdir, out = env
    make_c1_json(jdir)
    zpath = str(tmp / "in.zip")
    make_zip(jdir, zpath)
    zout = str(tmp / "zout" / "cam01")
    dout = str(tmp / "dout" / "cam01")
    assert run_zip(zpath, zout, "--video", video) == 0
    zstdout = capsys.readouterr().out
    assert run(jdir, video, dout) == 0
    dstdout = capsys.readouterr().out
    assert sorted(os.listdir(tmp / "zout")) == ["cam01.idx.jsonl", "cam01.jsonl.gz"]
    for ext in (".jsonl.gz", ".idx.jsonl"):
        assert open(zout + ext, "rb").read() == open(dout + ext, "rb").read()
    assert "ignored entries: 2" in zstdout.splitlines()
    assert "ignored entries: 2" in dstdout.splitlines()


def test_c14_fps_dir(env, capsys):
    tmp, video, jdir, out = env
    make_c1_json(jdir)
    assert conv.main(["--json-dir", jdir, "--fps", "30", "--out", out]) == 0
    stdout = capsys.readouterr().out.splitlines()
    with PoseStoreReader(out) as r:
        assert len(r) == 11
        assert r.header == {"format": "pose-store-jsonl", "format_version": 1,
                            "video": "cam01", "fps": 30.0,
                            "block_lines": pose_store.DEFAULT_BLOCK_LINES}
        for rec in r.iter_frames():
            i = rec["frame_idx"]
            assert rec["elapsed_sec"] == float(Fraction(i) / Fraction(30))
            body = {k: v for k, v in rec.items() if k not in ("frame_idx", "elapsed_sec")}
            assert body == make_frame(i)
    assert "video: cam01" in stdout
    assert "fps source: --fps 30 (= 30/1)" in stdout


def test_c15_fps_fraction(env):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    zpath = str(tmp / "in.zip")
    make_zip(jdir, zpath)
    dout = str(tmp / "dout" / "cam01")
    zout = str(tmp / "zout" / "cam01")
    assert conv.main(["--json-dir", jdir, "--fps", "60000/1001", "--out", dout]) == 0
    assert run_zip(zpath, zout, "--fps", "60000/1001") == 0
    for ext in (".jsonl.gz", ".idx.jsonl"):
        assert open(zout + ext, "rb").read() == open(dout + ext, "rb").read()
    with PoseStoreReader(zout) as r:
        assert r.header["fps"] == 60000 / 1001
        for rec in r.iter_frames():
            assert rec["elapsed_sec"] == float(Fraction(rec["frame_idx"]) * 1001 / 60000)


@pytest.mark.parametrize("fps", ["0", "-30", "abc", "1/0", "nan"])
def test_c16_bad_fps(env, capsys, fps):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    assert_failed_clean(conv.main(["--json-dir", jdir, "--fps", fps, "--out", out]), capsys, out)


@pytest.mark.parametrize("case", ["a", "b", "d"])
def test_c17_arg_exclusion(env, case):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    zpath = str(tmp / "in.zip")
    make_zip(jdir, zpath)
    argv = {
        "a": ["--fps", "30"],
        "b": ["--json-dir", jdir, "--json-zip", zpath, "--fps", "30"],
        "d": ["--json-dir", jdir, "--video", video, "--fps", "30"],
    }[case]
    with pytest.raises(SystemExit) as ei:
        conv.main([*argv, "--out", out])
    assert ei.value.code == 2
    assert not os.path.exists(out + ".jsonl.gz")
    assert not os.path.exists(out + ".idx.jsonl")


def test_c18_multiple_prefixes(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, range(6), prefix="cam01")
    fill(jdir, range(6, 12), prefix="other")
    assert_failed_clean(conv.main(["--json-dir", jdir, "--fps", "30", "--out", out]), capsys, out)


def test_c19_multiple_dirs_in_zip(env, capsys):
    tmp, video, jdir, out = env
    zpath = str(tmp / "in.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for i in range(12):
            d = "a" if i < 6 else "b"
            zf.writestr(f"{d}/cam01_{i:06d}.json", json.dumps(make_frame(i)))
    assert_failed_clean(run_zip(zpath, out, "--fps", "30"), capsys, out)


@pytest.mark.parametrize("kind", ["missing", "notzip"])
def test_c20_bad_zip(env, capsys, kind):
    tmp, video, jdir, out = env
    if kind == "missing":
        zpath = str(tmp / "none.zip")
    else:
        zpath = str(tmp / "bad.zip")
        with open(zpath, "wb") as f:
            f.write(b"not a zip")
    assert_failed_clean(run_zip(zpath, out, "--fps", "30"), capsys, out)


def test_c21_crc_error(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    zpath = str(tmp / "in.zip")
    make_zip(jdir, zpath, compression=zipfile.ZIP_STORED)
    with open(zpath, "rb") as f:
        raw = f.read()
    old = b"[7.0, 7.5, 0.9]"
    assert raw.count(old) == 1
    with open(zpath, "wb") as f:
        f.write(raw.replace(old, b"[7.0, 7.6, 0.9]"))
    assert_failed_clean(run_zip(zpath, out, "--fps", "30"), capsys, out)


def test_c22_list_zip_frames(tmp_path):
    zpath = str(tmp_path / "z.zip")
    with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("d/", b"")
        for name in ["cam01_000003.json", "cam01_1000000.json", "cam01_000001.json",
                     "x_y_000005.json", "cam01_00002.json", "cam01_000004.txt"]:
            zf.writestr(f"d/{name}", "{}")
    with zipfile.ZipFile(zpath) as zf:
        assert conv.list_zip_frames(zf) == (
            [(1, "d/cam01_000001.json"), (3, "d/cam01_000003.json"),
             (5, "d/x_y_000005.json"), (1000000, "d/cam01_1000000.json")], 2)


def test_c23_help(capsys):
    with pytest.raises(SystemExit) as ei:
        conv.main(["--help"])
    assert ei.value.code == 0
    out = capsys.readouterr().out
    for s in ("--json-zip", "--fps 60000/1001", "--video",
              "--json-zip IN/NAME_json.zip --out OUT/NAME"):
        assert s in out


def test_c24_no_fps(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, range(12))
    zpath = str(tmp / "in.zip")
    make_zip(jdir, zpath)
    dout = str(tmp / "dout" / "cam01")
    zout = str(tmp / "zout" / "cam01")
    assert conv.main(["--json-dir", jdir, "--out", dout]) == 0
    dstdout = capsys.readouterr().out.splitlines()
    assert run_zip(zpath, zout) == 0
    zstdout = capsys.readouterr().out.splitlines()
    for ext in (".jsonl.gz", ".idx.jsonl"):
        assert open(zout + ext, "rb").read() == open(dout + ext, "rb").read()
    with PoseStoreReader(zout) as r:
        assert len(r) == 12
        assert r.header == {"format": "pose-store-jsonl", "format_version": 1,
                            "video": "cam01", "fps": None,
                            "block_lines": pose_store.DEFAULT_BLOCK_LINES}
        for rec in r.iter_frames():
            assert rec["elapsed_sec"] is None
            body = {k: v for k, v in rec.items() if k not in ("frame_idx", "elapsed_sec")}
            assert body == make_frame(rec["frame_idx"])
    for lines in (dstdout, zstdout):
        assert "fps: None" in lines
        assert "fps source: none" in lines


def test_c25_no_fps_multiple_prefixes(env, capsys):
    tmp, video, jdir, out = env
    fill(jdir, range(6), prefix="cam01")
    fill(jdir, range(6, 12), prefix="other")
    assert_failed_clean(conv.main(["--json-dir", jdir, "--out", out]), capsys, out)
