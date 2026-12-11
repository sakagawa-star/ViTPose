import json
import os
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pytest

import pose_zip
import visualize_patient_video

FRAMES = [0, 1, 2, 3, 5, 6, 7, 8, 9]


def make_video(path: Path) -> None:
    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (64, 64))
    for _ in range(10):
        img = np.zeros((64, 64, 3), dtype=np.uint8)
        img[8:24, 8:24] = (180, 105, 255)
        w.write(img)
    w.release()


def frame_dict() -> dict:
    a = {"person_id": [-1], "pose_keypoints_2d": [0.0] * 78,
         "bbox": [8.0, 8.0, 24.0, 24.0], "bbox_score": 0.9, "pink_id": 1}
    b = {"person_id": [-1], "pose_keypoints_2d": [0.0] * 78,
         "bbox": [40.0, 40.0, 56.0, 56.0], "bbox_score": 0.8, "pink_id": -1}
    return {"version": 1.3, "people": [a, b]}


def break_new_entry(zip_path, entry_name):
    with zipfile.ZipFile(zip_path) as zf:
        items = [(n, zf.read(n)) for n in zf.namelist()]
    with zipfile.ZipFile(zip_path + ".new", "w", zipfile.ZIP_DEFLATED) as zf:
        for n, data in items:
            zf.writestr(n, "{broken" if n == entry_name else data,
                        compress_type=zipfile.ZIP_DEFLATED)
    os.replace(zip_path + ".new", zip_path)


def make_input(tmp_path, kind):
    if kind == "new":
        d = tmp_path / "in" / "cam01_zip"
        with pose_zip.PoseZipWriter(str(d), "cam01", 30.0) as w:
            for i in FRAMES:
                w.write(i, i / 30.0, frame_dict())
        break_new_entry(str(d / "cam01_00000000-00000009.zip"),
                        "cam01_00000000/cam01_00000002.json")
        return str(d), "cam01_00000000/cam01_00000002.json"
    if kind == "old_zip":
        p = tmp_path / "cam01_json.zip"
        with zipfile.ZipFile(p, "w") as zf:
            for i in FRAMES:
                zf.writestr(f"cam01_json/cam01_{i:06d}.json",
                            "{broken" if i == 2 else json.dumps(frame_dict()))
        return str(p), "cam01_json/cam01_000002.json"
    d = tmp_path / "cam01_json"
    d.mkdir()
    for i in FRAMES:
        (d / f"cam01_{i:06d}.json").write_text(
            "{broken" if i == 2 else json.dumps(frame_dict()))
    return str(d), "cam01_000002.json"


def common(tmp):
    return ["--video", str(tmp / "cam01.mp4"), "--out-dir", str(tmp / "out"),
            "--id-type", "pink_id", "--mode", "all"]


def out_video(tmp) -> Path:
    return tmp / "out" / "vis_pink_id_all_cam01.mp4"


def expected_events(frames):
    ev = []
    for f in frames:
        ev.append(("frame", f))
        if f in {0, 1, 3, 5, 6, 7, 8, 9}:
            ev.append(("person", 8.0, 1))
            ev.append(("person", 40.0, -1))
    return ev


def record(monkeypatch):
    events = []
    orig_frame = visualize_patient_video.draw_frame_number
    orig_person = visualize_patient_video.draw_person

    def rec_frame(img, frame_idx):
        events.append(("frame", frame_idx))
        orig_frame(img, frame_idx)

    def rec_person(img, person, color, id_type, kpt_thr, debug_flags):
        events.append(("person", person["bbox"][0], person["pink_id"]))
        orig_person(img, person, color, id_type, kpt_thr, debug_flags)

    monkeypatch.setattr(visualize_patient_video, "draw_frame_number", rec_frame)
    monkeypatch.setattr(visualize_patient_video, "draw_person", rec_person)
    return events


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["visualize_patient_video.py", *args])
    visualize_patient_video.main()


def frame_count(path: Path) -> int:
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    return n


@pytest.mark.parametrize("kind", ["new", "old_zip", "old_dir"])
def test_v1_formats(tmp_path, monkeypatch, capsys, kind):
    make_video(tmp_path / "cam01.mp4")
    path, name = make_input(tmp_path, kind)
    events = record(monkeypatch)
    run(monkeypatch, *common(tmp_path), "--json-dir", path)
    assert events == expected_events(range(10))
    warns = [l for l in capsys.readouterr().out.splitlines() if l.startswith("WARNING: ")]
    assert warns == [f"WARNING: Failed to parse {os.path.join(path, name)}"]
    assert frame_count(out_video(tmp_path)) == 10


@pytest.mark.parametrize("kind", ["new", "old_zip", "old_dir"])
def test_v2_range(tmp_path, monkeypatch, capsys, kind):
    make_video(tmp_path / "cam01.mp4")
    path, _ = make_input(tmp_path, kind)
    events = record(monkeypatch)
    run(monkeypatch, *common(tmp_path), "--json-dir", path,
        "--draw-start", "3", "--draw-end", "6")
    assert events == expected_events([3, 4, 5, 6])
    assert not [l for l in capsys.readouterr().out.splitlines()
                if l.startswith("WARNING: ")]
    assert frame_count(out_video(tmp_path)) == 4


def test_v3_same_events(tmp_path, monkeypatch):
    results = []
    for kind in ("new", "old_zip", "old_dir"):
        sub = tmp_path / kind
        sub.mkdir()
        make_video(sub / "cam01.mp4")
        path, _ = make_input(sub, kind)
        events = record(monkeypatch)
        run(monkeypatch, *common(sub), "--json-dir", path)
        results.append(list(events))
    assert results[0] == results[1] == results[2]


def test_v4_input_missing(tmp_path, monkeypatch, capsys):
    make_video(tmp_path / "cam01.mp4")
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *common(tmp_path), "--json-dir", str(tmp_path / "none"))
    assert ei.value.code == 1
    assert f"ERROR: JSON directory not found: {tmp_path / 'none'}" in \
        capsys.readouterr().out.splitlines()
    assert not out_video(tmp_path).exists()


def test_v5_mixed_prefixes(tmp_path, monkeypatch, capsys):
    make_video(tmp_path / "cam01.mp4")
    d = tmp_path / "mixed"
    d.mkdir()
    (d / "cam01_000000.json").write_text(json.dumps(frame_dict()))
    (d / "cam02_000001.json").write_text(json.dumps(frame_dict()))
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *common(tmp_path), "--json-dir", str(d))
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: Cannot read input")
               for l in capsys.readouterr().out.splitlines())
    assert not out_video(tmp_path).exists()


def test_v6_empty_dir(tmp_path, monkeypatch, capsys):
    make_video(tmp_path / "cam01.mp4")
    d = tmp_path / "empty"
    d.mkdir()
    with pytest.raises(SystemExit) as ei:
        run(monkeypatch, *common(tmp_path), "--json-dir", str(d))
    assert ei.value.code == 1
    assert any(l.startswith("ERROR: Cannot read input")
               for l in capsys.readouterr().out.splitlines())
    assert not out_video(tmp_path).exists()
