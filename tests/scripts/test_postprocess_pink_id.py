import functools
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pytest

import pose_zip
import postprocess_pink_id
from pose_zip import PoseZipReader, PoseZipWriter

ADDED = ("pink_id", "pink_ratio", "bb_index", "iou_with_prev", "selection_score",
         "roi_mode", "roi_bbox")
DEFAULT_FRAMES = [i for i in range(12) if i != 4]


def make_video(path: Path) -> None:
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (64, 64))
    for _ in range(10):
        img = np.zeros((64, 64, 3), dtype=np.uint8)
        img[8:24, 8:24] = (180, 105, 255)
        w.write(img)
    w.release()


def video_values(path: Path):
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    vfps = float(fps) if fps > 0 else None
    vel = []
    while True:
        ret, _ = cap.read()
        if not ret:
            break
        vel.append(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
    cap.release()
    return vfps, vel


def frame_dict() -> dict:
    ka = [0.0] * 78
    for idx, (x, y) in zip((5, 6, 11, 12), ((8, 8), (24, 8), (8, 24), (24, 24))):
        ka[idx * 3] = float(x)
        ka[idx * 3 + 1] = float(y)
        ka[idx * 3 + 2] = 0.9
    a = {"person_id": [-1], "pose_keypoints_2d": ka,
         "bbox": [8.0, 8.0, 24.0, 24.0], "bbox_score": 0.9}
    b = {"person_id": [-1], "pose_keypoints_2d": [0.0] * 78,
         "bbox": [40.0, 40.0, 56.0, 56.0], "bbox_score": 0.8}
    return {"version": 1.3, "people": [a, b]}


@pytest.fixture
def env(tmp_path):
    video = tmp_path / "cam01.mp4"
    make_video(video)
    vfps, vel = video_values(video)
    return tmp_path, vfps, vel


def break_new_entry(zip_path, entry_name):
    with zipfile.ZipFile(zip_path) as zf:
        items = [(n, zf.read(n)) for n in zf.namelist()]
    with zipfile.ZipFile(zip_path + ".new", "w", zipfile.ZIP_DEFLATED) as zf:
        for n, data in items:
            zf.writestr(n, "{broken" if n == entry_name else data,
                        compress_type=zipfile.ZIP_DEFLATED)
    os.replace(zip_path + ".new", zip_path)


def make_new_input(tmp_path, vfps, vel, frames=None, fps=None, elapsed=None, broken=()):
    frames = DEFAULT_FRAMES if frames is None else frames
    fps = vfps if fps is None else fps
    elapsed = elapsed or {}
    with PoseZipWriter(str(tmp_path / "in" / "cam01_zip"), "cam01", fps) as w:
        for i in frames:
            if i in elapsed:
                e = elapsed[i]
            elif i < 10:
                e = vel[i]
            else:
                e = i / 30.0
            w.write(i, e, frame_dict())
    for i in broken:
        break_new_entry(str(tmp_path / "in" / "cam01_zip" / "cam01_00000000-00000011.zip"),
                        f"cam01_00000000/cam01_{i:08d}.json")


def make_old_input(tmp_path, frames=None, broken=()):
    frames = DEFAULT_FRAMES if frames is None else frames
    with zipfile.ZipFile(tmp_path / "cam01_json.zip", "w") as zf:
        for i in frames:
            zf.writestr(f"cam01_json/cam01_{i:06d}.json",
                        "{broken" if i in broken else json.dumps(frame_dict()))


def make_old_dir_input(tmp_path, frames=None, broken=()):
    frames = DEFAULT_FRAMES if frames is None else frames
    d = tmp_path / "cam01_json"
    d.mkdir()
    for i in frames:
        (d / f"cam01_{i:06d}.json").write_text(
            "{broken" if i in broken else json.dumps(frame_dict()))


def read_dir(d: Path):
    result = {}
    for p in d.iterdir():
        text = p.read_text()
        result[p.name] = (text, json.loads(text))
    return result


def check_dir_output(d: Path):
    out = read_dir(d)
    assert set(out) == {f"cam01_{i:06d}.json" for i in (0, 1, 2, 3, 5, 6, 7, 8, 9)}
    ref = frame_dict()
    for text, obj in out.values():
        assert list(obj.keys()) == ["version", "people"]
        a, b = obj["people"]
        assert a["pink_id"] == 1
        assert b["pink_id"] == -1
        assert strip_added(a) == ref["people"][0]
        assert strip_added(b) == ref["people"][1]
        assert text == json.dumps(obj)


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["postprocess_pink_id.py", *args])
    postprocess_pink_id.main()


def zip_names(d: Path) -> set:
    if not d.is_dir():
        return set()
    return {p.name for p in d.iterdir()
            if p.name.endswith(".zip") or p.name.endswith(".zip.tmp")}


def strip_added(person: dict) -> dict:
    return {k: v for k, v in person.items() if k not in ADDED}


def read_out(d: Path):
    with PoseZipReader(str(d)) as r:
        return r.video_name, r.fps, list(r.iter_frames())


def base_args(tmp_path):
    return ["--video", str(tmp_path / "cam01.mp4"),
            "--json-dir", str(tmp_path / "in" / "cam01_zip"),
            "--out-dir", str(tmp_path / "out" / "pink"), "--no-visualize"]


def small_zips(monkeypatch):
    monkeypatch.setattr(postprocess_pink_id, "PoseZipWriter",
                        functools.partial(pose_zip.PoseZipWriter, frames_per_zip=3))


def test_p1_new_input(env, monkeypatch, capsys):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    run(monkeypatch, *base_args(tmp_path))
    out = tmp_path / "out" / "pink"
    assert zip_names(out) == {"cam01_00000000-00000009.zip"}
    name, fps, recs = read_out(out)
    assert name == "cam01"
    assert fps == vfps
    assert [r["frame_idx"] for r in recs] == [0, 1, 2, 3, 5, 6, 7, 8, 9]
    ref = frame_dict()
    for r in recs:
        assert r["elapsed_sec"] == vel[r["frame_idx"]]
        assert set(r.keys()) == {"version", "people", "frame_idx", "elapsed_sec"}
        a, b = r["people"]
        assert a["pink_id"] == 1
        assert b["pink_id"] == -1
        assert a["bb_index"] == 0
        assert b["bb_index"] == 1
        assert strip_added(a) == ref["people"][0]
        assert strip_added(b) == ref["people"][1]
        assert r["version"] == ref["version"]
    assert "Frames without json: 1" in capsys.readouterr().out.splitlines()


def test_p2_default_outputs(env, monkeypatch):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    run(monkeypatch, "--video", str(tmp_path / "cam01.mp4"),
        "--json-dir", str(tmp_path / "in" / "cam01_zip"))
    assert (tmp_path / "in" / "cam01_zip_pink_id"
            / "cam01_00000000-00000009.zip").is_file()
    vis = tmp_path / "in" / "vis_pink_id_filter_cam01.mp4"
    assert vis.is_file()
    cap = cv2.VideoCapture(str(vis))
    assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == 9
    cap.release()


def test_p3_keypoint_rect(env, monkeypatch):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    run(monkeypatch, *base_args(tmp_path), "--roi-mode", "keypoint-rect")
    _, _, recs = read_out(tmp_path / "out" / "pink")
    assert len(recs) == 9
    for r in recs:
        a, b = r["people"]
        assert a["roi_mode"] == "keypoint-rect"
        assert a["roi_bbox"] == [8, 8, 24, 24]
        assert a["pink_id"] == 1
        assert b["roi_bbox"] is None


def test_p4_old_input(env, monkeypatch):
    tmp_path, vfps, vel = env
    make_old_input(tmp_path)
    run(monkeypatch, "--video", str(tmp_path / "cam01.mp4"),
        "--json-dir", str(tmp_path / "cam01_json.zip"), "--no-visualize")
    out = tmp_path / "cam01_json_pink_id"
    assert (out / "cam01_00000000-00000009.zip").is_file()
    name, fps, recs = read_out(out)
    assert name == "cam01"
    assert fps == vfps
    assert [r["frame_idx"] for r in recs] == [0, 1, 2, 3, 5, 6, 7, 8, 9]
    for r in recs:
        assert r["elapsed_sec"] == vel[r["frame_idx"]]
        assert r["people"][0]["pink_id"] == 1


def test_p5_input_missing(env, monkeypatch, capsys):
    tmp_path, _, _ = env
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, "--video", str(tmp_path / "cam01.mp4"),
            "--json-dir", str(tmp_path / "none"),
            "--out-dir", str(tmp_path / "out" / "pink"), "--no-visualize")
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: ") for l in capsys.readouterr().out.splitlines())
    assert not (tmp_path / "out" / "pink").exists()


def test_p6_same_dir(env, monkeypatch):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    d = tmp_path / "in" / "cam01_zip"
    before = {p.name: p.read_bytes() for p in d.iterdir()}
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, "--video", str(tmp_path / "cam01.mp4"),
            "--json-dir", str(d), "--out-dir", str(d), "--no-visualize")
    assert ei.value.code == 1
    after = {p.name: p.read_bytes() for p in d.iterdir()}
    assert before == after


def test_p7_old_json_dir(env, monkeypatch, capsys):
    tmp_path, vfps, vel = env
    d = tmp_path / "oldjson"
    d.mkdir()
    for i in range(10):
        (d / f"cam01_{i:06d}.json").write_text(json.dumps(frame_dict()))
    run(monkeypatch, "--video", str(tmp_path / "cam01.mp4"),
        "--json-dir", str(d),
        "--out-dir", str(tmp_path / "out" / "pink"), "--no-visualize")
    out = tmp_path / "out" / "pink"
    assert zip_names(out) == {"cam01_00000000-00000009.zip"}
    name, fps, recs = read_out(out)
    assert name == "cam01"
    assert fps == vfps
    assert [r["frame_idx"] for r in recs] == list(range(10))
    for r in recs:
        assert r["elapsed_sec"] == vel[r["frame_idx"]]
        assert r["people"][0]["pink_id"] == 1
    assert any(l.startswith("Input: ") and "old-format directory" in l
               for l in capsys.readouterr().out.splitlines())


def test_p8_replace_existing(env, monkeypatch):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    out = tmp_path / "out" / "pink"
    out.mkdir(parents=True)
    (out / "cam01_00000000-00000099.zip").write_bytes(b"old")
    (out / "cam01_00000050.zip.tmp").write_bytes(b"old")
    (out / "note.txt").write_text("note")
    run(monkeypatch, *base_args(tmp_path))
    assert zip_names(out) == {"cam01_00000000-00000009.zip"}
    assert (out / "note.txt").exists()


def test_p9_fps_mismatch(env, monkeypatch, capsys):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel, fps=25.0)
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *base_args(tmp_path))
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: fps mismatch")
               for l in capsys.readouterr().out.splitlines())
    assert not (tmp_path / "out" / "pink").exists()


def test_p10_elapsed_mismatch(env, monkeypatch, capsys):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel, elapsed={7: vel[7] + 0.001})
    small_zips(monkeypatch)
    out = tmp_path / "out" / "pink"
    out.mkdir(parents=True)
    (out / "note.txt").write_text("note")
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *base_args(tmp_path))
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: elapsed_sec mismatch at frame 7")
               for l in capsys.readouterr().out.splitlines())
    assert zip_names(out) == set()
    assert (out / "note.txt").exists()


def test_p11_exception_cleanup(env, monkeypatch):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    small_zips(monkeypatch)
    orig = postprocess_pink_id.select_pink_bbox
    calls = {"n": 0}

    def boom(*a, **k):
        calls["n"] += 1
        if calls["n"] == 5:
            raise RuntimeError("boom")
        return orig(*a, **k)

    monkeypatch.setattr(postprocess_pink_id, "select_pink_bbox", boom)
    with pytest.raises(RuntimeError):
        run(monkeypatch, *base_args(tmp_path))
    assert zip_names(tmp_path / "out" / "pink") == set()


def dir_args(tmp_path, *extra):
    return ["--video", str(tmp_path / "cam01.mp4"),
            "--json-dir", str(tmp_path / "cam01_json"),
            "--out-dir", str(tmp_path / "out" / "pink"), *extra]


def test_p12_old_dir_to_dir(env, monkeypatch):
    tmp_path, _, _ = env
    make_old_dir_input(tmp_path)
    run(monkeypatch, *dir_args(tmp_path, "--json-format", "dir", "--no-visualize"))
    check_dir_output(tmp_path / "out" / "pink")


def test_p13_new_to_dir(env, monkeypatch):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    run(monkeypatch, *base_args(tmp_path), "--json-format", "dir")
    check_dir_output(tmp_path / "out" / "pink")


@pytest.mark.parametrize("kind", ["new", "old_zip", "old_dir"])
def test_p14_bad_json(env, monkeypatch, capsys, kind):
    tmp_path, vfps, vel = env
    if kind == "new":
        make_new_input(tmp_path, vfps, vel, broken=(2,))
        json_dir, wname = tmp_path / "in" / "cam01_zip", "cam01_00000002.json"
    elif kind == "old_zip":
        make_old_input(tmp_path, broken=(2,))
        json_dir, wname = tmp_path / "cam01_json.zip", "cam01_000002.json"
    else:
        make_old_dir_input(tmp_path, broken=(2,))
        json_dir, wname = tmp_path / "cam01_json", "cam01_000002.json"
    run(monkeypatch, "--video", str(tmp_path / "cam01.mp4"), "--json-dir", str(json_dir),
        "--out-dir", str(tmp_path / "out" / "pink"), "--no-visualize")
    lines = capsys.readouterr().out.splitlines()
    warn = f"WARNING: Failed to parse {wname}, treating as empty"
    assert lines.count(warn) == 1
    assert "Frames without json: 1" in lines
    _, _, recs = read_out(tmp_path / "out" / "pink")
    assert [r["frame_idx"] for r in recs] == [0, 1, 2, 3, 5, 6, 7, 8, 9]
    by = {r["frame_idx"]: r for r in recs}
    assert by[2] == {"version": 1.3, "people": [], "frame_idx": 2, "elapsed_sec": vel[2]}
    assert by[3]["people"][0]["pink_id"] == 1


def test_p15_default_out_dir(env, monkeypatch):
    tmp_path, _, _ = env
    make_old_dir_input(tmp_path)
    run(monkeypatch, "--video", str(tmp_path / "cam01.mp4"),
        "--json-dir", str(tmp_path / "cam01_json"), "--no-visualize")
    assert (tmp_path / "cam01_json_pink_id" / "cam01_00000000-00000009.zip").is_file()


def test_p16_dir_overwrite(env, monkeypatch):
    tmp_path, _, _ = env
    make_old_dir_input(tmp_path)
    out = tmp_path / "out" / "pink"
    out.mkdir(parents=True)
    (out / "cam01_000000.json").write_text("old")
    (out / "note.txt").write_text("memo")
    run(monkeypatch, *dir_args(tmp_path, "--json-format", "dir", "--no-visualize"))
    assert (out / "cam01_000000.json").read_text() != "old"
    assert (out / "note.txt").read_text() == "memo"
    check_names = {p.name for p in out.iterdir()} - {"note.txt"}
    assert check_names == {f"cam01_{i:06d}.json" for i in (0, 1, 2, 3, 5, 6, 7, 8, 9)}


def test_p17_input_unreadable(env, monkeypatch, capsys):
    tmp_path, _, _ = env
    make_old_dir_input(tmp_path)
    (tmp_path / "cam01_json" / "cam01_00000000-00000009.zip").write_bytes(b"x")
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *dir_args(tmp_path, "--no-visualize"))
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: Cannot read input")
               for l in capsys.readouterr().out.splitlines())
    assert not (tmp_path / "out" / "pink").exists()


def test_p18_dir_elapsed_mismatch(env, monkeypatch, capsys):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel, elapsed={7: vel[7] + 0.001})
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *base_args(tmp_path), "--json-format", "dir")
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: elapsed_sec mismatch at frame 7")
               for l in capsys.readouterr().out.splitlines())
    names = {p.name for p in (tmp_path / "out" / "pink").iterdir()}
    assert names == {f"cam01_{i:06d}.json" for i in (0, 1, 2, 3, 5, 6)}


def test_p19_help(monkeypatch, capsys):
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, "--help")
    assert ei.value.code == 0
    assert "--json-format {zip,dir}" in capsys.readouterr().out


def snapshot(d: Path):
    return {p.name: p.read_bytes() for p in d.iterdir()}


def test_p20_zip_exists_for_dir(env, monkeypatch, capsys):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    run(monkeypatch, *base_args(tmp_path))
    out = tmp_path / "out" / "pink"
    before = snapshot(out)
    capsys.readouterr()
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *base_args(tmp_path), "--json-format", "dir")
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: --out-dir already contains zip files")
               for l in capsys.readouterr().out.splitlines())
    assert snapshot(out) == before


def test_p21_json_exists_for_zip(env, monkeypatch, capsys):
    tmp_path, vfps, vel = env
    make_new_input(tmp_path, vfps, vel)
    run(monkeypatch, *base_args(tmp_path), "--json-format", "dir")
    out = tmp_path / "out" / "pink"
    before = snapshot(out)
    capsys.readouterr()
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *base_args(tmp_path))
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: --out-dir already contains JSON frame files")
               for l in capsys.readouterr().out.splitlines())
    assert snapshot(out) == before
