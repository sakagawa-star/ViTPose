# feat-063 M4b 機能設計書: `postprocess_pink_id.py` の旧形式のディレクトリの入出力

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.1 読み出し器の改修（入力の形式の判定・旧形式のディレクトリの読み出し）、6 テスト（T32〜T34） |
| FR-002 | 4.1 読み出し器の改修（解析できないフレーム）、6 テスト（T35・T36） |
| FR-003 | 4.2 本スクリプトの改修（入力）、6 テスト（P7・P15・P17） |
| FR-004 | 4.2 本スクリプトの改修（出力・別の形式の出力の拒否）、4.3 確認スクリプト、5 実施手順（フェーズ B）、6 テスト（P12・P13・P16・P18〜P21） |
| FR-005 | 4.2 本スクリプトの改修（解析できないフレーム。記録の保持量は手順 4 の説明）、6 テスト（P14） |
| FR-006 | 4.3 確認スクリプト、5 実施手順（フェーズ B） |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 | 作成・変更する者 |
|---|---|---|---|
| `scripts/pose_zip.py` | 変更 | 読み出し器（4.1） | 実装者（フェーズ A） |
| `scripts/postprocess_pink_id.py` | 変更 | 入力・出力・解析できないフレーム（4.2） | 実装者（フェーズ A） |
| `tests/scripts/test_pose_zip.py` | 変更（テストの追加のみ） | T32〜T36（6.1） | 実装者（フェーズ A） |
| `tests/scripts/test_postprocess_pink_id.py` | 変更（P7 の書き換えとテストの追加） | P7・P12〜P19（6.2） | 実装者（フェーズ A） |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果 | 実装者（フェーズ A） |
| `docs/issues/feat-063-blocked-jsonl-output/m4b-old-dir-io/verify_m4b.py` | 新規 | 旧形式のディレクトリの比較（4.3） | 実装者（フェーズ A） |
| `docs/issues/feat-063-blocked-jsonl-output/m4b-old-dir-io/check_result.txt` | 新規 | 実データでの確認の出力の記録（5 節） | Claude Code 本体（フェーズ B） |
| `experiments/results/feat-063-m4b/` 配下 | 新規（git 管理外） | 実データでの確認の出力 | 各スクリプト |

上記以外のファイルは変更しない（`scripts/visualize_patient_video.py`・M4 の `verify_m4.py` も変更しない。`requirements.md` C-2・C-6）。以下、`docs/issues/feat-063-blocked-jsonl-output/m4b-old-dir-io/` を `{M4b}`、`experiments/results/feat-063-m4b` を `{R}`、`experiments/results/feat-063-m4` を `{R4}`、`experiments/results/feat-063-m6` を `{R6}` と書く。

### 2.2 依存関係

- `scripts/pose_zip.py` は標準ライブラリだけを使う（変更後も同じ）。`from typing import Iterator` を `from typing import Callable, Iterator` に替える
- `scripts/postprocess_pink_id.py` は、M4 版の import に `import contextlib` を加える（`import argparse` の次の行。アルファベット順）
- `{M4b}/verify_m4b.py` は標準ライブラリ（`argparse`・`hashlib`・`json`・`os`・`sys`）だけを使う
- 実データでの確認は M4 の `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/verify_m4.py`（変更しない）の `compare-old` も使う

## 3. 技術スタック・入出力

- Python 3.10.16（uv 仮想環境）、opencv-python 4.13.0.92、numpy（既存）、pytest 9.2.0。新たなライブラリは導入しない
- 実行はすべてリポジトリのルートで `uv run python ...` / `uv run pytest ...` で行う

実データでの確認（フェーズ B）の入出力（`requirements.md` C-5）:

| 種別 | パス | 形式 |
|---|---|---|
| 入力（動画） | `experiments/input/camSony1_L.mp4` | MP4。公称 30.0 fps、321,239 フレーム |
| 入力（旧形式のディレクトリ） | `experiments/results/camSony1_L_json-speedup/camSony1_L_json/` | 321,239 ファイル。名前 `camSony1_L_{6 桁}.json` |
| 基準（M4 の基準実行の出力） | `{R4}/old/camSony1_L_json_pink_id/`、`{R4}/old/vis_pink_id_filter_camSony1_L.mp4` | 改修前の出力の旧形式のディレクトリと確認動画 |
| 入力（M6 の確認用クリップ） | `{R6}/clip/camSony1_S_clip30.mp4`、`{R6}/after_dir/camSony1_S_clip30_json/` | 30 フレームの動画と、M6 の旧形式の出力（30 ファイル） |
| 基準（M6 の確認の `pink_id` 付与） | `{R6}/pink/` | 改修前の本スクリプトを `--no-visualize` で実行した出力（30 ファイル） |
| 出力（確認 1） | `{R}/dir_out/camSony1_L_json_pink_id/`、`{R}/dir_out/vis_pink_id_filter_camSony1_L.mp4` | 旧形式のディレクトリと確認動画 |
| 出力（確認 2） | `{R}/zip_out/camSony1_L_json_pink_id/`、`{R}/zip_out/vis_pink_id_filter_camSony1_L.mp4` | 新形式の zip と確認動画 |
| 出力（確認 3） | `{R}/m6_dir/pink/` | 旧形式のディレクトリ |
| 出力 | `{R}/check1.json`・`{R}/check2.json`・`{R}/check3.json`、`{R}/run1.log`・`{R}/run2.log`・`{R}/run3.log` | 確認の結果と実行時の標準出力 |

## 4. 各機能の詳細設計

### 4.1 `scripts/pose_zip.py` の読み出し器の改修（FR-001・FR-002）

書き出し器（`PoseZipWriter`）、モジュール先頭の定数・正規表現・`_open_zipfile`・`_replace`・`_dumps`、読み出し器の `_init_new`・`_init_old`・`_scan_old`・`_load_new_part`・`_target_parts`・`_bounds`・`iter_frames`・`iter_frames_reverse` の処理は変更しない（下に書いた変更を除く）。モジュールの docstring の 2 行目 `新形式の zip は出力ディレクトリに並べ、旧形式の zip（旧形式のディレクトリを丸ごと zip にしたもの）も` を `新形式の zip は出力ディレクトリに並べ、旧形式の zip（旧形式のディレクトリを丸ごと zip にしたもの）と旧形式のディレクトリも` に替える。クラスの docstring を `新形式の出力ディレクトリ、旧形式の zip、または旧形式のディレクトリからフレームレコードを読む。` に替える。

#### コンストラクタ

シグネチャを `def __init__(self, path: str, on_bad_json: Callable[[str, int], None] | None = None) -> None:` にする。処理の順:

1. `if not os.path.exists(path): raise FileNotFoundError(path)`（M3c のまま）
2. M3c の属性の初期化（`self._path`・`self._closed`・`self._cache_i`・`self._cache_zf`・`self._cache_frames`・`self._parts`・`self._firsts`・`self._video`・`self._fps`）はそのまま。加えて `self._on_bad_json = on_bad_json`、`self._dir_frames: list[tuple[int, str]] | None = None` とする。M3c の `self._old = not os.path.isdir(path)` の行は下の 3 に置き換える
3. 入力の形式の判定:
   - `os.path.isdir(path)` が偽なら `self._kind = "old_zip"`
   - 真なら `names = sorted(os.listdir(path))`、`has_zip = any(_ZIP_NAME_RE.fullmatch(n) or _TMP_NAME_RE.fullmatch(n) for n in names)`、`has_json = any(_OLD_JSON_RE.fullmatch(n) and os.path.isfile(os.path.join(path, n)) for n in names)`。`has_zip and has_json` なら `raise ValueError(f"both zip files and json frames in: {path}")`。`has_json` なら `self._kind = "old_dir"`、そうでなければ `self._kind = "new"`
   - `self._old = self._kind != "new"`
4. `self._kind` が `"new"` なら `self._init_new()`、`"old_zip"` なら `self._init_old()`、`"old_dir"` なら `self._init_old_dir(names)` を呼ぶ（`_init_new` は M3c のまま。新形式の zip も書き込み中の zip もフレームファイルもない場合は `_init_new` が `ValueError("no zip files in: ...")` を送出する。`requirements.md` FR-001 基準 4）
5. `self._firsts = [p[1] for p in self._parts]`（M3c のまま）

#### `_init_old_dir(self, names: list[str]) -> None`（新規）

```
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
```

`found` は判定（3）で `has_json` が真なので空にならない。サブディレクトリと、名前が一致しないファイルは無視する（`requirements.md` FR-001 基準 8）。（上のコードは意図の伝達のためのもの。同じ動作なら書き方は問わない。以下のコードも同じ）

#### `_open_part(self, i)` の変更

先頭に `if self._kind == "old_dir": return None, self._dir_frames` を加える（ファイルを開かないので、キャッシュを使わない）。それ以外は M3c のまま。

#### `_decode` の変更

シグネチャを `def _decode(self, data: bytes, name: str, n: int) -> dict:` に替える（M3c は `zf` を受けて中で `zf.read(name)` していた。読む処理を呼び出し側に移す）。処理:

1. `obj = json.loads(data)` を `try` で行い、`(json.JSONDecodeError, UnicodeDecodeError)` を受けたら:
   - `self._on_bad_json is None` なら `raise ValueError(f"cannot parse json: {name}") from None`（M3c のまま）
   - そうでなければ `self._on_bad_json(name, n)` を呼び、`{"version": 1.3, "people": [], "frame_idx": n, "elapsed_sec": None}` を返す（空のフレームレコード。下の 2・3 は行わない）
2. `if not isinstance(obj, dict): raise ValueError(f"frame is not a json object: {name}")`（M3c のまま。`on_bad_json` の有無によらない。`requirements.md` FR-002 基準 4）
3. `self._old` が真なら `frame_idx`・`elapsed_sec` を補う処理（M3c のまま）。`old_dir` でも `self._old` が真なので同じに行う

#### `_read_frame(self, i, name, n)` の変更

```
if self._kind == "old_dir":
    with open(os.path.join(self._path, name), "rb") as f:
        data = f.read()
else:
    data = self._open_part(i)[0].read(name)
return self._decode(data, name, n)
```

#### `get(self, frame_idx)` の変更

M3c の範囲の確認（`if not first <= frame_idx <= last: return None`）の直後に次を加える:

```
if self._kind == "old_dir":
    frames = self._dir_frames
    k = bisect.bisect_left(frames, (frame_idx, ""))
    if k >= len(frames) or frames[k][0] != frame_idx:
        return None
    return self._read_frame(0, frames[k][1], frame_idx)
```

M3c の最後の `return self._decode(zf, name, frame_idx)` を `return self._decode(zf.read(name), name, frame_idx)` に替える。

#### `format_kind` プロパティ（新規）

```
@property
def format_kind(self) -> str:
    return self._kind
```

`"new"`・`"old_zip"`・`"old_dir"` のいずれかを返す（`requirements.md` FR-001 基準 9）。`video_name` プロパティの直前に置く。

#### `close(self)` の変更

M3c の処理に `self._dir_frames = None` を加える（`self._cache_frames = None` の次の行）。

#### エラーハンドリング（読み出し器。追加分）

| 誤り | 検出 | 動作 |
|---|---|---|
| ディレクトリに新形式の zip（または書き込み中の zip）とフレームファイルの両方がある | コンストラクタ 3 | `ValueError("both zip files and json frames in: ...")` |
| 旧形式のディレクトリに接頭辞が 2 種類以上 | `_init_old_dir` | `ValueError("multiple prefixes in directory: ...")` |
| 旧形式のディレクトリに同じフレーム番号のフレームファイルが 2 つ以上 | `_init_old_dir` | `ValueError("duplicate frame number {n} in directory: ...")` |
| 解析できないフレーム（`on_bad_json` なし） | `_decode` | `ValueError("cannot parse json: ...")`（M3c のまま） |
| 解析できないフレーム（`on_bad_json` あり） | `_decode` | `on_bad_json(name, n)` を呼び、空のフレームレコードを返す |
| 開いた後にフレームファイルが消えた | `_read_frame` | `open` の `FileNotFoundError` をそのまま送出する |

### 4.2 `scripts/postprocess_pink_id.py` の改修（FR-003〜FR-005）

改修は次の項目に限る。ここに書かない部分（HSV 設定、`pink_id` の選択、付与キーの値、確認動画の描画、集計、進捗表示、ほかのオプション、M4 版の新形式の出力・照合・後始末）は M4 版のまま変えない（`requirements.md` C-3・C-4）。

#### docstring

M4 版のモジュールの docstring の「入力」の 2 行目を `  - HALPE 26 OpenPose JSON（run_halpe26_pipeline_yolo11.py の zip 出力のディレクトリ、旧形式の JSON ディレクトリ、または旧形式の JSON ディレクトリを zip にしたもの）` に、「出力」の本文を `  指定した出力ディレクトリに、新形式の zip（pose_zip.py。既定）または旧形式の JSON（--json-format dir）で書き出す。` に替える。

#### CLI

| オプション | 変更 | 変更前の help | 変更後の help |
|---|---|---|---|
| `--json-dir` | help だけ | `Input HALPE 26 JSON: a directory of zip files, or a zip of an old JSON directory` | `Input HALPE 26 JSON: a directory of zip files, a directory of JSON files, or a zip of an old JSON directory` |
| `--out-dir` | help だけ | `Output directory for zip files (must differ from --json-dir). If omitted, derived as '<json-dir>_pink_id' (a trailing '.zip' of a zip file is removed).` | `Output directory (must differ from --json-dir). If omitted, derived as '<json-dir>_pink_id' (a trailing '.zip' of a zip file is removed).` |
| `--json-format` | 新規（`--out-dir` の直後に置く） | — | `default="zip"`、`choices=["zip", "dir"]`、help `Output format: zip (default; zip files in --out-dir) or dir (one JSON file per frame in --out-dir, as before feat-063)` |

help の文字列は、M4 版と同じく複数行に分けて書いてよい（連結後の文字列が上の表のとおりであること）。

#### 定数（追加）

M4 版の `TORSO_KEYPOINT_INDICES` の定義の直後（空行 1 行を挟む）に、次の 2 つを加える（`pose_zip.py` の `_OLD_JSON_RE`・`_ZIP_NAME_RE`・`_TMP_NAME_RE` と同じ名前の規則。`pose_zip.py` の非公開の名前を import しないため、本スクリプトに書く）:

```
# 出力先に残る別の形式の出力の判定 (feat-063 M4b)
OLD_JSON_NAME_RE = re.compile(r"^(.+)_(\d{6,})\.json$")
ZIP_NAME_RE = re.compile(r"^.+_\d{8}(?:-\d{8})?\.zip(?:\.tmp)?$")
```

#### 処理手順の変更（M4 版の `main` に対して）

0. **別の形式の出力の拒否**（M4 版の「上書き防止チェック」の `sys.exit(1)` の直後、`--vis-out-dir` の既定値の解決の前に加える。`requirements.md` FR-004 基準 8）:

   ```
   if os.path.isdir(args.out_dir):
       names = sorted(os.listdir(args.out_dir))
       if args.json_format == "zip":
           other = [n for n in names
                    if OLD_JSON_NAME_RE.fullmatch(n)
                    and os.path.isfile(os.path.join(args.out_dir, n))]
           what = "JSON frame files"
       else:
           other = [n for n in names if ZIP_NAME_RE.fullmatch(n)]
           what = "zip files"
       if other:
           print(f"ERROR: --out-dir already contains {what} of the other format "
                 f"(e.g. {other[0]}); use another --out-dir")
           sys.exit(1)
   ```

   入力・動画・確認動画をまだ開いていないので、何も書かずに終了する

1. **入力を開く**（M4 版の「入力を開く (M4)」のブロック）を次に替える:
   - `os.path.exists(args.json_dir)` が偽のときの処理は M4 版のまま
   - M4 版の `is_new = os.path.isdir(args.json_dir)` の行を削除する
   - `reader = PoseZipReader(args.json_dir)` の前に、次の 2 つを置く:

     ```
     bad_frames: set[int] = set()

     def on_bad_json(name: str, n: int) -> None:
         print(f"WARNING: Failed to parse {name[name.rfind('/') + 1:]}, treating as empty")
         bad_frames.add(n)
     ```

   - `reader = PoseZipReader(args.json_dir, on_bad_json=on_bad_json)` にする（例外を受けて `ERROR: Cannot read input ...` を表示し `sys.exit(1)` する処理は M4 版のまま。`requirements.md` FR-003 基準 4）
   - `reader` を開いた直後に `is_new = reader.format_kind == "new"` とする
   - 表示の `kind` を `{"new": "zip directory", "old_zip": "old-format zip", "old_dir": "old-format directory"}[reader.format_kind]` にする（`Input: ...` の行の書式は M4 版のまま）
2. **出力を開く**（M4 版の `with PoseZipWriter(args.out_dir, video_name, out_fps, overwrite=True) as store:` と次の行の `created = True`）を次に替える。`try:` の直後に置く:

   ```
   if args.json_format == "zip":
       out_cm = PoseZipWriter(args.out_dir, video_name, out_fps, overwrite=True)
   else:
       os.makedirs(args.out_dir, exist_ok=True)
       out_cm = contextlib.nullcontext(None)
   with out_cm as store:
       created = store is not None
       （以下、M4 版の with の中身。変更は下の 3・4 だけ）
   ```

   `created` は zip の出力のときだけ真になるので、M4 版の `except BaseException:` の後始末（本実行が書いた zip の削除）は zip の出力のときだけ行われる。`--json-format dir` で途中に終了した場合は、書いたファイルを残す（`requirements.md` FR-004 基準 5）
3. **経過時間の照合と設定**（M4 版の `if is_new:` から `content["elapsed_sec"] = elapsed_sec` まで）を次に替える:

   ```
   is_bad = frame_idx in bad_frames
   bad_frames.discard(frame_idx)
   if is_new and not is_bad:
       （M4 版の照合。食い違えば ERROR を表示して sys.exit(1)）
   else:
       content["elapsed_sec"] = elapsed_sec
   ```

   解析できないフレームは、新形式の入力でも照合せず、取得経過時間を設定する（`requirements.md` FR-005 基準 2）。読み出し器は、そのフレームのフレームレコードを `next(records, None)` で取り出す時点で `on_bad_json` を呼ぶので、照合の時点で `bad_frames` にフレーム番号が入っている。
   `bad_frames` の大きさ: 読み出し器の `iter_frames()` はフレーム番号の昇順に返し、ループは 1 回に 1 件だけ先に取り出す（`next_rec`）。取り出したフレームレコードは、そのフレーム番号のフレームを処理するときに `content` になり、上の `discard` で記録が消える。そのため `bad_frames` が同時に持つのは、処理中のフレームと先に取り出したフレームの 2 つまでで、解析できないフレームがいくつあっても増え続けない（`requirements.md` FR-005 基準 4）。動画のフレーム数以上のフレーム番号の記録は、ループを抜けた時点で 1 つ残りうるが、ループの後は使わない
4. **書き出し**（M4 版の `store.write(frame_idx, content["elapsed_sec"], content)`）を次に替える:

   ```
   if store is not None:
       store.write(frame_idx, content["elapsed_sec"], content)
   else:
       out_path = os.path.join(args.out_dir, f"{video_name}_{frame_idx:06d}.json")
       out_obj = {k: v for k, v in content.items() if k not in ("frame_idx", "elapsed_sec")}
       with open(out_path, "w") as f:
           json.dump(out_obj, f)
   ```

   `json.dump` の引数は改修前の `write_json_frame` と同じ（`ensure_ascii`・`separators` などを指定しない）。dict のキーの順は入力の JSON の順に付与キーが続く（読み出し器が旧形式の入力に加える `frame_idx`・`elapsed_sec` は末尾にあり、ここで除く）ので、改修前と同じバイト列になる（`requirements.md` FR-004 基準 2・3、3 節 D-4）

#### エラーハンドリング（追加・変更分）

| 誤り | 検出 | 動作 | 出力 |
|---|---|---|---|
| `--out-dir` に別の形式の出力がある | 手順 0 | `ERROR: --out-dir already contains ...` を表示、`sys.exit(1)` | 作らない（`--out-dir` の中を変えない） |
| 入力のディレクトリに新形式の zip とフレームファイルの両方がある、接頭辞が 2 種類以上、同じフレーム番号が 2 つ以上 | 手順 1（読み出し器の `ValueError`） | M4 版のまま `ERROR: Cannot read input ...`、`sys.exit(1)` | 作らない |
| 解析できないフレーム | 手順 1 の `on_bad_json` | 警告を表示し、人物のいないフレームとして続ける | 書く |
| `--json-format dir` で処理の途中の例外・経過時間の不一致 | 手順 2〜4 | M4 版と同じく終了する | 書いたファイルを残す |

#### 境界条件

- 旧形式のディレクトリで、動画のフレーム数以上のフレーム番号のフレームファイル: M4 版と同じく処理せず、出力に書かない
- 解析できないフレームが連続する、または全フレームが解析できない: それぞれ警告を表示し、人物のいないフレームとして出力に書く（`pink_id` = 1 のフレームはない）

### 4.3 確認スクリプト `{M4b}/verify_m4b.py`（FR-004 基準 3、FR-006 基準 1・3）

#### CLI

```
uv run python {M4b}/verify_m4b.py compare-dir --old-dir DIR --new-dir DIR [--old-vis MP4 --new-vis MP4] --summary OUT_JSON
```

サブコマンドは `compare-dir` の 1 つ（`argparse` の subparsers）。`--old-vis` と `--new-vis` は省略でき、片方だけを与えた場合は `parser.error` で終了する。

#### 確認

確認ごとに `PASS {ID} {内容}` または `FAIL {ID} {内容}: {理由}` を 1 行ずつ標準出力に書き、すべて合格なら最後に `ALL PASS` を書いて 0 を、1 つでも不合格なら `NOT ALL PASS` を書いて 2 を返す。`--summary` に `{"checks": {ID: {"passed": 真偽, "reason": 文字列または null}}, "info": {...}, "passed": 真偽}` を `indent=2` で書く。引数の誤り・ファイルを開けない場合は例外のまま終了する（実験用のスクリプト）。

| ID | 内容 |
|---|---|
| D1 | `--old-dir` と `--new-dir` の直下の名前の集合（`os.listdir`）が一致する。不合格の理由には、片方にしかない名前の数と、それぞれ名前順で最初の 1 つを書く |
| D2 | 両方にある名前のそれぞれについて、ファイルのバイト列が一致する（名前順に比べ、不合格の理由には最初に食い違った名前と食い違った件数を書く） |
| D3 | `--old-vis` と `--new-vis` を与えたときだけ行う。2 つのファイルの MD5（`hashlib.md5` で 1MB ずつ読む）が一致する |

`info` に `old_count`・`new_count`（名前の数）と、D3 を行ったときは 2 つの MD5 を記録する。

## 5. 実施手順

| フェーズ | 内容 | 実施者 |
|---|---|---|
| A | 4.1・4.2 のとおり改修し、6 節のテストを追加・書き換え、`{M4b}/verify_m4b.py` を作る。`uv run pytest tests/scripts -v` の全件合格を確認し、結果を `tests/results/feat-063_test_result.txt` に上書き保存する（6.3）。`verify_m4b.py` の動作確認として、スクラッチディレクトリに 3 ファイルのディレクトリ `a/` を作り、`cp -r a b` の後に `compare-dir --old-dir a --new-dir b --summary s.json` が終了コード 0 で `ALL PASS` を出すこと、`b/` の 1 ファイルの末尾に 1 バイト加えて再実行すると終了コード 2 で `FAIL D2` を出すこと、`b/` にファイルを 1 つ加えて再実行すると `FAIL D1` を出すことを確認する | 実装者（Sonnet サブエージェント） |
| B | **実データでの確認**（フェーズ A の後。利用者の承認は `requirements.md` / `design.md` の人レビューで得る）。リポジトリのルートで次を順に実行する。(1) `mkdir -p {R}/dir_out {R}/zip_out {R}/m6_dir`。(2) 確認 1: `uv run python scripts/postprocess_pink_id.py --video experiments/input/camSony1_L.mp4 --json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --out-dir {R}/dir_out/camSony1_L_json_pink_id --json-format dir --draw-start 0 --draw-end 2999 > {R}/run1.log 2>&1` の後、`uv run python {M4b}/verify_m4b.py compare-dir --old-dir {R4}/old/camSony1_L_json_pink_id --new-dir {R}/dir_out/camSony1_L_json_pink_id --old-vis {R4}/old/vis_pink_id_filter_camSony1_L.mp4 --new-vis {R}/dir_out/vis_pink_id_filter_camSony1_L.mp4 --summary {R}/check1.json`。(3) 確認 2: (2) の実行の `--out-dir` を `{R}/zip_out/camSony1_L_json_pink_id` に替え、`--json-format dir` を除き、ログを `{R}/run2.log` にして実行した後、`uv run python docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/verify_m4.py compare-old --video experiments/input/camSony1_L.mp4 --old-dir {R4}/old/camSony1_L_json_pink_id --new-dir {R}/zip_out/camSony1_L_json_pink_id --old-vis {R4}/old/vis_pink_id_filter_camSony1_L.mp4 --new-vis {R}/zip_out/vis_pink_id_filter_camSony1_L.mp4 --summary {R}/check2.json`。(4) 確認 3: `uv run python scripts/postprocess_pink_id.py --video {R6}/clip/camSony1_S_clip30.mp4 --json-dir {R6}/after_dir/camSony1_S_clip30_json --out-dir {R}/m6_dir/pink --json-format dir --no-visualize > {R}/run3.log 2>&1` の後、`uv run python {M4b}/verify_m4b.py compare-dir --old-dir {R6}/pink --new-dir {R}/m6_dir/pink --summary {R}/check3.json`。(5) 3 つの確認の標準出力を `{M4b}/check_result.txt` に `## 確認 1（旧形式のディレクトリ → dir）`・`## 確認 2（旧形式のディレクトリ → zip）`・`## 確認 3（M6 の旧形式の出力 → dir）` の見出しを付けて書く | Claude Code 本体 |
| C | 3 つの確認がすべて `ALL PASS` であることを案件の `README.md` に記録し、利用者の手動テスト（ステップ 7）に進む | Claude Code 本体 |

フェーズ B で `ALL PASS` にならない確認があれば、その場で直さずに中断し、原因を調べて報告する（`CLAUDE.md`「ロードマップの改訂（再計画）」）。本マイルストーンは数値の閾値で判定する項目を持たない（一致の確認だけ）ため、`experiment_log.md` は作らない。

## 6. テスト

### 6.1 読み出し器のテスト（`tests/scripts/test_pose_zip.py` に追加）

既存のヘルパー（`make_frame`・`write_frames`・`make_old_zip`・`frame_numbers`・フィクスチャ `std`）を使う。追加するヘルパー:

- `make_old_dir(d, names_and_frames)`: ディレクトリ `d` を作り（`mkdir(parents=True)`）、各 `(name, obj)` について `d / name` に `obj` が str ならそのまま、そうでなければ `json.dumps(obj)` を書く
- `break_new_entry(zip_path, entry_name)`: `zip_path` の全エントリを読み、`entry_name` の中身だけを `"{broken"` に替えて、同じ名前・`ZIP_DEFLATED` で `zip_path + ".new"` に書き、`os.replace` で `zip_path` に置き換える

| ID | 要求 | 入力 | 期待結果 |
|---|---|---|---|
| T32 | FR-001-2・5・6・8・9 | `make_old_dir(tmp_path / "x_json", [(f"x_{i:06d}.json", make_frame(i)) for i in range(12)] + [("readme.txt", "memo")])`、さらに `tmp_path / "x_json" / "sub"` を作り、その中に `x_000099.json`（中身 `json.dumps(make_frame(99))`）を書く | `PoseZipReader(str(tmp_path / "x_json"))` で T14 と同じ値（`iter_frames()`・`iter_frames_reverse()`・`get(0)`・`get(5)`・`get(11)`・`get(12) is None`・`iter_frames(3, 5)` のフレーム番号・`video_name == "x"`・`fps is None`・`first_frame == 0`・`last_frame == 11`）。加えて `format_kind == "old_dir"` |
| T33 | FR-001-9 | `std`、T14 と同じ旧形式の zip | `PoseZipReader(str(std)).format_kind == "new"`、旧形式の zip では `"old_zip"` |
| T34 | FR-001-3・7 | 次の 3 つのディレクトリ。(a) `make_old_dir(tmp_path / "a", [("x_000000.json", {}), ("y_000001.json", {})])`。(b) `make_old_dir(tmp_path / "b", [("x_000001.json", {}), ("x_0000001.json", {})])`。(c) `write_frames(tmp_path / "c", list(range(10)))` の後に `tmp_path / "c" / "v_000000.json"` に `"{}"` を書く | それぞれ `PoseZipReader` が `ValueError` を送出する |
| T35 | FR-002-2・3 | 3 つの形式で、フレーム 3 だけを解析できない中身 `"{broken"` にした入力。新形式: `write_frames(tmp_path / "n", list(range(6)))` の後に `break_new_entry(str(tmp_path / "n" / "v_00000000-00000005.zip"), "v_00000000/v_00000003.json")`。旧形式の zip: `make_old_zip(tmp_path / "o.zip", [(f"x_json/x_{i:06d}.json", "{broken" if i == 3 else make_frame(i)) for i in range(6)])`。旧形式のディレクトリ: `make_old_dir(tmp_path / "d", [(f"x_{i:06d}.json", "{broken" if i == 3 else make_frame(i)) for i in range(6)])`。それぞれ `calls = []`、`PoseZipReader(パス, on_bad_json=lambda name, n: calls.append((name, n)))` | 各形式で、`list(r.iter_frames())` のフレーム番号が `[0, 1, 2, 3, 4, 5]`、フレーム 3 のレコードが `{"version": 1.3, "people": [], "frame_idx": 3, "elapsed_sec": None}`、フレーム 4 のレコードの `people` が `make_frame(4)["people"]` と `==`。`calls` が `[(エントリ名, 3)]`（新形式 `"v_00000000/v_00000003.json"`、旧形式の zip `"x_json/x_000003.json"`、旧形式のディレクトリ `"x_000003.json"`）。続けて `r.get(3)` が同じ空のフレームレコードを返し、`calls` の長さが 2 になる |
| T36 | FR-002-1 | T35 と同じ 3 つの入力。`on_bad_json` を渡さずに開く | 各形式で `list(r.iter_frames())` が `ValueError` を送出する。`r.get(3)` も `ValueError` を送出する |

### 6.2 本スクリプトのテスト（`tests/scripts/test_postprocess_pink_id.py`）

既存のヘルパー（`env`・`make_new_input`・`make_old_input`・`frame_dict`・`run`・`zip_names`・`strip_added`・`read_out`・`base_args`・`DEFAULT_FRAMES`・`ADDED`）を使う。追加するヘルパー:

- `make_old_dir_input(tmp_path, frames=None, broken=())`: `{tmp}/cam01_json/` を作り、`frames`（省略時 `DEFAULT_FRAMES`）の各 `i` について `cam01_{i:06d}.json` に、`i` が `broken` にあれば `"{broken"`、なければ `json.dumps(frame_dict())` を書く
- `make_old_input` と `make_new_input` に引数 `broken=()` を加える（既存の呼び出しは変えない）。`make_old_input` は `broken` にある `i` のエントリの中身を `"{broken"` にする。`make_new_input` は書き終えた後、`broken` の各 `i` について 6.1 の `break_new_entry` と同じ処理（このファイルに同じ関数を定義する）で `{tmp}/in/cam01_zip/cam01_00000000-00000011.zip` のエントリ `cam01_00000000/cam01_{i:08d}.json` を `"{broken"` に替える（`DEFAULT_FRAMES` の最大は 11 なので zip は 1 個）
- `read_dir(d)`: `d` の直下の各ファイルについて `{名前: (中身の文字列, json.loads(中身))}` を返す

旧形式のディレクトリの出力の期待値: `DEFAULT_FRAMES` で処理したとき、出力のファイル名の集合は `{f"cam01_{i:06d}.json" for i in (0, 1, 2, 3, 5, 6, 7, 8, 9)}`。各ファイルの dict のトップレベルのキーは `["version", "people"]`（この順）、人物 A の `pink_id` が 1、人物 B が -1、各人物の `strip_added` が `frame_dict()` の同じ人物と `==`、中身の文字列が `json.dumps(json.loads(中身))` と `==`。

| ID | 要求 | 入力・引数 | 期待結果 |
|---|---|---|---|
| P7（書き換え） | FR-003-1・3 | M4 版の P7 と同じ入力（`{tmp}/oldjson/` に `cam01_{i:06d}.json`、i = 0〜9）と同じ引数 | 正常終了。出力の zip の名前が `{"cam01_00000000-00000009.zip"}`。出力の読み出し器で `video_name` が `"cam01"`、`fps` が `vfps`、`frame_idx` の列が 0〜9、各 `elapsed_sec` が `vel[frame_idx]` と `==`、人物 A の `pink_id` が 1。標準出力の `Input: ` の行に `old-format directory` を含む |
| P12 | FR-003-1、FR-004-2 | `make_old_dir_input(tmp_path)`。`--video {tmp}/cam01.mp4 --json-dir {tmp}/cam01_json --out-dir {tmp}/out/pink --json-format dir --no-visualize` | 正常終了。`{tmp}/out/pink` が上の「旧形式のディレクトリの出力の期待値」を満たす（ほかのファイルがない） |
| P13 | FR-004-2・6 | `make_new_input(tmp_path, vfps, vel)`。`base_args(tmp_path)` に `--json-format dir` | 正常終了。`{tmp}/out/pink` が上の期待値を満たす（`frame_idx`・`elapsed_sec` を含まない） |
| P14 | FR-005-1〜3、FR-002 | `pytest.mark.parametrize` で 3 つの入力の形式: 新形式（`make_new_input(..., broken=(2,))`、`--json-dir {tmp}/in/cam01_zip`）、旧形式の zip（`make_old_input(tmp_path, broken=(2,))`、`--json-dir {tmp}/cam01_json.zip`）、旧形式のディレクトリ（`make_old_dir_input(tmp_path, broken=(2,))`、`--json-dir {tmp}/cam01_json`）。いずれも `--out-dir {tmp}/out/pink --no-visualize` | 正常終了。標準出力に `WARNING: Failed to parse {名前}, treating as empty` の行が 1 つある（`{名前}` は新形式 `cam01_00000002.json`、旧形式 `cam01_000002.json`）。`Frames without json: 1` の行がある。出力のフレームレコードのうちフレーム 2 が `{"version": 1.3, "people": [], "frame_idx": 2, "elapsed_sec": vel[2]}` と `==`。フレーム 3 の人物 A の `pink_id` が 1。`frame_idx` の列が `[0, 1, 2, 3, 5, 6, 7, 8, 9]` |
| P15 | FR-003-2 | `make_old_dir_input(tmp_path)`。`--video {tmp}/cam01.mp4 --json-dir {tmp}/cam01_json --no-visualize` | `{tmp}/cam01_json_pink_id/cam01_00000000-00000009.zip` がある |
| P16 | FR-004-4 | `make_old_dir_input(tmp_path)`。事前に `{tmp}/out/pink/` に `cam01_000000.json`（中身 `"old"`）と `note.txt`（中身 `"memo"`）を作る。P12 と同じ引数 | 正常終了。`cam01_000000.json` の中身が上の期待値を満たす（`"old"` でない）。`note.txt` が残り中身が `"memo"` |
| P17 | FR-003-4 | `make_old_dir_input(tmp_path)` の後に `{tmp}/cam01_json/cam01_00000000-00000009.zip`（中身 `b"x"`）を作る。`--video {tmp}/cam01.mp4 --json-dir {tmp}/cam01_json --out-dir {tmp}/out/pink --no-visualize` | `SystemExit` の `code` が 1。標準出力に `ERROR: Cannot read input` で始まる行がある。`{tmp}/out/pink` がない |
| P18 | FR-004-5・6 | `make_new_input(tmp_path, vfps, vel, elapsed={7: vel[7] + 0.001})`。`base_args(tmp_path)` に `--json-format dir` | `SystemExit` の `code` が 1。標準出力に `ERROR: elapsed_sec mismatch at frame 7` で始まる行がある。`{tmp}/out/pink` の名前の集合が `{f"cam01_{i:06d}.json" for i in (0, 1, 2, 3, 5, 6)}` |
| P20 | FR-004-8 | `make_new_input(tmp_path, vfps, vel)`。`base_args(tmp_path)` で 1 回実行して正常終了した後、`{tmp}/out/pink` の名前とバイト列を記録し、`base_args(tmp_path)` に `--json-format dir` を加えて 2 回目を実行する | 2 回目で `SystemExit` の `code` が 1。標準出力に `ERROR: --out-dir already contains zip files` で始まる行がある。`{tmp}/out/pink` の名前とバイト列が 1 回目の後と同じ |
| P21 | FR-004-8 | P20 の 1 回目に `--json-format dir`、2 回目に `--json-format` なし（既定の zip） | 2 回目で `SystemExit` の `code` が 1。標準出力に `ERROR: --out-dir already contains JSON frame files` で始まる行がある。`{tmp}/out/pink` の名前とバイト列が 1 回目の後と同じ |
| P19 | FR-004-7 | `run(monkeypatch, "--help")`（標準出力は `capsys` で読む） | `SystemExit` の `code` が 0。標準出力に `--json-format {zip,dir}` を含む |

M4 版の P1〜P6・P8〜P11 は変更しない（`--json-format` を省略した zip の出力で M4 版と同じ動作であることを確認する。`requirements.md` FR-004 基準 1）。

### 6.3 実行と結果の保存

```
uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1
```

終了コード 0、集計行が `60 passed` で `failed`・`error`・`skipped` を含まないことを確認する。内訳: M4 版の 43 件（P7 は書き換えで件数を変えない）、T32〜T36 の 5 件、本スクリプトの追加 12 件（P12・P13・P15〜P21 の 9 件と、P14 の parametrize の 3 件）。43 + 5 + 12 = 60。

## 7. ログ・デバッグ設計

- 本スクリプトは M4 版と同じく `print` だけを使う。追加する表示は `WARNING: Failed to parse {名前}, treating as empty`（改修前と同じ文言）と、`Input: ` の行の `old-format directory` だけ
- 実データでの確認の標準出力は `{R}/run1.log`〜`run3.log` に残す

## 8. 設計判断の記録（ADR）

| # | 判断 | 採用案 | 却下案と理由 |
|---|---|---|---|
| ADR-1 | 旧形式のディレクトリを読む場所 | 共通モジュールの読み出し器に加える | 本スクリプトに旧形式のディレクトリの読み込みを別に書く: 読み込みの処理が 2 本になり、M5 でも同じものが要る |
| ADR-2 | ディレクトリの形式の判定 | 直下の名前で判定し、新形式の zip とフレームファイルの両方があればエラー | 新形式の zip を優先する: 取り違えた入力を黙って読む |
| ADR-3 | 解析できないフレームの知らせ方 | 読み出し器に関数を渡し、空のフレームレコードを返す。渡さなければ M3c のまま例外 | 読み出し器が警告を表示する: 表示の文言は利用側（改修前の本スクリプトと `visualize_patient_video.py` で文言が違う）が決めるべき。読み出し器が例外を送出して利用側が受ける: `iter_frames` の途中で例外が出るとイテレータが終わり、後のフレームを読めない |
| ADR-4 | 新形式の入力の解析できないフレームの経過時間 | 照合せず、取得経過時間を設定する | 照合してエラーにする: 入力に値がなく、照合できない |
| ADR-5 | `--json-format dir` の途中終了で書いたファイル | 残す（改修前と同じ） | 削除する: 改修前に同じ名前で既にあったファイルを上書きした後では元に戻せず、残す改修前の動作と違う |
| ADR-6 | `--json-format dir` の出力の作り方 | 本スクリプトで `json.dump` する | 共通モジュールに旧形式の書き出し器を加える: 書くのは本スクリプトの 1 か所で、改修前の `write_json_frame` と同じ 3 行で足りる |
| ADR-7 | 出力先に別の形式の出力が残る場合 | 書く前にエラーで止める | 別の形式の出力を削除してから書く: 利用者の出力を黙って消す。そのまま書く: 2 つの形式が混ざり、読み出し器が拒否して後段で読めない |

## 9. 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-11 | 初版 |
| 2026-12-11 | codex-56 の指摘を反映（人レビュー前）: 別の形式の出力の拒否（定数・手順 0・P20・P21・ADR-7）、`bad_frames` の記録の消去と大きさの説明（手順 3）。テストの件数を 60 に更新 |
