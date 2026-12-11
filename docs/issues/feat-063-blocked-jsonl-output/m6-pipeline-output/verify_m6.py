"""feat-063 M6 確認スクリプト（make-clip / check-clip / check-full / check-split）。"""
import argparse
import json
import os
import re
import sys
import zipfile

import cv2

_SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        '..', '..', '..', '..', 'scripts'))
sys.path.insert(0, _SCRIPTS)
from pose_zip import PoseZipReader  # noqa: E402

_results = []


def report(ok: bool, cid: str, content: str, reason: str = '') -> None:
    if ok:
        line = f'PASS {cid} {content}'
    else:
        line = f'FAIL {cid} {content}: {reason}'
    _results.append(ok)
    print(line)


def finish() -> int:
    if all(_results):
        print('ALL PASS')
        return 0
    print('SOME FAILED')
    return 1


def read_video(path: str):
    """先頭から read() して (読めたフレーム数, 取得経過時間のリスト) を返す。"""
    cap = cv2.VideoCapture(path)
    times = []
    while True:
        ret, _ = cap.read()
        if not ret:
            break
        times.append(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    return len(times), times, fps


def cmd_make_clip(args) -> int:
    cap = cv2.VideoCapture(args.src)
    if not cap.isOpened():
        print(f'cannot open: {args.src}', file=sys.stderr)
        return 1
    fps = cap.get(cv2.CAP_PROP_FPS)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    parent = os.path.dirname(args.dst)
    if parent:
        os.makedirs(parent, exist_ok=True)
    writer = cv2.VideoWriter(args.dst, cv2.VideoWriter_fourcc(*'mp4v'), fps, (w, h))
    n = 0
    for _ in range(args.frames):
        ret, frame = cap.read()
        if not ret:
            break
        writer.write(frame)
        n += 1
    cap.release()
    writer.release()
    if n < args.frames:
        print(f'only {n} frames readable from {args.src} (< {args.frames})', file=sys.stderr)
        return 1
    cap2 = cv2.VideoCapture(args.dst)
    count = int(cap2.get(cv2.CAP_PROP_FRAME_COUNT))
    cap2.release()
    readable, _, _ = read_video(args.dst)
    print(f'frames={count} readable={readable}')
    return 0


def _list_json(d: str) -> list:
    return sorted(n for n in os.listdir(d)) if os.path.isdir(d) else []


def cmd_check_clip(args) -> int:
    stem = os.path.splitext(os.path.basename(args.video))[0]
    n, times, vfps = read_video(args.video)
    before_d = os.path.join(args.before, f'{stem}_json')
    after_d = os.path.join(args.after_dir, f'{stem}_json')
    zip_d = os.path.join(args.after_zip, f'{stem}_zip')

    # K1
    cid, content = 'K1', 'dir 出力が改修前と名前・バイト列で一致'
    nb, na = _list_json(before_d), _list_json(after_d)
    if set(nb) != set(na):
        report(False, cid, content, f'ファイル名の集合が不一致 (before={len(nb)}, after={len(na)})')
    elif len(nb) != n:
        report(False, cid, content, f'要素数 {len(nb)} != N={n}')
    else:
        bad = None
        for name in nb:
            with open(os.path.join(before_d, name), 'rb') as f1, \
                    open(os.path.join(after_d, name), 'rb') as f2:
                if f1.read() != f2.read():
                    bad = name
                    break
        if bad is not None:
            report(False, cid, content, f'バイト列が不一致: {bad}')
        else:
            report(True, cid, content)

    # K2
    report(not os.path.exists(os.path.join(args.after_dir, f'{stem}_zip')),
           'K2', 'dir 出力で _zip を作らない', '_zip が存在する')

    # K3
    cid, content = 'K3', 'zip 出力はファイルが .zip のみで _json がない'
    files = os.listdir(zip_d) if os.path.isdir(zip_d) else None
    if files is None:
        report(False, cid, content, f'{zip_d} がない')
    elif not all(f.endswith('.zip') for f in files) or any(f.endswith('.zip.tmp') for f in files):
        report(False, cid, content, f'.zip 以外のファイルがある: {files}')
    elif os.path.exists(os.path.join(args.after_zip, f'{stem}_json')):
        report(False, cid, content, '_json が存在する')
    else:
        report(True, cid, content)

    # K4〜K7
    records = None
    reader = None
    try:
        reader = PoseZipReader(zip_d)
        records = list(reader.iter_frames())
    except Exception as e:  # noqa: BLE001
        report(False, 'K4', 'frame_idx の列が range(N)', f'読み出し失敗: {e!r}')
    if records is not None:
        idxs = [r['frame_idx'] for r in records]
        report(idxs == list(range(n)), 'K4', 'frame_idx の列が range(N)',
               f'列が不一致 (len={len(idxs)}, N={n})')

        # K5
        cid, content = 'K5', 'フレーム辞書が改修前の JSON と一致'
        bad = None
        for r in records:
            d = {k: v for k, v in r.items() if k not in ('frame_idx', 'elapsed_sec')}
            p = os.path.join(before_d, f'{stem}_{r["frame_idx"]:06d}.json')
            try:
                with open(p) as f:
                    ref = json.load(f)
            except OSError:
                bad = f'{stem}_{r["frame_idx"]:06d}.json (なし)'
                break
            if d != ref:
                bad = f'{stem}_{r["frame_idx"]:06d}.json'
                break
        report(bad is None, cid, content, f'最初の不一致: {bad}')

        # K6
        report(reader.video_name == stem and reader.fps == vfps, 'K6',
               'video_name == stem かつ fps == CAP_PROP_FPS',
               f'video_name={reader.video_name!r}, fps={reader.fps!r}, expected fps={vfps!r}')

        # K7
        cid, content = 'K7', 'elapsed_sec と エントリ名のフレーム番号が一致'
        reason = None
        if len(times) != len(records):
            reason = f'件数不一致 (times={len(times)}, records={len(records)})'
        else:
            for r in records:
                if r['elapsed_sec'] != times[r['frame_idx']]:
                    reason = f'elapsed_sec 不一致: frame {r["frame_idx"]}'
                    break
        if reason is None:
            name_re = re.compile(r'^.+_(\d{8})\.json$')
            for zn in sorted(os.listdir(zip_d)):
                with zipfile.ZipFile(os.path.join(zip_d, zn)) as zf:
                    for en in zf.namelist():
                        base = en[en.rfind('/') + 1:]
                        if base == 'header.json':
                            continue
                        m = name_re.fullmatch(base)
                        if m is None:
                            reason = f'想定外のエントリ名: {zn}:{en}'
                            break
                        rec = json.loads(zf.read(en))
                        if int(m.group(1)) != rec['frame_idx']:
                            reason = f'エントリ名と frame_idx が不一致: {zn}:{en}'
                            break
                if reason is not None:
                    break
        report(reason is None, cid, content, reason or '')
    if reader is not None:
        reader.close()

    # K8
    cnt = 0
    for _, _, fs in os.walk(args.pink):
        cnt += sum(1 for f in fs if f.endswith('.json'))
    report(cnt == n, 'K8', 'pink 出力の .json 数が N', f'{cnt} != N={n}')
    return finish()


def cmd_check_full(args) -> int:
    stem = os.path.splitext(os.path.basename(args.video))[0]
    vfps = None
    cap = cv2.VideoCapture(args.video)
    vfps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()

    files = sorted(os.listdir(args.zip_dir)) if os.path.isdir(args.zip_dir) else []
    report(files == [args.expect_zip], 'F1', 'zip が expect-zip の 1 個だけ', f'files={files}')

    reader = None
    try:
        reader = PoseZipReader(args.zip_dir)
        idxs = [r['frame_idx'] for r in reader.iter_frames()]
        report(idxs == list(range(args.expect_frames)), 'F2',
               'frame_idx の列が range(expect-frames)', f'len={len(idxs)}')
        report(reader.fps == vfps and reader.video_name == stem, 'F3',
               'fps と video_name が動画と一致',
               f'fps={reader.fps!r} (expected {vfps!r}), video_name={reader.video_name!r}')
    except Exception as e:  # noqa: BLE001
        report(False, 'F2', 'frame_idx の列が range(expect-frames)', f'読み出し失敗: {e!r}')
        report(False, 'F3', 'fps と video_name が動画と一致', f'読み出し失敗: {e!r}')
    finally:
        if reader is not None:
            reader.close()
    return finish()


def cmd_check_split(args) -> int:
    stem = os.path.splitext(os.path.basename(args.video))[0]
    p = args.frames_per_zip
    n, times, vfps = read_video(args.video)
    expected = []
    k = 0
    while p * k < n:
        expected.append((p * k, min(p * (k + 1), n) - 1))
        k += 1
    names = {f'{stem}_{a:08d}-{b:08d}.zip': (a, b) for a, b in expected}

    # S1
    files = sorted(os.listdir(args.zip_dir)) if os.path.isdir(args.zip_dir) else []
    report(set(files) == set(names) and len(files) == len(names), 'S1',
           'zip のファイル名の集合が期待と一致',
           f'files={files[:3]}... expected={sorted(names)[:3]}... (files={len(files)}, expected={len(names)})')

    # S2
    reason = None
    for zn, (a, b) in names.items():
        try:
            with zipfile.ZipFile(os.path.join(args.zip_dir, zn)) as zf:
                h = json.loads(zf.read(f'{stem}_{a:08d}/header.json'))
        except Exception as e:  # noqa: BLE001
            reason = f'{zn}: 読み出し失敗 {e!r}'
            break
        exp = {'video': {'name': stem, 'fps': vfps}, 'zip': {'first_frame': a, 'last_frame': b}}
        if h != exp:
            reason = f'{zn}: header={h!r}'
            break
    report(reason is None, 'S2', 'header.json が期待と一致', reason or '')

    # S3
    reason = None
    for zn, (a, b) in names.items():
        try:
            with zipfile.ZipFile(os.path.join(args.zip_dir, zn)) as zf:
                cnt = len(zf.namelist())
        except Exception as e:  # noqa: BLE001
            reason = f'{zn}: 読み出し失敗 {e!r}'
            break
        if cnt != b - a + 2:
            reason = f'{zn}: エントリ数 {cnt} != {b - a + 2}'
            break
    report(reason is None, 'S3', 'エントリ数が b - a + 2', reason or '')

    # S4, S5
    reader = None
    try:
        reader = PoseZipReader(args.zip_dir)
        records = list(reader.iter_frames())
        idxs = [r['frame_idx'] for r in records]
        report(idxs == list(range(n)), 'S4', 'frame_idx の列が range(N)',
               f'列が不一致 (len={len(idxs)}, N={n})')
        reason = None
        if len(times) != len(records):
            reason = f'件数不一致 (times={len(times)}, records={len(records)})'
        else:
            for r in records:
                if r['elapsed_sec'] != times[r['frame_idx']]:
                    reason = f'elapsed_sec 不一致: frame {r["frame_idx"]}'
                    break
        report(reason is None, 'S5', 'elapsed_sec が取得経過時間と一致', reason or '')
    except Exception as e:  # noqa: BLE001
        report(False, 'S4', 'frame_idx の列が range(N)', f'読み出し失敗: {e!r}')
        report(False, 'S5', 'elapsed_sec が取得経過時間と一致', f'読み出し失敗: {e!r}')
    finally:
        if reader is not None:
            reader.close()

    total = sum(os.path.getsize(os.path.join(args.zip_dir, f)) for f in files
                if os.path.isfile(os.path.join(args.zip_dir, f)))
    print(f'info N={n} zips={len(files)} bytes={total}')
    return finish()


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('make-clip')
    a.add_argument('--src', required=True)
    a.add_argument('--dst', required=True)
    a.add_argument('--frames', type=int, required=True)
    b = sub.add_parser('check-clip')
    b.add_argument('--video', required=True)
    b.add_argument('--before', required=True)
    b.add_argument('--after-dir', required=True)
    b.add_argument('--after-zip', required=True)
    b.add_argument('--pink', required=True)
    c = sub.add_parser('check-full')
    c.add_argument('--video', required=True)
    c.add_argument('--zip-dir', required=True)
    c.add_argument('--expect-frames', type=int, required=True)
    c.add_argument('--expect-zip', required=True)
    d = sub.add_parser('check-split')
    d.add_argument('--video', required=True)
    d.add_argument('--zip-dir', required=True)
    d.add_argument('--frames-per-zip', type=int, required=True)
    args = p.parse_args()
    return {'make-clip': cmd_make_clip, 'check-clip': cmd_check_clip,
            'check-full': cmd_check_full, 'check-split': cmd_check_split}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
