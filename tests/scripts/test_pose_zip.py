import gc
import json
import os
import shutil
import subprocess
import weakref
import zipfile
from pathlib import Path

import pytest

import pose_zip
from pose_zip import PoseZipReader, PoseZipWriter


def make_frame(i: int) -> dict:
    return {
        "version": 1.3,
        "people": [] if i % 3 == 0 else [{
            "person_id": [-1],
            "pose_keypoints_2d": [float(i), float(i) + 0.5, 0.9],
            "bbox": [1.0, 2.0, 3.0, 4.0],
        }],
    }


def expected(i: int, fps_known: bool = True) -> dict:
    return {**make_frame(i), "frame_idx": i,
            "elapsed_sec": i / 30.0 if fps_known else None}


def write_frames(out_dir, frames, frames_per_zip=10, video="v", fps=30.0, elapsed=True):
    with PoseZipWriter(str(out_dir), video, fps, frames_per_zip=frames_per_zip) as w:
        for i in frames:
            w.write(i, i / 30.0 if elapsed else None, make_frame(i))


def make_old_zip(path, names_and_frames, dir_entries=()):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in dir_entries:
            zf.writestr(zipfile.ZipInfo(name), "")
        for name, obj in names_and_frames:
            zf.writestr(name, obj if isinstance(obj, str) else json.dumps(obj))


def make_old_dir(d, names_and_frames):
    d = Path(d)
    d.mkdir(parents=True)
    for name, obj in names_and_frames:
        (d / name).write_text(obj if isinstance(obj, str) else json.dumps(obj))


def break_new_entry(zip_path, entry_name):
    with zipfile.ZipFile(zip_path) as zf:
        items = [(n, zf.read(n)) for n in zf.namelist()]
    with zipfile.ZipFile(zip_path + ".new", "w", zipfile.ZIP_DEFLATED) as zf:
        for n, data in items:
            zf.writestr(n, "{broken" if n == entry_name else data,
                        compress_type=zipfile.ZIP_DEFLATED)
    os.replace(zip_path + ".new", zip_path)


@pytest.fixture
def std(tmp_path):
    out = tmp_path / "out"
    write_frames(out, list(range(25)))
    return out


def frame_numbers(it):
    return [r["frame_idx"] for r in it]


def read_json(zip_path, name):
    with zipfile.ZipFile(zip_path) as zf:
        return json.loads(zf.read(name))


def test_t1_files_and_entries(std):
    assert sorted(os.listdir(std)) == [
        "v_00000000-00000009.zip", "v_00000010-00000019.zip", "v_00000020-00000024.zip"]
    ranges = {0: range(0, 10), 10: range(10, 20), 20: range(20, 25)}
    for a, rng in ranges.items():
        zip_path = next(p for p in std.iterdir() if p.name.startswith(f"v_{a:08d}-"))
        with zipfile.ZipFile(zip_path) as zf:
            assert set(zf.namelist()) == (
                {f"v_{a:08d}/header.json"} | {f"v_{a:08d}/v_{i:08d}.json" for i in rng})


def test_t2_header(std):
    for a, b in [(0, 9), (10, 19), (20, 24)]:
        h = read_json(std / f"v_{a:08d}-{b:08d}.zip", f"v_{a:08d}/header.json")
        assert h == {"video": {"name": "v", "fps": 30.0},
                     "zip": {"first_frame": a, "last_frame": b}}


def test_t3_gap(tmp_path):
    out = tmp_path / "out"
    write_frames(out, list(range(10)) + list(range(13, 25)))
    assert sorted(os.listdir(out)) == [
        "v_00000000-00000009.zip", "v_00000013-00000019.zip", "v_00000020-00000024.zip"]
    with zipfile.ZipFile(out / "v_00000013-00000019.zip") as zf:
        assert all(n.startswith("v_00000013/") for n in zf.namelist())


def test_t4_none_values(tmp_path):
    out = tmp_path / "out"
    write_frames(out, list(range(5)), fps=None, elapsed=False)
    zip_path = out / "v_00000000-00000004.zip"
    h = read_json(zip_path, "v_00000000/header.json")
    assert h["video"]["fps"] is None
    with zipfile.ZipFile(zip_path) as zf:
        text = zf.read("v_00000000/v_00000003.json").decode("utf-8")
    assert '"elapsed_sec":null' in text
    assert json.loads(text) == expected(3, fps_known=False)


def test_t5_deflated(std):
    for p in std.iterdir():
        with zipfile.ZipFile(p) as zf:
            assert all(i.compress_type == zipfile.ZIP_DEFLATED for i in zf.infolist())


def test_t6_no_frames(tmp_path):
    out = tmp_path / "out"
    write_frames(out, [])
    assert out.exists()
    assert os.listdir(out) == []


def test_t7_forward(std):
    with PoseZipReader(str(std)) as r:
        assert list(r.iter_frames()) == [expected(i) for i in range(25)]


def test_t8_range(std):
    with PoseZipReader(str(std)) as r:
        assert frame_numbers(r.iter_frames(8, 21)) == list(range(8, 22))
        assert frame_numbers(r.iter_frames(20, None)) == list(range(20, 25))
        assert frame_numbers(r.iter_frames(None, 3)) == list(range(0, 4))
        assert frame_numbers(r.iter_frames(5, 4)) == []


def test_t9_reverse(std):
    with PoseZipReader(str(std)) as r:
        assert list(r.iter_frames_reverse()) == [expected(i) for i in range(24, -1, -1)]
        assert frame_numbers(r.iter_frames_reverse(8, 21)) == list(range(21, 7, -1))


def test_t10_get(std):
    with PoseZipReader(str(std)) as r:
        for i in (0, 9, 10, 15, 19, 20, 24):
            assert r.get(i) == expected(i)


def test_t11_get_missing(tmp_path):
    out = tmp_path / "out"
    write_frames(out, list(range(10)) + list(range(13, 25)))
    with PoseZipReader(str(out)) as r:
        for i in (10, 11, 12, 25, 100, -1):
            assert r.get(i) is None
        assert r.get(13) == expected(13)


def test_t12_properties(std, tmp_path):
    with PoseZipReader(str(std)) as r:
        assert (r.video_name, r.fps, r.first_frame, r.last_frame) == ("v", 30.0, 0, 24)
    out = tmp_path / "out4"
    write_frames(out, list(range(5)), fps=None, elapsed=False)
    with PoseZipReader(str(out)) as r:
        assert r.fps is None


def test_t13_unzip(std):
    zip_path = str(std / "v_00000010-00000019.zip")
    res = subprocess.run(["unzip", "-p", zip_path, "v_00000010/v_00000015.json"],
                         capture_output=True, check=True)
    assert json.loads(res.stdout) == expected(15)
    res = subprocess.run(["unzip", "-p", zip_path, "v_00000010/header.json"],
                         capture_output=True, check=True)
    assert json.loads(res.stdout) == {"video": {"name": "v", "fps": 30.0},
                                      "zip": {"first_frame": 10, "last_frame": 19}}


def test_t14_old_zip(tmp_path):
    p = tmp_path / "old.zip"
    make_old_zip(p, [(f"x_json/x_{i:06d}.json", make_frame(i)) for i in range(12)]
                 + [("x_json/readme.txt", "memo")], dir_entries=["x_json/"])
    exp = [{**make_frame(i), "frame_idx": i, "elapsed_sec": None} for i in range(12)]
    with PoseZipReader(str(p)) as r:
        assert list(r.iter_frames()) == exp
        assert list(r.iter_frames_reverse()) == exp[::-1]
        assert r.get(0) == exp[0]
        assert r.get(5) == exp[5]
        assert r.get(11) == exp[11]
        assert r.get(12) is None
        assert frame_numbers(r.iter_frames(3, 5)) == [3, 4, 5]
        assert r.video_name == "x"
        assert r.fps is None
        assert r.first_frame == 0
        assert r.last_frame == 11


def test_t15_wide_numbers(tmp_path):
    p = tmp_path / "old.zip"
    make_old_zip(p, [("x_json/x_999999.json", make_frame(1)),
                     ("x_json/x_1000000.json", make_frame(2))])
    with PoseZipReader(str(p)) as r:
        assert frame_numbers(r.iter_frames()) == [999999, 1000000]


def test_t16_order(tmp_path):
    w = PoseZipWriter(str(tmp_path / "a"), "v", 30.0)
    w.write(5, 0.0, make_frame(5))
    with pytest.raises(ValueError):
        w.write(5, 0.0, make_frame(5))
    w2 = PoseZipWriter(str(tmp_path / "b"), "v", 30.0)
    w2.write(5, 0.0, make_frame(5))
    with pytest.raises(ValueError):
        w2.write(3, 0.0, make_frame(3))
    w.close()
    w2.close()


def test_t17_existing(std, tmp_path):
    with pytest.raises(FileExistsError):
        PoseZipWriter(str(std), "v", 30.0)
    d = tmp_path / "tmpdir"
    d.mkdir()
    (d / "v_00000030.zip.tmp").write_bytes(b"")
    with pytest.raises(FileExistsError):
        PoseZipWriter(str(d), "v", 30.0)
    (std / "w_00000000-00000009.zip").write_bytes(b"")
    (std / "notes.txt").write_bytes(b"")
    w = PoseZipWriter(str(std), "v", 30.0, overwrite=True)
    w.close()
    assert sorted(os.listdir(std)) == ["notes.txt", "w_00000000-00000009.zip"]


def test_t18_frames_per_zip(tmp_path):
    for bad in (0, True):
        with pytest.raises(ValueError):
            PoseZipWriter(str(tmp_path / "o"), "v", 30.0, frames_per_zip=bad)


def test_t19_conflicting_keys(tmp_path):
    w = PoseZipWriter(str(tmp_path / "o"), "v", 30.0)
    with pytest.raises(ValueError):
        w.write(5, 1.0, {"version": 1.3, "people": [], "frame_idx": 4})
    with pytest.raises(ValueError):
        w.write(5, 1.0, {"version": 1.3, "people": [], "elapsed_sec": 2.0})
    w.close()


def test_t20_video_name(tmp_path):
    for bad in ("", "a/b"):
        with pytest.raises(ValueError):
            PoseZipWriter(str(tmp_path / "o"), bad, 30.0)


def test_t21_frame_range(tmp_path):
    w = PoseZipWriter(str(tmp_path / "o"), "v", 30.0)
    with pytest.raises(ValueError):
        w.write(-1, 0.0, make_frame(1))
    with pytest.raises(ValueError):
        w.write(100_000_000, 0.0, make_frame(1))
    w.close()


def test_t22_incomplete_output(tmp_path):
    out = tmp_path / "out"
    with pytest.raises(RuntimeError):
        with PoseZipWriter(str(out), "v", 30.0, frames_per_zip=10) as w:
            for i in range(15):
                w.write(i, i / 30.0, make_frame(i))
            raise RuntimeError("boom")
    assert sorted(os.listdir(out)) == ["v_00000000-00000009.zip", "v_00000010.zip.tmp"]
    with pytest.raises(ValueError):
        PoseZipReader(str(out))


def test_t23_empty_dir(tmp_path):
    out = tmp_path / "out"
    write_frames(out, [])
    with pytest.raises(ValueError):
        PoseZipReader(str(out))


def test_t24_invalid_outputs(tmp_path):
    out = tmp_path / "out"
    write_frames(out, list(range(10)), video="v")
    write_frames(out, list(range(10)), video="w")
    with pytest.raises(ValueError):
        PoseZipReader(str(out))
    d1, d2, d3 = tmp_path / "d1", tmp_path / "d2", tmp_path / "d3"
    write_frames(d1, list(range(10)))
    write_frames(d2, list(range(5, 15)), frames_per_zip=100)
    d3.mkdir()
    for d in (d1, d2):
        for p in d.iterdir():
            shutil.copy(p, d3 / p.name)
    with pytest.raises(ValueError):
        PoseZipReader(str(d3))


def test_t25_new_zip_as_old(std):
    with pytest.raises(ValueError):
        PoseZipReader(str(std / "v_00000000-00000009.zip"))


def test_t26_invalid_old_zips(tmp_path):
    cases = {
        "a": [("a/x_000000.json", {}), ("b/x_000001.json", {})],
        "b": [("x_json/x_000000.json", {}), ("x_json/y_000001.json", {})],
        "c": [("x_json/x_000001.json", {}), ("x_json/x_0000001.json", {})],
        "d": [("x_json/readme.txt", "memo")],
    }
    for key, entries in cases.items():
        p = tmp_path / f"{key}.zip"
        make_old_zip(p, entries)
        with pytest.raises(ValueError):
            PoseZipReader(str(p))


def test_t27_missing_path(tmp_path):
    with pytest.raises(FileNotFoundError):
        PoseZipReader(str(tmp_path / "nothing"))


def test_t28_single_live_zipfile(std, monkeypatch):
    refs = []
    orig = pose_zip._open_zipfile

    def f(path, mode="r"):
        gc.collect()
        assert all(ref() is None for ref in refs)
        zf = orig(path, mode)
        refs.append(weakref.ref(zf))
        return zf

    monkeypatch.setattr(pose_zip, "_open_zipfile", f)
    with PoseZipReader(str(std)) as r:
        it = r.iter_frames()
        first = next(it)
        assert r.get(15) == expected(15)
        assert r.get(24) == expected(24)
        nums = [first["frame_idx"]] + frame_numbers(it)
        assert nums == list(range(25))
        assert frame_numbers(r.iter_frames_reverse()) == list(range(24, -1, -1))


def test_t29_rewrite(std, tmp_path):
    with PoseZipReader(str(std)) as r:
        recs = list(r.iter_frames())
    out2 = tmp_path / "out2"
    with PoseZipWriter(str(out2), "v", 30.0, frames_per_zip=10) as w:
        for rec in recs:
            w.write(rec["frame_idx"], rec["elapsed_sec"], rec)
    with PoseZipReader(str(out2)) as r:
        assert list(r.iter_frames()) == [expected(i) for i in range(25)]


def test_t30_io_error(tmp_path, monkeypatch):
    def g(src, dst):
        raise OSError("simulated")

    monkeypatch.setattr(pose_zip, "_replace", g)
    w = PoseZipWriter(str(tmp_path / "out"), "v", 30.0, frames_per_zip=10)
    for i in range(10):
        w.write(i, i / 30.0, make_frame(i))
    with pytest.raises(OSError):
        w.write(10, 10 / 30.0, make_frame(10))
    w.close()
    with pytest.raises(ValueError):
        w.write(11, 11 / 30.0, make_frame(11))


def test_t31_deleted_files():
    root = Path(__file__).resolve().parents[2]
    for rel in ("scripts/pose_store.py", "scripts/convert_json_to_pose_store.py",
                "tests/scripts/test_pose_store.py",
                "tests/scripts/test_convert_json_to_pose_store.py"):
        assert not (root / rel).exists()


def test_t32_old_dir(tmp_path):
    d = tmp_path / "x_json"
    make_old_dir(d, [(f"x_{i:06d}.json", make_frame(i)) for i in range(12)]
                 + [("readme.txt", "memo")])
    (d / "sub").mkdir()
    (d / "sub" / "x_000099.json").write_text(json.dumps(make_frame(99)))
    exp = [{**make_frame(i), "frame_idx": i, "elapsed_sec": None} for i in range(12)]
    with PoseZipReader(str(d)) as r:
        assert list(r.iter_frames()) == exp
        assert list(r.iter_frames_reverse()) == exp[::-1]
        assert r.get(0) == exp[0]
        assert r.get(5) == exp[5]
        assert r.get(11) == exp[11]
        assert r.get(12) is None
        assert frame_numbers(r.iter_frames(3, 5)) == [3, 4, 5]
        assert r.video_name == "x"
        assert r.fps is None
        assert r.first_frame == 0
        assert r.last_frame == 11
        assert r.format_kind == "old_dir"


def test_t33_format_kind(std, tmp_path):
    with PoseZipReader(str(std)) as r:
        assert r.format_kind == "new"
    p = tmp_path / "old.zip"
    make_old_zip(p, [(f"x_json/x_{i:06d}.json", make_frame(i)) for i in range(3)])
    with PoseZipReader(str(p)) as r:
        assert r.format_kind == "old_zip"


def test_t34_invalid_dirs(tmp_path):
    make_old_dir(tmp_path / "a", [("x_000000.json", {}), ("y_000001.json", {})])
    make_old_dir(tmp_path / "b", [("x_000001.json", {}), ("x_0000001.json", {})])
    write_frames(tmp_path / "c", list(range(10)))
    (tmp_path / "c" / "v_000000.json").write_text("{}")
    for name in ("a", "b", "c"):
        with pytest.raises(ValueError):
            PoseZipReader(str(tmp_path / name))


def make_broken_inputs(tmp_path):
    write_frames(tmp_path / "n", list(range(6)))
    break_new_entry(str(tmp_path / "n" / "v_00000000-00000005.zip"), "v_00000000/v_00000003.json")
    make_old_zip(tmp_path / "o.zip",
                 [(f"x_json/x_{i:06d}.json", "{broken" if i == 3 else make_frame(i))
                  for i in range(6)])
    make_old_dir(tmp_path / "d",
                 [(f"x_{i:06d}.json", "{broken" if i == 3 else make_frame(i))
                  for i in range(6)])
    return [(tmp_path / "n", "v_00000000/v_00000003.json"),
            (tmp_path / "o.zip", "x_json/x_000003.json"),
            (tmp_path / "d", "x_000003.json")]


def test_t35_on_bad_json(tmp_path):
    empty = {"version": 1.3, "people": [], "frame_idx": 3, "elapsed_sec": None}
    for path, entry in make_broken_inputs(tmp_path):
        calls = []
        with PoseZipReader(str(path), on_bad_json=lambda name, n: calls.append((name, n))) as r:
            recs = list(r.iter_frames())
            assert [x["frame_idx"] for x in recs] == [0, 1, 2, 3, 4, 5]
            assert recs[3] == empty
            assert recs[4]["people"] == make_frame(4)["people"]
            assert calls == [(entry, 3)]
            assert r.get(3) == empty
            assert len(calls) == 2


def test_t36_bad_json_without_callback(tmp_path):
    for path, _ in make_broken_inputs(tmp_path):
        with PoseZipReader(str(path)) as r:
            with pytest.raises(ValueError):
                list(r.iter_frames())
            with pytest.raises(ValueError):
                r.get(3)
