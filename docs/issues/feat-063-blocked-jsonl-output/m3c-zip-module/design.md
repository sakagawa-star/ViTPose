# feat-063 M3c 機能設計書: zip の形式の共通読み書きモジュール

用語は `requirements.md` 2 節の定義に従う。

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 3.1 ファイル形式、4.1 `PoseZipWriter` |
| FR-002 | 4.2 `iter_frames` |
| FR-003 | 4.2 `iter_frames_reverse` |
| FR-004 | 4.2 `get` |
| FR-005 | 4.2 プロパティ |
| FR-006 | 3.1 ファイル形式、7 テスト T13 |
| FR-007 | 4.3 旧形式の zip の読み出し、7.4 実データでの確認 |
| FR-008 | 4.1 入力検査 |
| FR-009 | 4.2・4.3 の入力検査 |
| FR-010 | 2.1、7.3 |

## 2. システム構成

### 2.1 作成・変更・削除するファイル

| パス | 種別 | 内容 |
|---|---|---|
| `scripts/pose_zip.py` | 新規 | 読み書きモジュール（本書 3〜6 節） |
| `tests/scripts/test_pose_zip.py` | 新規 | 自動テスト（本書 7.2） |
| `scripts/pose_store.py` | 削除 | FR-010 |
| `scripts/convert_json_to_pose_store.py` | 削除 | FR-010 |
| `tests/scripts/test_pose_store.py` | 削除 | FR-010 |
| `tests/scripts/test_convert_json_to_pose_store.py` | 削除 | FR-010 |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果（7.3） |
| `docs/issues/feat-063-blocked-jsonl-output/m3c-zip-module/prod_check.txt` | 新規 | 実データでの確認の出力（7.4） |

上記以外のファイルは変更しない。`tests/scripts/pytest.ini` は M1 で `pythonpath = ../../scripts` を設定済みのため変更しない。中止したマイルストーンのフォルダの確認スクリプト（削除するモジュールを import するもの）は変更しない（`requirements.md` 8 節）。

### 2.2 依存関係

- `scripts/pose_zip.py` は Python 標準ライブラリ（`bisect`・`json`・`os`・`re`・`zipfile`・`typing`）だけを import する。本リポジトリのほかのモジュールを import しない
- `tests/scripts/test_pose_zip.py` は `pose_zip` と標準ライブラリ（`gc`・`json`・`os`・`shutil`・`subprocess`・`weakref`・`zipfile`）・pytest を import する

## 3. 技術スタック

- Python 3.10.16（uv 仮想環境）、標準ライブラリのみ
- テスト: pytest 9.2.0（M1-1 で導入済み）。FR-006 のテストは `/usr/bin/unzip` を使う

### 3.1 ファイル形式

動画名を `{v}`、zip の最初・最後のフレーム番号を `{a}`・`{b}`、フレーム番号を `{f}` とする。数値は 8 桁のゼロ詰め（`f"{n:08d}"`）。

| もの | 名前 |
|---|---|
| 新形式の zip（出力ディレクトリの直下） | `{v}_{a}-{b}.zip` |
| 書き込み中の zip（出力ディレクトリの直下） | `{v}_{a}.zip.tmp` |
| zip の中のディレクトリ | `{v}_{a}/`（ディレクトリのエントリは作らない。エントリ名の接頭辞としてだけ現れる） |
| `header.json` のエントリ | `{v}_{a}/header.json` |
| フレームのエントリ | `{v}_{a}/{v}_{f}.json` |

- フレーム番号 `f` の zip の区分は `f // frames_per_zip`（区切りフレーム数）で決まる。同じ区分のフレームを同じ zip に入れる。`{a}` はその zip に実際に書いた最初のフレーム番号、`{b}` は最後のフレーム番号（フレーム番号が飛んでいれば、区分の端と一致しないことがある）
- 各エントリは `ZIP_DEFLATED`、圧縮レベル 6 で圧縮する
- 直列化は `json.dumps(obj, separators=(",", ":"))`（それ以外は既定値）。文字コードは UTF-8（既定の `ensure_ascii=True` のため実際は ASCII）
- フレームのエントリの中身はフレームレコード: フレーム辞書のキーをそのままの順で持ち、`frame_idx` と `elapsed_sec` を持たなければ末尾にこの順で加えたもの
- `header.json` の中身（このキーと入れ子だけを、この順で書く）:

```json
{"video": {"name": "{v}", "fps": 公称 fps または null}, "zip": {"first_frame": a, "last_frame": b}}
```

名前の照合に使う正規表現（モジュール定数）:

| 定数 | 正規表現 | 用途 |
|---|---|---|
| `_ZIP_NAME_RE` | `^(?P<video>.+)_(?P<first>\d{8})-(?P<last>\d{8})\.zip$` | 新形式の zip のファイル名 |
| `_TMP_NAME_RE` | `^(?P<video>.+)_(?P<first>\d{8})\.zip\.tmp$` | 書き込み中の zip のファイル名 |
| `_OLD_JSON_RE` | `^(?P<prefix>.+)_(?P<frame>\d{6,})\.json$` | 旧形式の JSON のファイル名（エントリ名の最後の `/` より後） |

すべて `fullmatch` で使う。

## 4. 各機能の詳細設計

モジュール定数: `DEFAULT_FRAMES_PER_ZIP: int = 36000`、`COMPRESS_LEVEL: int = 6`、`HEADER_NAME: str = "header.json"`、`MAX_FRAME_IDX: int = 99_999_999`

モジュール内の補助関数（テストで差し替えるため、zip を開く処理と名前の変更はすべてこれらを通す）:

```python
def _open_zipfile(path: str, mode: str = "r") -> zipfile.ZipFile:
    return zipfile.ZipFile(path, mode)

def _replace(src: str, dst: str) -> None:
    os.replace(src, dst)
```

### 4.1 `PoseZipWriter`（FR-001・FR-008）

#### インターフェース

```python
class PoseZipWriter:
    def __init__(self, out_dir: str, video: str, fps: float | None,
                 frames_per_zip: int = DEFAULT_FRAMES_PER_ZIP,
                 overwrite: bool = False) -> None: ...
    def write(self, frame_idx: int, elapsed_sec: float | None, frame: dict) -> None: ...
    def close(self) -> None: ...
    def __enter__(self) -> "PoseZipWriter": ...
    def __exit__(self, exc_type, exc, tb) -> None: ...
```

#### 処理手順

`__init__`:

1. 入力検査（下表の `__init__` の行）を行う
2. `os.makedirs(out_dir, exist_ok=True)`
3. `out_dir` の直下の名前（`os.listdir`）のうち、`_ZIP_NAME_RE` または `_TMP_NAME_RE` に当たり、`video` グループが `video` と等しいものを「既存の出力」として名前の昇順に集める
4. 既存の出力があり `overwrite` が偽なら `FileExistsError(f"output already exists: {path}")`（`path` は昇順で最初のもののフルパス）。`overwrite` が真なら既存の出力をすべて `os.remove` で削除する（ほかの名前は削除しない）
5. 内部状態: 開いている zip `None`、その区分・最初と最後のフレーム番号・書き込み中のパス、直前のフレーム番号 `last_frame_idx = None`、`closed = False`

`write(frame_idx, elapsed_sec, frame)`:

1. 入力検査（下表の `write` の行）を行う
2. `key = frame_idx // frames_per_zip`。開いている zip があり、その区分が `key` と異なれば、その zip を仕上げる（下記「zip の仕上げ」）
3. 開いている zip がなければ、新しく開く: 最初のフレーム番号 `a = frame_idx`、書き込み中のパス `{out_dir}/{v}_{a:08d}.zip.tmp` を `_open_zipfile(path, "w")` で開き、区分 `key` を記録する
4. フレームレコードを作り（3.1）、エントリ `{v}_{a:08d}/{v}_{frame_idx:08d}.json` として `zf.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=COMPRESS_LEVEL)` で書く
5. その zip の最後のフレーム番号と `last_frame_idx` を `frame_idx` にする

zip の仕上げ:

1. `header.json` の dict を作り（3.1）、エントリ `{v}_{a:08d}/header.json` として手順 4 と同じ方法で書く
2. zip を閉じる（`zf.close()`）
3. `_replace(書き込み中のパス, f"{out_dir}/{v}_{a:08d}-{b:08d}.zip")`
4. 開いている zip を `None` にする

`close()`:

1. `closed` が真なら何もしない
2. 開いている zip があれば仕上げる
3. `closed = True`

`__exit__(exc_type, exc, tb)`:

- `exc_type` が `None` なら `close()` を呼ぶ
- そうでなければ、開いている zip を仕上げずに閉じる（`zf.close()`。ここで出た例外は無視する）。書き込み中の zip（`.zip.tmp`）はそのまま残す。`closed = True` とする。元の例外は抑止しない（`None` を返す）

I/O エラー（`write` の手順 2〜4・`close` の手順 2 で `OSError` が送出された場合）:

1. 開いている zip があれば閉じる（`zf.close()`。ここで出た例外は無視する）。書き込み中の zip は残す
2. `closed = True` とし、元の `OSError` をそのまま送出する

#### 入力検査

| 検査 | 時点 | 条件 | 例外とメッセージ |
|---|---|---|---|
| 動画名 | `__init__` | `video` が str でない、空文字列、または `/` を含む | `ValueError(f"video must be a non-empty string without '/': {video!r}")` |
| 区切りフレーム数 | `__init__` | `frames_per_zip` が int でない（bool も拒否）、または 1 未満 | `ValueError(f"frames_per_zip must be an integer >= 1: {frames_per_zip!r}")` |
| 既存の出力 | `__init__` | 上記手順 4 | `FileExistsError` |
| 閉じた後の書き込み | `write` | `closed` が真（I/O エラーの後を含む） | `ValueError("writer is closed")` |
| フレーム番号の型と範囲 | `write` | `frame_idx` が int でない（bool も拒否）、0 未満、または `MAX_FRAME_IDX` を超える | `ValueError(f"frame_idx must be an integer in [0, 99999999]: {frame_idx!r}")` |
| フレーム番号の順序 | `write` | `last_frame_idx` が None でなく、`frame_idx <= last_frame_idx` | `ValueError(f"frame_idx must be strictly increasing: {frame_idx} after {last_frame_idx}")` |
| フレーム辞書の型 | `write` | `frame` が dict でない | `TypeError(f"frame must be a dict: {type(frame).__name__}")` |
| 既存キーの不一致 | `write` | `frame` が `frame_idx` を持ち値が引数と異なる、または `elapsed_sec` を持ち値が引数と異なる | `ValueError(f"frame has conflicting {key}: {frame[key]!r} != {value!r}")` |

`fps` と `elapsed_sec` の型は検査しない（与えられた値をそのまま書く）。

### 4.2 `PoseZipReader`（FR-002〜FR-005・FR-009）

#### インターフェース

```python
class PoseZipReader:
    def __init__(self, path: str) -> None: ...
    @property
    def video_name(self) -> str: ...
    @property
    def fps(self) -> float | None: ...
    @property
    def first_frame(self) -> int: ...
    @property
    def last_frame(self) -> int: ...
    def iter_frames(self, start: int | None = None,
                    end: int | None = None) -> Iterator[dict]: ...
    def iter_frames_reverse(self, start: int | None = None,
                            end: int | None = None) -> Iterator[dict]: ...
    def get(self, frame_idx: int) -> dict | None: ...
    def close(self) -> None: ...
    def __enter__(self) -> "PoseZipReader": ...
    def __exit__(self, exc_type, exc, tb) -> None: ...  # close() を呼ぶ
```

#### 内部の構造

読み出し器は、読む対象を「部分」のリストとして持つ。新形式では部分 = 新形式の zip 1 個、旧形式では部分 = 旧形式の zip 全体の 1 個。

- 部分ごとに持つもの（部分の一覧。全部分を初期化で作り、閉じるまで持つ）: zip のパス、最初・最後のフレーム番号。これ以外の部分ごとの情報（`ZipFile`・フレームの一覧）はキャッシュの 1 個分だけ持ち、部分の一覧に保存しない（`requirements.md` 5 節のメモリ）
- 開いている部分のキャッシュ（1 個だけ）: 部分の番号、開いた `ZipFile`、その部分のフレームの一覧（`(フレーム番号, エントリ名)` のフレーム番号昇順のリスト）
- メソッド `_open_part(i: int) -> tuple[zipfile.ZipFile, list[tuple[int, str]]]`: キャッシュの部分の番号が `i` ならキャッシュを返す。異なれば、キャッシュの `ZipFile` を閉じ、キャッシュの `ZipFile` とフレームの一覧への参照を `None` にして手放してから部分 `i` を開き（新形式は 4.2「新形式の部分を開く」、旧形式は 4.3）、キャッシュを置き換えて返す（`ZipFile.close()` は目次 `filelist`・`NameToInfo` を解放しないため、閉じた `ZipFile` への参照を読み出し器のどこにも残さない）
- メソッド `_read_frame(i: int, name: str, n: int) -> dict`: `_open_part(i)` で `ZipFile` を得て、エントリ `name` を読み、下記「1 フレームの読み方」で dict にして返す（`n` はエントリ名のフレーム番号。旧形式の補完に使う）。`ZipFile` への参照はこのメソッドの中だけで持つ

#### `__init__`

1. `path` が存在しなければ `FileNotFoundError(path)`
2. `path` がディレクトリなら新形式（下記）、そうでなければ旧形式（4.3）として初期化する

新形式の初期化:

1. `os.listdir(path)` の名前のうち `_TMP_NAME_RE` に当たるものがあれば `ValueError(f"incomplete output (temporary zip exists): {name}")`（名前の昇順で最初のもの）
2. `_ZIP_NAME_RE` に当たる名前を集める（当たらない名前は無視する）。1 個もなければ `ValueError(f"no zip files in: {path}")`
3. `video` グループが 2 種類以上なら `ValueError(f"multiple video names in: {path}")`
4. `first` の昇順に並べ、各部分の最初・最後のフレーム番号を名前から取る。ある部分の `first > last`、または前の部分の `last` 以上の `first` でない（`first <= 前の last`）場合は `ValueError(f"overlapping or invalid frame ranges: {name1}, {name2}")`（`first > last` のときは `name1` と `name2` に同じ名前を入れる）
5. 動画名は名前の `video` グループ。部分 0 を `_open_part(0)` で開き、その `header.json` の `video.fps` を公称 fps とする

新形式の部分を開く（部分 `i`、名前の最初のフレーム番号 `a`、最後 `b`）:

1. `_open_zipfile(path_i)` で開く
2. エントリ `{v}_{a:08d}/header.json` を読み、`json.loads` する。エントリがない、JSON として読めない、`video.name != v`、`zip.first_frame != a`、`zip.last_frame != b`、または（部分 0 以外で）`video.fps` が部分 0 の公称 fps と異なる場合は、zip を閉じて `ValueError(f"header does not match zip: {name}")`
3. フレームの一覧: `namelist()` のうち、`{v}_{a:08d}/` で始まり、残りが `{v}_` + 8 桁の数字 + `.json` に完全一致するエントリを、`(int(数字), エントリ名)` のフレーム番号昇順のリストにする（それ以外のエントリは無視する）

#### 範囲の指定と読み出し（新形式・旧形式で共通）

- `start` が None なら下限なし、`end` が None なら上限なし。両端を含む。`start > end`（両方 None でないとき）は 1 件も返さない
- 対象の部分は、部分の `last >= start` かつ `first <= end` のもの

`iter_frames(start, end)`: 対象の部分を昇順にたどり、部分ごとに `_open_part(i)` でフレームの一覧を得て、範囲内のフレームを一覧の順に読んで返す。1 フレームは `_read_frame(i, name, n)` で読む。イテレータ（ジェネレータ）のローカル変数に `ZipFile` を置かない（イテレータの途中で `get` やほかのイテレータが別の部分を開いても、閉じた `ZipFile` を使わず、閉じた `ZipFile` の目次をイテレータが持ち続けないため）。部分のフレームの一覧は、`_open_part(i)` の戻り値の 2 番目だけを受け取り、1 番目（`ZipFile`）は受け取った直後に捨てる（ローカル変数に残さない）。イテレータが持つフレームの一覧は、いまたどっている部分の 1 個分だけとし、次の部分に移るときは前の部分の一覧への参照を手放してから次の部分を開く（`requirements.md` 5 節のメモリ）。

`iter_frames_reverse(start, end)`: 対象の部分を降順にたどり、各部分のフレームの一覧を逆順に読む。それ以外は `iter_frames` と同じ。

`get(frame_idx)`: 部分の `first` の昇順リストを `bisect.bisect_right` で探し、`first <= frame_idx <= last` の部分を特定する。なければ `None`。あれば `_open_part(i)` で開き、新形式ではエントリ名 `{v}_{a:08d}/{v}_{frame_idx:08d}.json` を、旧形式ではフレームの一覧からフレーム番号が一致するエントリ名（`bisect` で探す）を求め、`ZipFile.getinfo` で存在を確かめる（`KeyError` なら `None`）。存在すれば読んで返す。`frame_idx` が int でない場合は `None` を返す

1 フレームの読み方: `zf.read(name)` を `json.loads` する。`json.JSONDecodeError` または `UnicodeDecodeError` のときは `ValueError(f"cannot parse json: {name}")`。読んだ値が dict でなければ `ValueError(f"frame is not a json object: {name}")`。旧形式では 4.3 の補完を行う。

プロパティ: `video_name`・`fps` は初期化で決めた値。`first_frame` は部分 0 の最初のフレーム番号、`last_frame` は最後の部分の最後のフレーム番号。

`close()`: キャッシュの `ZipFile` を閉じ、閉じた状態にする。2 回目以降の呼び出しは何もしない。閉じた後に `iter_frames`・`iter_frames_reverse`・`get` を呼ぶと `ValueError("reader is closed")`（イテレータは最初の要素を返す前、または次の要素を読む前に検査する）。プロパティは閉じた後も初期化で決めた値を返す。

### 4.3 旧形式の zip の読み出し（FR-007・FR-009）

初期化:

1. `_open_zipfile(path)` で開く。`zipfile.BadZipFile` のときは `ValueError(f"cannot open zip: {path}")`
2. ディレクトリでないエントリのうち、最後の `/` より後が `header.json` のものがあれば、zip を閉じて `ValueError(f"new-format zip; pass the output directory instead: {path}")`
3. ディレクトリでないエントリ（`info.is_dir()` が偽）の最後の `/` より後を `_OLD_JSON_RE` で照合し、当たるものを `(フレーム番号, エントリ名, ディレクトリ部分, 接頭辞)` として集める（当たらないものは無視する）
4. 次の場合は zip を閉じて `ValueError` を送出する（判定はこの順）:
   - 1 個もない: `f"no json frames in zip: {path}"`
   - ディレクトリ部分（エントリ名の最後の `/` までを含む文字列。直下なら空文字列）が 2 種類以上: `f"json files are in multiple directories in zip: {path}"`
   - 接頭辞が 2 種類以上: `f"multiple prefixes in zip: {path}"`
   - 同じフレーム番号が 2 回以上: `f"duplicate frame number {n} in zip: {path}"`
5. 部分を 1 個（最初・最後のフレーム番号はフレーム番号の最小・最大）とし、開いた `ZipFile` とフレームの一覧（フレーム番号昇順）をキャッシュに入れる。動画名は接頭辞、公称 fps は `None`

旧形式のフレームの補完（1 フレームを読んだ後。`n` はエントリ名のフレーム番号）:

- `frame_idx` のキーがなければ末尾に `n` を加える。あって値が `n` と異なれば `ValueError(f"frame_idx does not match entry name: {name}")`
- `elapsed_sec` のキーがなければ末尾に `None` を加える。あればそのまま

## 5. 境界条件

| 条件 | 振る舞い |
|---|---|
| 1 フレームも書かずに `close` | zip を作らない（出力ディレクトリは作られたまま残る）。その出力ディレクトリを読み出し器に渡すと FR-009 基準 2 の `ValueError` |
| フレーム数が区切りフレーム数の倍数 | 最後の zip も満杯で閉じる。空の zip は作らない |
| 区切りフレーム数 1 | 1 フレーム 1 zip |
| フレーム番号が飛ぶ | そのまま書く。区分の中の最初・最後の実際のフレーム番号で名前を付ける。`get` で欠番は `None` |
| 1 つの区分が丸ごと欠ける（例: 区切り 10 で 0〜9 と 25〜29） | その区分の zip を作らない（`v_00000000-00000009.zip` と `v_00000025-00000029.zip`） |
| 処理が途中で止まる（プロセスの強制終了） | 閉じ終えた zip は残り、書き込み中の zip（`.zip.tmp`）が残る。読み出し器は FR-009 基準 1 で拒否する |
| `with` の中で例外 | 4.1 `__exit__` のとおり、書き込み中の zip を残して例外を伝える |
| ディスク容量不足 | `OSError` をそのまま送出する（4.1 の I/O エラー） |
| 出力ディレクトリにほかの動画の新形式の zip がある | 書き出しは妨げない。読み出しは FR-009 基準 3 で拒否する |

## 6. ログ・デバッグ設計

ログを出さない（異常はすべて例外で伝える）。

## 7. テスト

### 7.1 共通

各テストは pytest の `tmp_path` に出力する。補助関数:

- `make_frame(i: int) -> dict`: `{"version": 1.3, "people": [{"person_id": [-1], "pose_keypoints_2d": [float(i), float(i) + 0.5, 0.9], "bbox": [1.0, 2.0, 3.0, 4.0]}]}` を返す（`i` が 3 の倍数のときは `"people": []`）
- `expected(i: int, fps_known: bool = True) -> dict`: `{**make_frame(i), "frame_idx": i, "elapsed_sec": i / 30.0 if fps_known else None}`
- `write_frames(out_dir, frames: list[int], frames_per_zip=10, video="v", fps=30.0, elapsed=True)`: `PoseZipWriter` を `with` で使い、各 `i` を `write(i, i / 30.0 if elapsed else None, make_frame(i))` で書く
- `make_old_zip(path, names_and_frames: list[tuple[str, dict]], dir_entries: list[str] = [])`: `zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED)` に、`dir_entries` の各名前を `zf.writestr(zipfile.ZipInfo(name), "")` で、各 `(name, obj)` を `zf.writestr(name, json.dumps(obj))` で書く（`obj` が str ならそのまま書く）

「標準の出力」とは `write_frames(tmp_path / "out", list(range(25)))` で書いた出力を指す。

### 7.2 テストケース（`tests/scripts/test_pose_zip.py`）

| ID | 要求 | 内容 | 期待結果 |
|---|---|---|---|
| T1 | FR-001-1,2 | 標準の出力の `os.listdir` と、各 zip の `namelist()` | ファイルは `v_00000000-00000009.zip`・`v_00000010-00000019.zip`・`v_00000020-00000024.zip` の 3 つだけ。各 zip の `namelist()` の集合が `{f"v_{a:08d}/header.json"} ∪ {f"v_{a:08d}/v_{i:08d}.json" for i in 区分のフレーム}`（`a` は 0・10・20） |
| T2 | FR-001-3 | 標準の出力の各 zip の `header.json` を `zipfile` で読んで `json.loads` | `{"video": {"name": "v", "fps": 30.0}, "zip": {"first_frame": a, "last_frame": b}}` と `==`（(a, b) は (0, 9)・(10, 19)・(20, 24)） |
| T3 | FR-001-4 | `write_frames(out, list(range(10)) + list(range(13, 25)))` | ファイルは `v_00000000-00000009.zip`・`v_00000013-00000019.zip`・`v_00000020-00000024.zip`。2 個目の `namelist()` がすべて `v_00000013/` で始まる |
| T4 | FR-001-5 | `write_frames(out, list(range(5)), fps=None, elapsed=False)` の zip の `header.json` とフレーム 3 のエントリを `zipfile` で読む | `header.json` の `video.fps` が `None`。エントリのテキストに `"elapsed_sec":null` を含み、`json.loads` の結果が `expected(3, fps_known=False)` と `==` |
| T5 | FR-001-6 | 標準の出力の全 zip の `infolist()` | 全エントリの `compress_type == zipfile.ZIP_DEFLATED` |
| T6 | FR-001-7 | `write_frames(out, [])` | `out` が存在し、`os.listdir(out) == []` |
| T7 | FR-002-1 | 標準の出力を `PoseZipReader(out)` で開き `list(iter_frames())` | `[expected(i) for i in range(25)]` と `==` |
| T8 | FR-002-2 | 標準の出力で `iter_frames(8, 21)`・`iter_frames(20, None)`・`iter_frames(None, 3)`・`iter_frames(5, 4)` のフレーム番号 | それぞれ 8〜21・20〜24・0〜3・空 |
| T9 | FR-003-1,2 | 標準の出力で `list(iter_frames_reverse())` と `iter_frames_reverse(8, 21)` のフレーム番号 | 前者が T7 の期待値の逆順と `==`。後者が 21〜8 の降順 |
| T10 | FR-004-1 | 標準の出力で `get` を 0・9・10・15・19・20・24 で呼ぶ | それぞれ `expected(i)` と `==` |
| T11 | FR-004-2 | T3 の出力で `get` を 10・11・12・25・100・-1 で呼び、`get(13)` も呼ぶ | 前者はすべて `None`。`get(13) == expected(13)` |
| T12 | FR-005-1,2 | 標準の出力の `video_name`・`fps`・`first_frame`・`last_frame`。T4 の出力の `fps` | `"v"`・`30.0`・`0`・`24`。T4 は `None` |
| T13 | FR-006-1,2 | 標準の出力に対し `subprocess.run(["unzip", "-p", str(out / "v_00000010-00000019.zip"), name], capture_output=True, check=True)` を、`name` = `v_00000010/v_00000015.json` と `v_00000010/header.json` で実行 | 前者の標準出力を `json.loads` したものが `expected(15)` と `==`。後者が T2 の 2 個目の期待値と `==` |
| T14 | FR-007-1,2,3 | `make_old_zip(tmp_path / "old.zip", [(f"x_json/x_{i:06d}.json", make_frame(i)) for i in range(12)] + [("x_json/readme.txt", "memo")], dir_entries=["x_json/"])` を `PoseZipReader` で開く | `list(iter_frames())` が `[{**make_frame(i), "frame_idx": i, "elapsed_sec": None} for i in range(12)]` と `==`。`iter_frames_reverse()` がその逆順。`get(0)`・`get(5)`・`get(11)` が対応する要素と `==`、`get(12)` が `None`。`iter_frames(3, 5)` のフレーム番号が 3〜5。`video_name == "x"`、`fps is None`、`first_frame == 0`、`last_frame == 11` |
| T15 | FR-007-4 | `make_old_zip` で `x_json/x_999999.json` と `x_json/x_1000000.json` を持つ zip | `iter_frames()` のフレーム番号が `[999999, 1000000]` |
| T16 | FR-008-1 | 書き出し器でフレーム 5 の後に 5、別の書き出し器で 5 の後に 3 を `write` | どちらも `ValueError` |
| T17 | FR-008-2 | (a) 標準の出力の後、同じ `out` に `PoseZipWriter(out, "v", 30.0)` を作る。(b) `out` に空ファイル `v_00000030.zip.tmp` だけを置いた別ディレクトリで同じく作る。(c) 標準の出力の `out` に空ファイル `w_00000000-00000009.zip` と `notes.txt` を足し、`PoseZipWriter(out, "v", 30.0, overwrite=True)` を作って直後に `close()` | (a)(b) は `FileExistsError`。(c) は例外なしで、`os.listdir(out)` が `["notes.txt", "w_00000000-00000009.zip"]`（ソート後） |
| T18 | FR-008-3 | `frames_per_zip=0` と `frames_per_zip=True` で作る | どちらも `ValueError` |
| T19 | FR-008-4 | `write(5, 1.0, {"version": 1.3, "people": [], "frame_idx": 4})` と `write(5, 1.0, {"version": 1.3, "people": [], "elapsed_sec": 2.0})` | どちらも `ValueError` |
| T20 | FR-008-5 | 動画名 `""` と `"a/b"` で作る | どちらも `ValueError` |
| T21 | FR-008-6 | `write(-1, ...)` と `write(100_000_000, ...)` | どちらも `ValueError` |
| T22 | FR-009-1 | `with PoseZipWriter(out, "v", 30.0, frames_per_zip=10) as w:` の中で 0〜14 を書いた後に `RuntimeError` を送出し、`pytest.raises(RuntimeError)` で受ける。その後 `PoseZipReader(out)` | `os.listdir(out)` のソートが `["v_00000000-00000009.zip", "v_00000010.zip.tmp"]`。読み出し器が `ValueError` |
| T23 | FR-009-2 | T6 の出力（空のディレクトリ）を `PoseZipReader` で開く | `ValueError` |
| T24 | FR-009-3 | (a) 同じ `out` に動画名 `v` と `w` で 0〜9 を書く（`w` は別の書き出し器）。(b) `write_frames(d1, list(range(10)))` と `write_frames(d2, list(range(5, 15)), frames_per_zip=100)` の zip を 1 つのディレクトリ `d3` に `shutil.copy` で集める | どちらの読み出し器も `ValueError` |
| T25 | FR-009-4 | 標準の出力の `v_00000000-00000009.zip`（ファイル）を `PoseZipReader` で開く | `ValueError` |
| T26 | FR-009-5 | `make_old_zip` で次の 4 つを作り、それぞれ開く: (a) `a/x_000000.json` と `b/x_000001.json`、(b) `x_json/x_000000.json` と `x_json/y_000001.json`、(c) `x_json/x_000001.json` と `x_json/x_0000001.json`、(d) `x_json/readme.txt` だけ | すべて `ValueError` |
| T27 | FR-009-6 | 存在しないパスを `PoseZipReader` で開く | `FileNotFoundError` |
| T28 | `requirements.md` 5 節（メモリ。生きている `ZipFile` が 1 個以下であること） | `monkeypatch.setattr(pose_zip, "_open_zipfile", f)`。`f` は、開く前に `gc.collect()` を実行し、「それまでに `f` が返した `ZipFile` の弱参照（`weakref.ref`）がすべて解放済み（`ref() is None`）」ことを assert してから、元の関数で開いた `ZipFile` の弱参照をリストに記録して返す（閉じただけで参照が残っている `ZipFile` も検出する）。標準の出力を開き、`it = r.iter_frames()` で `next(it)` を 1 回呼び、`r.get(15)` と `r.get(24)` を呼び、`it` を最後まで回す。続けて `list(r.iter_frames_reverse())` | assert が失敗しない。`get` の結果が `expected(15)`・`expected(24)` と `==`。`it` から得たフレーム番号が 0〜24 の昇順。逆方向が 24〜0 |
| T29 | 3.1（書き戻し） | T7 で読んだフレームレコードを、別の出力ディレクトリの書き出し器に `write(rec["frame_idx"], rec["elapsed_sec"], rec)` で書き戻し、読む | T7 の期待値と `==`（例外が出ない） |
| T30 | 4.1（I/O エラー） | `monkeypatch.setattr(pose_zip, "_replace", g)`（`g` は `OSError("simulated")` を送出する）。`PoseZipWriter(out, "v", 30.0, frames_per_zip=10)` で 0〜10 を `write` する | `write(10, ...)` が `OSError`。続く `close()` は例外なし。`write(11, ...)` は `ValueError` |
| T31 | FR-010-1 | リポジトリのルート（`Path(__file__).resolve().parents[2]`）からの 4 つのパス | どれも存在しない |

### 7.3 削除と実行

1. 2.1 の 4 ファイルを `git rm` ではなく通常の削除（`rm`）で削除する（git 操作はしない）
2. リポジトリのルートで `uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1` を実行し、終了コードが 0、集計行が `32 passed`（M1-1 の `test_smoke` 1 件 + 本書の 31 件）で `failed`・`error`・`skipped` を含まないことを確認する

### 7.4 実データでの確認（FR-007-5）

リポジトリのルートで次を実行し、出力を `docs/issues/feat-063-blocked-jsonl-output/m3c-zip-module/prod_check.txt` に保存する（本番データの zip は読むだけ。動画名は出力しない）。

```bash
uv run python -c "
import glob, sys
sys.path.insert(0, 'scripts')
import pose_zip
paths = glob.glob('experiments/input/feat-063-prod-base/*.zip')
assert len(paths) == 1, paths
with pose_zip.PoseZipReader(paths[0]) as r:
    idx = [rec['frame_idx'] for rec in r.iter_frames()]
    print('count', len(idx))
    print('consecutive_from_0', idx == list(range(len(idx))))
    print('fps', r.fps, 'first_frame', r.first_frame, 'last_frame', r.last_frame)
" > docs/issues/feat-063-blocked-jsonl-output/m3c-zip-module/prod_check.txt 2>&1
```

合格: 出力が次の 3 行と一致する。

```
count 97095
consecutive_from_0 True
fps None first_frame 0 last_frame 97094
```

## 8. 設計判断の記録（ADR）

| ID | 採用 | 却下案と理由 |
|---|---|---|
| ADR-1 | `header.json` は zip を閉じる直前に書き、zip のファイル名は閉じた後に正式な名前に変える（`requirements.md` D-4） | 開くときに書く案: 最後のフレーム番号が確定していない |
| ADR-2 | 区分はフレーム番号の `// frames_per_zip` で決める | 書いたフレームの数で区切る案: フレーム番号が飛ぶと区分がずれ、フレーム番号から zip を計算で求められなくなる |
| ADR-3 | 読み出しの入力は、新形式は出力ディレクトリ、旧形式は zip ファイルで区別する | 新形式の zip 1 個も受け付ける案: 利用側（M6・M4・M5）は出力ディレクトリ単位で扱うため不要。新形式の zip 1 個を旧形式として誤って読むと公称 fps と経過時間を失うため、FR-009 基準 4 で拒否する |
| ADR-4 | 書き込み中の zip が残る出力ディレクトリは読まない | 閉じ終えた zip だけを読む案: 途中で止まった出力を正常な出力と区別できない（`roadmap.md` 前提 A5 で、止まった出力は捨てて最初からやり直す） |
| ADR-5 | `with` の中の例外では zip を仕上げない | 仕上げる案: 途中で止まった出力が完全な出力に見えてしまう |
| ADR-6 | 旧形式の壊れた JSON は例外にする | 空のフレームとして扱う案（現行の `postprocess_pink_id.py`）: 扱いを変えるかは M4・M5 で決める（`requirements.md` 8 節） |

## 9. 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-10 | 初版 |
| 2026-12-10 | codex-39〜42 の指摘を反映（人レビュー前）: 部分の一覧とフレーム数に比例するものを区別したメモリの要求に合わせ、キャッシュの切り替えとイテレータで閉じた `ZipFile` への参照を残さない手順（`_read_frame`）を加え、T28 を弱参照で確認するものにした |
