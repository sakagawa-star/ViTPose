# feat-063 M3 機能設計書: 旧形式からの変換ツール

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.1 変換ツール（CLI・処理手順 1〜9）、6 テスト（C1・C2・C10・C12〜C15・C22〜C24） |
| FR-002 | 4.1 変換ツール（処理手順 8 の経過時間）、6 テスト（C1・C14・C15・C24） |
| FR-003 | 4.1 変換ツール（エラーハンドリング）、6 テスト（C3〜C9・C11・C16〜C21） |
| FR-004 | 4.2 確認スクリプト、5 実施手順（フェーズ B〜D） |
| FR-005 | 4.3 確認スクリプト（zip）、5 実施手順（フェーズ E〜G） |
| FR-006 | 4.3 確認スクリプト（zip）、5 実施手順（フェーズ H〜J） |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 | 作成・変更する者 |
|---|---|---|---|
| `scripts/convert_json_to_pose_store.py` | 新規（フェーズ A）、変更（フェーズ E） | 変換ツール（4.1） | 実装者 |
| `tests/scripts/test_convert_json_to_pose_store.py` | 新規（フェーズ A）、追加（フェーズ E） | 変換ツールの自動テスト（6 節） | 実装者 |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果 | 実装者 |
| `docs/issues/feat-063-blocked-jsonl-output/m3-converter/verify_conversion.py` | 新規（フェーズ A）。フェーズ E では変更しない | 確認スクリプト（4.2） | 実装者 |
| `docs/issues/feat-063-blocked-jsonl-output/m3-converter/verify_zip_conversion.py` | 新規（フェーズ E） | 確認スクリプト（zip）（4.3） | 実装者 |
| `docs/issues/feat-063-blocked-jsonl-output/m3-converter/experiment_log.md` | 新規（フェーズ A の後）、追記（フェーズ F・G） | 予測・実測・照合の記録（5 節） | Claude Code 本体 |
| `experiments/results/feat-063-m3/` 配下 | 新規（git 管理外） | 実データでの確認の出力（3 節） | 変換ツール・確認スクリプト |

上記以外のファイルは変更しない（`scripts/pose_store.py` も変更しない。`requirements.md` C-2）。以下、`docs/issues/feat-063-blocked-jsonl-output/m3-converter/` を `{M3}` と書く。

### 2.2 依存関係

- `scripts/convert_json_to_pose_store.py` は標準ライブラリ（`argparse`・`json`・`os`・`re`・`sys`・`time`・`zipfile`・`zlib`・`fractions`・`pathlib`）と `cv2`・`pose_store` を import する。`pose_store` は同じ `scripts/` にあるため、`from pose_store import DEFAULT_BLOCK_LINES, PoseStoreWriter` で import する（`scripts/` で実行すれば import できる。既存スクリプトの `run_halpe26_pipeline_yolo11.py` が `from halpe26_to_openpose import ...` で同じ方法を使っている）
- `tests/scripts/test_convert_json_to_pose_store.py` は `convert_json_to_pose_store`・`pose_store`・`cv2`・`numpy`・`pytest`・`zipfile`・`fractions` を import する。`tests/scripts/pytest.ini` の `pythonpath = ../../scripts` で import できる（`pytest.ini` は変更しない）
- `{M3}/verify_conversion.py` は標準ライブラリ（`argparse`・`csv`・`itertools`・`json`・`logging`・`os`・`re`・`sys`・`pathlib`）と `cv2`・`pose_store` を import する。`pose_store` は、スクリプトの位置から求めたリポジトリのルート（`Path(__file__).resolve().parents[4]`）の `scripts` を `sys.path` の先頭に加えてから import する（M2 の測定スクリプトと同じ方法）。変換ツールは import しない（独立に確認するため）
- `{M3}/verify_zip_conversion.py` は標準ライブラリ（`argparse`・`itertools`・`json`・`os`・`re`・`sys`・`zipfile`・`fractions`・`pathlib`）と `pose_store` を import する。`pose_store` の import の方法は `verify_conversion.py` と同じ。変換ツールは import しない（独立に確認するため）。`cv2` は使わない

## 3. 技術スタック・入出力

- Python 3.10.16（uv 仮想環境）、opencv-python 4.13.0.92、numpy（既存。テストの合成動画に使う）、pytest 9.2.0。新たなライブラリは導入しない
- 実行はすべてリポジトリのルートで `uv run python ...` / `uv run pytest ...` で行う

実データでの確認（フェーズ B・C・F）の入出力:

| 種別 | パス | 形式 |
|---|---|---|
| 入力（動画） | `experiments/input/camSony1_L.mp4` | MP4。公称 30.0 fps、321,239 フレーム |
| 入力（ViTPose の出力） | `experiments/results/camSony1_L_json-speedup/camSony1_L_json/camSony1_L_{6桁}.json` | 旧形式の JSON（321,239 ファイル） |
| 入力（`pink_id` 付与後） | `experiments/results/camSony1_L_speedup_downstream/track_pink_json/camSony1_L_{6桁}.json` | 旧形式の JSON（321,239 ファイル） |
| 入力（取得済み経過時間の記録） | `experiments/results/feat-063-m2/elapsed.csv` | CSV。列 `frame_idx`・`pos_msec`。M2 の `csv.writer` が float を `repr` の表記で書いたため、`float()` で読み戻すと元の値と一致する |
| 入力（本番データの zip） | `experiments/input/feat-063-prod-base/` の唯一のファイル。コマンドではシェルのパターン `experiments/input/feat-063-prod-base/*.zip` で指す（本番データの名前を文書に書かない。`requirements.md` C-8） | 旧形式の zip（旧形式の JSON 97,095 個） |
| 出力 | `experiments/results/feat-063-m3/vitpose/camSony1_L.jsonl.gz`・`camSony1_L.idx.jsonl` | ViTPose の出力の変換結果（ディレクトリにはこの 2 ファイルだけを置く） |
| 出力 | `experiments/results/feat-063-m3/pink/camSony1_L.jsonl.gz`・`camSony1_L.idx.jsonl` | `pink_id` 付与後の変換結果（同上） |
| 出力 | `experiments/results/feat-063-m3/vitpose_verify.json`・`pink_verify.json` | 確認スクリプトの結果（4.2） |
| 出力 | `experiments/results/feat-063-m3/vitpose_convert.log`・`pink_convert.log` | 変換ツールの標準出力と標準エラー出力 |
| 出力 | `experiments/results/feat-063-m3/prod/prod.jsonl.gz`・`prod.idx.jsonl` | 本番データの zip の変換結果（ディレクトリにはこの 2 ファイルだけを置く） |
| 出力 | `experiments/results/feat-063-m3/prod_convert.log` | 本番データの zip の変換ツールの標準出力と標準エラー出力（本番データの名前を含むため、`experiment_log.md` に中身を写さない） |
| 出力 | `experiments/results/feat-063-m3/prod_nofps/prod.jsonl.gz`・`prod.idx.jsonl`、`prod_nofps_convert.log`、`prod_nofps_verify.json`・`prod_nofps_verify.log` | 本番データの zip の fps なしの変換の結果と、変換ツール・確認スクリプト（zip）の出力（フェーズ I。扱いは上の 2 行と同じ） |
| 出力 | `experiments/results/feat-063-m3/prod_verify.json`・`prod_verify.log` | 確認スクリプト（zip）の結果と、その標準出力・標準エラー出力（4.3。本番データの名前を書かない） |

## 4. 各機能の詳細設計

### 4.1 変換ツール `scripts/convert_json_to_pose_store.py`（FR-001〜FR-003）

#### CLI

```
uv run python scripts/convert_json_to_pose_store.py (--json-dir DIR | --json-zip ZIP) [--video PATH | --fps FPS] --out BASE [--block-lines N] [--overwrite]
```

| 引数 | 型 | 既定値 | 意味 |
|---|---|---|---|
| `--json-dir` | str | `--json-zip` と排他で、どちらか 1 つが必須 | 旧形式の JSON ディレクトリ |
| `--json-zip` | str | 同上 | 旧形式の zip |
| `--video` | str | `--fps` と排他。どちらも指定しなければ fps なしの変換 | 対応する動画ファイル（動画を使う変換） |
| `--fps` | str | 同上 | 指定 fps（動画を使わない変換）。10 進数（`30`、`59.94`）または分数（`60000/1001`） |
| `--out` | str | 必須 | 出力ベースパス（拡張子なし。例: `out/camSony1_L` → `out/camSony1_L.jsonl.gz` と `out/camSony1_L.idx.jsonl`） |
| `--block-lines` | int | `pose_store.DEFAULT_BLOCK_LINES`（100） | ブロック行数 |
| `--overwrite` | フラグ | 指定なし | 既存の本体ファイル・索引ファイルを置き換える |

排他は `argparse` の `add_mutually_exclusive_group` を 2 つ使って作る。1 つ目（`--json-dir` と `--json-zip`）は `required=True`、2 つ目（`--video` と `--fps`）は `required=False` とする。1 つ目の両方の指定・どちらもない場合と、2 つ目の両方の指定は、`argparse` が使い方と誤りを標準エラー出力に書き、`SystemExit(2)` を送出する（`requirements.md` FR-003 基準 8。`main` はこれを捕まえない）。2 つ目のどちらもない場合は fps なしの変換を行う。

`ArgumentParser` は `description="旧形式の JSON（ディレクトリまたは zip）を新形式に変換する"`、`formatter_class=argparse.RawDescriptionHelpFormatter`、`epilog` に次の文字列をそのまま渡す（`requirements.md` FR-001 基準 9）:

```
例 1（fps が分からない場合。zip を展開せずに変換し、fps と経過時間は null にする）:
  uv run python scripts/convert_json_to_pose_store.py --json-zip IN/NAME_json.zip --out OUT/NAME
例 2（動画がなく、fps が分かっている場合。経過時間はフレーム番号 ÷ fps）:
  uv run python scripts/convert_json_to_pose_store.py --json-zip IN/NAME_json.zip --fps 60000/1001 --out OUT/NAME
例 3（動画がある場合。fps と経過時間を動画から取る）:
  uv run python scripts/convert_json_to_pose_store.py --json-dir IN/NAME_json --video IN/NAME.mp4 --out OUT/NAME

--fps には動画の fps を書く。59.94 fps の動画は、ふつう 60000/1001 fps である。
そのときは --fps 60000/1001 と書く（--fps 59.94 は 59.94 ちょうどとして扱う）。
```

#### インターフェース

| 名前 | シグネチャ | 責務 |
|---|---|---|
| `ConversionError` | `class ConversionError(Exception)` | 入力の誤りを表す例外。メッセージは利用者向けの 1 行 |
| `list_json_frames` | `list_json_frames(json_dir: str) -> tuple[list[tuple[int, str]], int]` | 旧形式の JSON ディレクトリの旧形式の JSON を列挙する。戻り値は「(フレーム番号, ファイル名) のフレーム番号昇順のリスト」と「旧形式の JSON に当たらなかったディレクトリ内の項目の数」（フェーズ A から変えない） |
| `list_zip_frames` | `list_zip_frames(zf: zipfile.ZipFile) -> tuple[list[tuple[int, str]], int]` | 旧形式の zip の旧形式の JSON を列挙する。戻り値は「(フレーム番号, zip の中の項目名) のフレーム番号昇順のリスト」と「ディレクトリでない項目のうち、旧形式の JSON に当たらなかったものの数」 |
| `prefix_of` | `prefix_of(name: str) -> str` | ファイル名または zip の中の項目名から、最後の `/` より後を取り、正規表現 `_JSON_NAME_RE` に一致させたときの接頭辞を返す |
| `parse_fps` | `parse_fps(text: str) -> fractions.Fraction` | 指定 fps を有理数にする。誤りは `ConversionError` |
| `main` | `main(argv: list[str] \| None = None) -> int` | CLI の本体。`argv` が `None` のときは `sys.argv[1:]` を使う（`argparse` の `parse_args(argv)`）。戻り値は終了コード |

スクリプトの末尾は `if __name__ == "__main__": sys.exit(main())` とする。

正規表現は、フェーズ A の `^.+_(\d{6,})\.json$` を、接頭辞を取れるように `_JSON_NAME_RE = re.compile(r"^(.+)_(\d{6,})\.json$")` に変える（グループ 1 が接頭辞、グループ 2 がフレーム番号）。一致する名前の集合はフェーズ A と同じである。`list_json_frames` はフレーム番号を `m.group(2)` から取る。

#### 各関数の処理

- **`list_json_frames`**（フェーズ A と同じ）:
  - `os.listdir(json_dir)` で項目を得る。`json_dir` がディレクトリでない、または読めない場合（`OSError`）は `ConversionError(f"cannot list json dir: {json_dir}")` を送出する
  - `_JSON_NAME_RE` に `fullmatch` で一致した項目を旧形式の JSON とし、`(int(グループ 2), 項目名)` を集める（接頭辞は問わない。`.+` は最長一致なので、フレーム番号は最後の `_` の後の数字になる）。一致しない項目（拡張子違い・桁数が 6 未満・サブディレクトリ名で一致しないもの）は数える
  - `_sort_and_check(frames)`（下記）を通して返す
- **`list_zip_frames`**:
  - `zf.infolist()` の各項目について、`info.is_dir()` が真なら飛ばす（数えない）。項目名 `info.filename` の最後の `/` より後をファイル名、それより前（最後の `/` を含む。`/` がなければ空文字列）をディレクトリ部とする
  - ファイル名が `_JSON_NAME_RE` に `fullmatch` で一致した項目を旧形式の JSON とし、`(int(グループ 2), 項目名, ディレクトリ部)` を集める。一致しない項目は数える
  - 旧形式の JSON のディレクトリ部が 2 種類以上なら、ディレクトリ部の昇順の先頭 2 つで `ConversionError(f"json files are in multiple directories in zip: {d1!r}, {d2!r}")` を送出する（`requirements.md` FR-003 基準 12）
  - `(フレーム番号, 項目名)` のリストを `_sort_and_check` を通して返す
- **`_sort_and_check`**（`list_json_frames` と `list_zip_frames` が共に使う内部関数。`_sort_and_check(frames: list[tuple[int, str]]) -> list[tuple[int, str]]`）: `(フレーム番号, 名前)` のタプルの昇順に並べて返す。同じフレーム番号の旧形式の JSON が 2 つ以上ある場合（`cam01_000001.json` と `cam02_000001.json`、`cam01_000001.json` と `cam01_0000001.json`）は、並べた後のリストを先頭から見て、フレーム番号が等しい隣り合う 2 つが最初に現れたところで、その 2 つ（名前 1 が前、名前 2 が後）について `ConversionError(f"duplicate frame number {番号}: {名前1}, {名前2}")` を送出する（フェーズ A の `list_json_frames` の重複の検査を、そのまま関数に移したもの）
- **`prefix_of`**: `name.rsplit("/", 1)[-1]` を `_JSON_NAME_RE.fullmatch` し、グループ 1 を返す（列挙で一致を確かめた名前だけを渡すため、一致しない場合は考えない）
- **`parse_fps`**: `q = fractions.Fraction(text)`。`ValueError` または `ZeroDivisionError` が起きた場合、または `q <= 0` の場合は `ConversionError(f"invalid --fps {text!r}: give a positive number such as 30 or 60000/1001")` を送出する。`q` を返す（`Fraction` は前後の空白を許し、`30`・`59.94`・`1e3`・`60000/1001` を読み、`abc`・`nan`・`inf`・`30/1.5` は `ValueError`、`1/0` は `ZeroDivisionError` になる。本環境で確認済み）

#### 処理手順

1. **引数の解析**: `argparse` で解析する。`--block-lines` が 1 未満なら `ERROR: --block-lines must be >= 1: {値}` を標準エラー出力に書き、1 を返す
2. **指定 fps の解釈**: `--fps` がある場合、`fps_q = parse_fps(args.fps)`
3. **旧形式の JSON の列挙**: `--json-dir` なら `frames, ignored = list_json_frames(args.json_dir)`。`--json-zip` なら `zf = zipfile.ZipFile(args.json_zip)` で開き（`OSError` または `zipfile.BadZipFile` なら `ConversionError(f"cannot open zip: {args.json_zip}")`）、`frames, ignored = list_zip_frames(zf)`。以下、入力のパス `src` は `args.json_dir` または `args.json_zip`
4. **空の検査**: リストが空なら `ConversionError(f"no json files matching <prefix>_<frame>.json in {src}")`
5. **ヘッダの `video` の決定**: `--video` なら `video_name = Path(args.video).stem`（接頭辞は見ない。`requirements.md` FR-001 基準 7）。`--video` でなければ（指定 fps の変換と fps なしの変換）、`frames` の全項目の `prefix_of(名前)` の集合を昇順に並べ、2 種類以上なら先頭 2 つで `ConversionError(f"json files have multiple prefixes: {p1}, {p2}")`、1 種類ならそれを `video_name` とする
6. **出力の存在の検査**: `--overwrite` がなく、`{out}.jsonl.gz` または `{out}.idx.jsonl` が存在するなら `ConversionError(f"output already exists: {パス}")`（書き出し器を作る前に検査し、既存のファイルに触れない）
7. **fps の決定**: `--video` なら、`cap = cv2.VideoCapture(args.video)`。`cap.isOpened()` が偽なら `ConversionError(f"cannot open video: {args.video}")`。`fps = cap.get(cv2.CAP_PROP_FPS)` が 0 以下なら `ConversionError(f"invalid fps {fps} in video: {args.video}")`。`--fps` なら `fps = float(fps_q)`。どちらもなければ `fps = None`
8. **書き出し**:
   - `out` の親ディレクトリ（`os.path.dirname(args.out)`）が空文字列でなければ `os.makedirs(親, exist_ok=True)`
   - `writer = PoseStoreWriter(args.out, video=video_name, fps=fps, block_lines=args.block_lines, overwrite=args.overwrite)`。書き出し器の作成で例外が起きた場合は次のとおり扱う（書き出し器は、作成に失敗したとき自分が開いたファイルを閉じてから送出する。M2 `design.md` 5.3）:
     - `FileExistsError`: 書き出し器が存在の検査で送出したもので、ファイルを開く前に起きている（手順 6 の検査の後に他のプロセスが作った場合）。出力の削除をせずに 9 のエラー出力をして 1 を返す
     - それ以外の例外（`FileExistsError` 以外の `OSError` ほか）: 書き出し器は存在の検査を通った後に本体ファイルを開いており、出力先のパスにある通常ファイルは書き出し器が作った（`--overwrite` では切り詰めた）ものである。下記の後始末のうち、出力の削除だけを行い（`writer` はまだないので `close` は呼ばない）、`OSError` なら 9 のエラー出力をして 1 を返し、それ以外は送出し直す
   - 動画の位置 `pos = -1`（最後に読んだフレームの番号）、`elapsed = None` とする
   - 旧形式の JSON を昇順に 1 つずつ処理する（ループは全件を処理したら終わる）:
     1. **経過時間**: `--video` なら、`pos < frame_idx` の間、`ret, _ = cap.read()` を繰り返す。`ret` が偽なら `ConversionError(f"video has only {pos + 1} frames but json has frame {frame_idx}")`。真なら `pos += 1`、`elapsed = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0`（M2 で採用した取り方。`read()` が成功した直後に読む）。`--fps` なら `elapsed = float(fractions.Fraction(frame_idx) / fps_q)`（`requirements.md` FR-002 基準 4）。どちらもなければ `elapsed = None`（`requirements.md` FR-002 基準 5）
     2. **JSON の読み込み**: `--json-dir` なら、`open(os.path.join(args.json_dir, name), encoding="utf-8")` を `json.load` する（フェーズ A と同じ）。`--json-zip` なら、`data = zf.read(name)`（`zipfile.BadZipFile` または `zlib.error` なら `ConversionError(f"cannot read zip entry: {name}")`。`requirements.md` FR-003 基準 13）、`frame = json.loads(data.decode("utf-8"))`。どちらも、`json.JSONDecodeError` または `UnicodeDecodeError` なら `ConversionError(f"cannot parse json: {name}")`。結果が dict でなければ `ConversionError(f"json top level is not an object: {name}")`
     3. `writer.write(frame_idx, elapsed, frame)`
   - 全件を書いたら `writer.close()`。動画はフレーム番号の最大値まで読んだら、それ以上読まない
   - 書き出し器を作った後に例外（`BaseException` のすべて）が起きた場合は、次の後始末をしてから処理する: `writer.close()` を呼び（`close` 自身の例外は無視する）、`{out}.jsonl.gz` と `{out}.idx.jsonl` のうち通常ファイルであるもの（`os.path.isfile` が真）を `os.remove` する（ディレクトリは消さない）。そのうえで、例外が `ConversionError`・`ValueError`・`OSError` なら 9 のエラー出力をして 1 を返し、それ以外（`KeyboardInterrupt` ほか）はそのまま送出し直す
9. **終了処理**: `cap.release()`（`cap` を作った場合）と `zf.close()`（`zf` を作った場合）は、成功・失敗にかかわらず `finally` で呼ぶ。成功したら標準出力に次の 1 行ずつを書いて 0 を返す。先頭の 7 行はフェーズ A と同じ（`requirements.md` C-7）で、最後の 2 行を加える

   ```
   written frames: {書いたフレーム数}
   missing frame numbers: {最大のフレーム番号 + 1 - 書いたフレーム数}
   ignored entries: {旧形式の JSON に当たらなかった項目の数}
   fps: {fps}
   block_lines: {ブロック行数}
   output: {out}.jsonl.gz, {out}.idx.jsonl
   wall_sec: {処理手順 1 から 9 までの経過秒（time.perf_counter の差）。小数第 1 位まで}
   video: {video_name}
   fps source: {--video なら "video {args.video}"、--fps なら "--fps {args.fps} (= {fps_q.numerator}/{fps_q.denominator})"、どちらもなければ "none"}
   ```

   fps なしの変換では、先頭 7 行のうち `fps` の行は `fps: None` になる。`fps source` の行は、利用者が自分の指定した fps（たとえば `59.94` と書いて 2997/50 になったこと）を確かめるためのものである

`main` は処理手順 2〜7 の `ConversionError` を捕まえ、`print(f"ERROR: {e}", file=sys.stderr)` を書いて 1 を返す（出力ファイルは作らない）。

#### エラーハンドリング

| 誤り | 検出 | 動作 | 出力の扱い |
|---|---|---|---|
| `--json-dir`/`--json-zip` の両方の指定・どちらもない、`--video`/`--fps` の両方の指定 | 処理手順 1（`argparse`） | `argparse` が標準エラー出力に書き、`SystemExit(2)` | 作らない |
| `--block-lines` が 1 未満 | 処理手順 1 | 標準エラー出力 `ERROR: ...`、1 を返す | 作らない |
| 指定 fps が読めない・0 以下・分母が 0 | 処理手順 2 | `ConversionError` → 標準エラー出力 `ERROR: {メッセージ}`、1 を返す | 作らない |
| JSON ディレクトリを列挙できない / zip を開けない / zip の中の旧形式の JSON が 2 つ以上のディレクトリにある / 旧形式の JSON がない / フレーム番号の重複 | 処理手順 3・4 | 同上 | 作らない |
| 指定 fps の変換または fps なしの変換で接頭辞が 2 種類以上 | 処理手順 5 | 同上 | 作らない |
| 出力が既に存在し `--overwrite` なし | 処理手順 6 | 同上 | 既存のファイルを変更しない |
| 動画を開けない / fps が 0 以下 | 処理手順 7 | 同上 | 作らない |
| 動画のフレームが足りない / zip の中の項目を読めない / JSON を読めない / トップレベルが dict でない | 処理手順 8 | 後始末の後、同上 | 削除する |
| 旧形式の JSON が `frame_idx`・`elapsed_sec` のキーを持ち値が異なる（書き出し器の `ValueError`） | 処理手順 8 | 後始末の後、標準エラー出力 `ERROR: {例外のメッセージ}`、1 を返す | 削除する |
| 書き出し器の作成での `FileExistsError` | 処理手順 8 | 標準エラー出力 `ERROR: {例外のメッセージ}`、1 を返す | 削除しない（手順 6 の検査と書き出し器の作成の間に他のプロセスが作ったファイルを消さないため） |
| 書き出し器の作成での、それ以外の `OSError`（索引ファイルを開けない、ヘッダを書けない） | 処理手順 8 | 出力の削除の後、同上 | 削除する（通常ファイルだけ） |
| 書き込みの I/O エラー（`OSError`） | 処理手順 8 | 同上 | 削除する |
| `KeyboardInterrupt` ほか | 処理手順 8 | 後始末の後、送出し直す | 削除する |

`--overwrite` を指定した場合、書き出し器が既存のファイルを開き直した時点で既存の内容は失われるため、その後の失敗では新旧どちらの内容も残らない（`requirements.md` 5 節の信頼性: 利用者が最初から変換し直す）。

#### 境界条件

- 旧形式の JSON が 1 件: 本体ファイルはヘッダとブロック 1 つ、索引のブロックの記録は 1 件になる
- フレーム番号 0 の JSON がない（先頭が飛んでいる）: 動画を使う変換では、動画は 0 から読み進め、最初の JSON のフレーム番号まで読む。書いたフレームの `elapsed_sec` はそのフレームの取得経過時間。動画を使わない変換では、そのフレーム番号 ÷ 指定 fps
- 動画のフレーム数が旧形式の JSON の最大のフレーム番号 + 1 より多い: 余りのフレームは読まない（エラーにしない）
- 旧形式の zip の中の旧形式の JSON が、zip の直下（ディレクトリ部が空文字列）だけにある: ディレクトリ部は 1 種類なので変換する
- 旧形式の zip の中の並びがフレーム番号順でない: `zf.read(項目名)` は中央ディレクトリから項目の位置を引いて読むため、並びに関係なくフレーム番号の昇順に読める（本番データの zip の中の並びは昇順だった）

### 4.2 確認スクリプト `{M3}/verify_conversion.py`（FR-004）

フェーズ A で作ったものを変えない。変換結果を旧形式の JSON ディレクトリ・動画・取得済み経過時間の記録と突き合わせる。

#### CLI

```
uv run python {M3}/verify_conversion.py --json-dir DIR --video PATH --base BASE --elapsed-csv CSV --block-lines N --summary OUT_JSON
```

| 引数 | 型 | 既定値 | 意味 |
|---|---|---|---|
| `--json-dir` | str | 必須 | 変換元の旧形式の JSON ディレクトリ |
| `--video` | str | 必須 | 動画ファイル（動画名と `CAP_PROP_FPS` だけを読む。フレームは読まない） |
| `--base` | str | 必須 | 変換結果の出力ベースパス |
| `--elapsed-csv` | str | 必須 | 取得済み経過時間の記録 |
| `--block-lines` | int | 必須 | 期待するブロック行数 |
| `--summary` | str | 必須 | 結果の JSON の出力パス |

#### 処理手順

1. `video_name = Path(args.video).stem`。`cap = cv2.VideoCapture(args.video)` で `fps = cap.get(cv2.CAP_PROP_FPS)` を読み、`cap.release()`。`half = 0.5 / fps`
2. 旧形式の JSON を列挙する: `os.listdir(args.json_dir)` の項目のうち、正規表現 `^.+_(\d{6,})\.json$` に `fullmatch` で一致したものを `(int(グループ 1), 項目名)` として昇順に並べる（変換ツールの `list_json_frames` と同じ規則を、import せずに本スクリプト内で書く）
3. 取得済み経過時間の記録を `csv.DictReader` で読み、`{int(frame_idx): float(pos_msec) / 1000.0}` の dict にする
4. **確認 `files`**（FR-001 基準 1）: `os.listdir(os.path.dirname(args.base))` の集合が `{basename + ".jsonl.gz", basename + ".idx.jsonl"}`（`basename = os.path.basename(args.base)`）と一致する
5. **確認 `header`**（FR-001 基準 5）: `PoseStoreReader(args.base)` の `header` が `{"format": "pose-store-jsonl", "format_version": 1, "video": video_name, "fps": fps, "block_lines": args.block_lines}` と `==` で一致する
6. **確認 `count`**（FR-001 基準 2）: `len(reader)`（索引のブロックの `count` の合計）が旧形式の JSON の数と一致する
7. 読み出し器の `iter_frames()` と旧形式の JSON のリストを `itertools.zip_longest(..., fillvalue=None)` で並べて 1 件ずつ、次の 4 つの確認の不一致を数える。`zip` は短い側で止まり、片側の不足・余剰を比べずに終わるため使わない。各確認で、不一致だったフレーム番号を先頭から最大 10 個記録する（記録するフレーム番号は旧形式の JSON 側の番号。旧形式の JSON 側が `None` のときはフレームレコードの `frame_idx`）。片側が `None`（読み出したフレームレコードが足りない、または余る）の組は、4 つの確認すべてで不一致に数える。読み出したフレームレコード（`None` でないもの）の数を `record_count` として数える:
   - **`frame_idx`**（FR-001 基準 4）: `rec["frame_idx"]` が旧形式の JSON のフレーム番号と一致する
   - **`content`**（FR-001 基準 3）: `rec` から `frame_idx` と `elapsed_sec` を除いた dict が、旧形式の JSON を `json.load` した dict と `==` で一致する
   - **`elapsed_csv`**（FR-002 基準 2）: 旧形式の JSON のフレーム番号が取得済み経過時間の記録にあり、`rec["elapsed_sec"] == 記録の値`（記録にない場合も不一致に数える）
   - **`elapsed_nominal`**（FR-002 基準 3）: `abs(rec["elapsed_sec"] - フレーム番号 / fps) < half`
8. **確認 `iterated`**（FR-001 基準 2）: `record_count` が旧形式の JSON の数と一致する（索引の件数と、実際に読み出せた件数の両方を照合する）。各確認の合否は「不一致 0 件」（`files`・`header`・`count`・`iterated` は真偽そのもの）。`passed` はすべての確認が合格のとき真
9. 次の JSON を `--summary` に書き（`indent=2`）、標準出力に `passed: {真偽}` と各確認の合否を 1 行ずつ書く。`passed` が真なら 0、偽なら 2 を返す

   ```
   {"json_dir", "video", "base", "elapsed_csv", "fps", "block_lines", "json_count", "record_count",
    "checks": {"files": {"pass": bool, "actual": [ディレクトリ内の名前の昇順リスト]},
               "header": {"pass": bool, "actual": ヘッダの dict},
               "count": {"pass": bool, "actual": len(reader)},
               "iterated": {"pass": bool, "actual": record_count},
               "frame_idx" / "content" / "elapsed_csv" / "elapsed_nominal": {"pass": bool, "mismatch": 件数, "examples": [フレーム番号]}},
    "max_abs_dev_nominal_sec": |elapsed_sec − 名目経過時間| の最大値,
    "passed": bool}
   ```

引数の誤り・ファイルを開けない場合は例外のまま終了する（実験用のスクリプトであり、終了コード 0・2 以外は異常終了として扱う）。

### 4.3 確認スクリプト（zip） `{M3}/verify_zip_conversion.py`（FR-005）

動画を使わない変換（指定 fps）または fps なしの変換で旧形式の zip を変換した結果を、変換ツールとは別に、旧形式の zip と突き合わせる。本番データの名前を標準出力と結果の JSON に書かない（`requirements.md` C-8）。

#### CLI

```
uv run python {M3}/verify_zip_conversion.py --json-zip ZIP [--fps FPS] --base BASE --block-lines N --summary OUT_JSON
```

| 引数 | 型 | 既定値 | 意味 |
|---|---|---|---|
| `--json-zip` | str | 必須 | 変換元の旧形式の zip |
| `--fps` | str | なし | 変換で指定した指定 fps（`fractions.Fraction` で読む）。fps なしの変換の結果を確かめるときは指定しない |
| `--base` | str | 必須 | 変換結果の出力ベースパス |
| `--block-lines` | int | 必須 | 期待するブロック行数 |
| `--summary` | str | 必須 | 結果の JSON の出力パス |

#### 処理手順

1. `--fps` があれば `q = Fraction(args.fps)`、なければ `q = None`。`zf = zipfile.ZipFile(args.json_zip)`
2. 旧形式の JSON を列挙する: `zf.infolist()` のうち `is_dir()` が偽で、項目名の最後の `/` より後が正規表現 `^(.+)_(\d{6,})\.json$` に `fullmatch` で一致したものを `(int(グループ 2), 項目名)` として昇順に並べる。一致したものの接頭辞（グループ 1）の集合を `prefixes` とする（変換ツールの `list_zip_frames` と同じ規則を、import せずに本スクリプト内で書く）
3. **確認 `files`**（FR-001 基準 1）: `os.listdir(os.path.dirname(args.base))` の集合が `{basename + ".jsonl.gz", basename + ".idx.jsonl"}` と一致する
4. **確認 `prefix_single`**: `len(prefixes) == 1`
5. **確認 `header`**（FR-001 基準 5）: `PoseStoreReader(args.base)` の `header` が `{"format": "pose-store-jsonl", "format_version": 1, "video": 接頭辞, "fps": float(q)（`q` が `None` なら `None`）, "block_lines": args.block_lines}` と `==` で一致する（接頭辞は `prefixes` が 1 種類のときのその値。2 種類以上のときは不合格とする）
6. **確認 `count`**（FR-001 基準 2）: `len(reader)` が旧形式の JSON の数と一致する
7. `reader.iter_frames()` と旧形式の JSON のリストを `itertools.zip_longest(..., fillvalue=None)` で並べて 1 件ずつ、次の 3 つの確認の不一致を数える（片側が `None` の組は 3 つすべてで不一致。不一致のフレーム番号を確認ごとに先頭から最大 10 個記録する。記録する番号の決め方と `record_count` の数え方は 4.2 処理手順 7 と同じ）。旧形式の JSON は `json.loads(zf.read(項目名).decode("utf-8"))` で 1 つずつ読む:
   - **`frame_idx`**（FR-001 基準 4）: `rec["frame_idx"]` が旧形式の JSON のフレーム番号と一致する
   - **`content`**（FR-001 基準 3）: `rec` から `frame_idx` と `elapsed_sec` を除いた dict が、旧形式の JSON を読んだ dict と `==` で一致する
   - **`elapsed_exact`**（FR-002 基準 4。`q` があるとき）: `rec["elapsed_sec"] == float(Fraction(フレーム番号) / q)`
   - **`elapsed_null`**（FR-002 基準 5。`q` が `None` のとき。`elapsed_exact` の代わりに行う）: `rec["elapsed_sec"] is None`
8. **確認 `iterated`**（FR-001 基準 2）: `record_count` が旧形式の JSON の数と一致する。`passed` はすべての確認（`files`・`prefix_single`・`header`・`count`・`iterated`・`frame_idx`・`content`、および `elapsed_exact` または `elapsed_null`）が合格のとき真
9. 次の JSON を `--summary` に書き（`indent=2`）、標準出力に `passed: {真偽}` と各確認の合否を 1 行ずつ書く。`passed` が真なら 0、偽なら 2 を返す。`zf` は `finally` で閉じる

   ```
   {"fps_arg", "block_lines", "json_count", "record_count", "prefix_count": len(prefixes),
    "checks": {"files": {"pass": bool, "count": ディレクトリ内の項目の数},
               "prefix_single": {"pass": bool},
               "header": {"pass": bool, "video_matches_prefix": bool, "actual_fps": ヘッダの fps, "actual_block_lines": ヘッダの block_lines},
               "count": {"pass": bool, "actual": len(reader)},
               "iterated": {"pass": bool, "actual": record_count},
               "frame_idx" / "content" / ("elapsed_exact" または "elapsed_null"): {"pass": bool, "mismatch": 件数, "examples": [フレーム番号]}},
    "passed": bool}
   ```

   ヘッダの `video`・接頭辞・ファイル名・パスは、標準出力にも結果の JSON にも書かない（`video_matches_prefix` の真偽だけを書く）

引数の誤り・ファイルを開けない場合は例外のまま終了する（実験用のスクリプトであり、終了コード 0・2 以外は異常終了として扱う）。

## 5. 実施手順

| フェーズ | 内容 | 実施者 |
|---|---|---|
| A | 2.1 節のフェーズ A のスクリプトとテストを作る。`uv run pytest tests/scripts -v` の全件合格を確認し、結果を `tests/results/feat-063_test_result.txt` に上書き保存する。動作確認として、スクラッチディレクトリに ViTPose の出力の先頭 300 ファイル（`camSony1_L_000000.json`〜`camSony1_L_000299.json`）を複写し、それを変換ツールで変換し、確認スクリプトで確認する（`--block-lines 100`）。変換ツールの標準出力と確認スクリプトの結果（`passed` が真であること）を報告する。続けて、確認スクリプトが不足・余剰を検出することの確認として、スクラッチディレクトリの JSON に `camSony1_L_000300.json` を 1 つ追加で複写し（変換結果はそのまま）、確認スクリプトを再実行する。期待結果: 終了コード 2、`passed` 偽、`count` と `iterated` が偽、`frame_idx`・`content`・`elapsed_csv`・`elapsed_nominal` の不一致がそれぞれ 1 件（例のフレーム番号 300）。結果を報告する（2026-12-08 実施済み） | 実装者（Sonnet サブエージェント） |
| B | `experiment_log.md` に ViTPose の出力の予測（`requirements.md` 4 節の項目）を書く。利用者の承認を得て、次を実行する: `mkdir -p experiments/results/feat-063-m3` → 変換ツール（`--json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --video experiments/input/camSony1_L.mp4 --out experiments/results/feat-063-m3/vitpose/camSony1_L`。出力を `vitpose_convert.log` に保存）→ 確認スクリプト（`--base` は同じ、`--elapsed-csv experiments/results/feat-063-m2/elapsed.csv --block-lines 100 --summary experiments/results/feat-063-m3/vitpose_verify.json`）。実測を記録して予測と照合する（2026-12-08 実施済み） | Claude Code 本体 |
| C | フェーズ B と同じ手順を `pink_id` 付与後の入力（`--json-dir experiments/results/camSony1_L_speedup_downstream/track_pink_json`、`--out experiments/results/feat-063-m3/pink/camSony1_L`、ログ `pink_convert.log`、結果 `pink_verify.json`）で行う。予測はフェーズ B の実測から立てる（2026-12-08 実施済み） | Claude Code 本体 |
| D | FR-004 の判定（2 つの入力の `passed` がともに真）を `experiment_log.md` に記録し、利用者の手動テスト（ステップ 7）に進む（2026-12-08 実施済み） | Claude Code 本体 |
| E | 差し戻しの実装（`../investigation.md` イテレーション1）。4.1 の変更と 4.3 の確認スクリプト（zip）、6 節の C13〜C23 を作る。`uv run pytest tests/scripts -v` の全件合格を確認し、結果を `tests/results/feat-063_test_result.txt` に上書き保存する。`uv run python scripts/convert_json_to_pose_store.py --help` の出力を報告する。動作確認として、スクラッチディレクトリで、ViTPose の出力の先頭 300 ファイル（`camSony1_L_000000.json`〜`camSony1_L_000299.json`）を Python の `zipfile`（`ZIP_DEFLATED`）で `camSony1_L_json/` の下に入れた zip を作り、`--json-zip` と `--fps 30` で変換し、確認スクリプト（zip）で確認する（`--fps 30 --block-lines 100`）。変換ツールの標準出力と確認スクリプトの結果（`passed` が真であること）を報告する。続けて、確認スクリプトが不足・余剰を検出することの確認として、同じ zip に `camSony1_L_json/camSony1_L_000300.json` を追加し（`zipfile` の追記モード `"a"`。変換結果はそのまま）、確認スクリプトを再実行する。期待結果: 終了コード 2、`passed` 偽、`count` と `iterated` が偽、`frame_idx`・`content`・`elapsed_exact` の不一致がそれぞれ 1 件（例のフレーム番号 300）。結果を報告する。本番データの zip は使わない（読まない） | 実装者（Sonnet サブエージェント） |
| F | `experiment_log.md` に本番データの zip の予測（`requirements.md` 4 節の FR-005 の項目）を書く。利用者の承認を得て、次を実行する: `mkdir -p experiments/results/feat-063-m3/prod` → `uv run python scripts/convert_json_to_pose_store.py --json-zip experiments/input/feat-063-prod-base/*.zip --fps 60000/1001 --out experiments/results/feat-063-m3/prod/prod > experiments/results/feat-063-m3/prod_convert.log 2>&1` → `uv run python {M3}/verify_zip_conversion.py --json-zip experiments/input/feat-063-prod-base/*.zip --fps 60000/1001 --base experiments/results/feat-063-m3/prod/prod --block-lines 100 --summary experiments/results/feat-063-m3/prod_verify.json > experiments/results/feat-063-m3/prod_verify.log 2>&1`（それぞれの終了コードを記録する）。実測を記録して予測と照合する。変換ツールのログの中身（本番データの名前を含む）は `experiment_log.md` に写さず、数値と合否だけを書く | Claude Code 本体 |
| G | FR-005 の判定（基準 1〜4）を `experiment_log.md` に記録し、利用者の手動テスト（ステップ 7）に進む | Claude Code 本体 |
| H | 差し戻しの実装（`../investigation.md` イテレーション2）。4.1 の fps なしの変換と 4.3 の `--fps` の省略、6 節の C17・C23 の変更と C24・C25 の追加を行う。`uv run pytest tests/scripts -v` の全件合格を確認し、結果を `tests/results/feat-063_test_result.txt` に上書き保存する。`uv run python scripts/convert_json_to_pose_store.py --help` の出力を報告する。動作確認として、フェーズ E と同じ先頭 300 ファイルの zip（スクラッチディレクトリに作り直してよい）を `--json-zip` だけ（`--video`・`--fps` なし）で変換し、確認スクリプト（zip）で `--fps` を指定せずに確認する（`--block-lines 100`）。変換ツールの標準出力と確認スクリプトの結果（`passed` が真、`elapsed_null` が合格であること）を報告する。本番データの zip は使わない（読まない） | 実装者（Sonnet サブエージェント） |
| I | `experiment_log.md` に本番データの zip の fps なしの変換の予測（`requirements.md` 4 節の FR-006 の項目）を書く。利用者の承認を得て、次を実行する: `mkdir -p experiments/results/feat-063-m3/prod_nofps` → `uv run python scripts/convert_json_to_pose_store.py --json-zip experiments/input/feat-063-prod-base/*.zip --out experiments/results/feat-063-m3/prod_nofps/prod > experiments/results/feat-063-m3/prod_nofps_convert.log 2>&1` → `uv run python {M3}/verify_zip_conversion.py --json-zip experiments/input/feat-063-prod-base/*.zip --base experiments/results/feat-063-m3/prod_nofps/prod --block-lines 100 --summary experiments/results/feat-063-m3/prod_nofps_verify.json > experiments/results/feat-063-m3/prod_nofps_verify.log 2>&1`（それぞれの終了コードを記録する）。実測を記録して予測と照合する。変換ツールのログの中身（本番データの名前を含む）は `experiment_log.md` に写さず、数値と合否だけを書く | Claude Code 本体 |
| J | FR-006 の判定（基準 1〜4）を `experiment_log.md` に記録し、利用者の手動テスト（ステップ 7）に進む | Claude Code 本体 |

フェーズ B・C の利用者の承認は、1 回の承認で B と C を続けて行ってよいかを含めて利用者に尋ねる（`requirements.md` C-6）。フェーズ B で乖離が出た場合は、原因を記録するまでフェーズ C に進まない。確認スクリプトが `passed` 偽を返した場合は、その場で直さずに中断し、原因を調べて報告する（`CLAUDE.md`「ロードマップの改訂（再計画）」）。

## 6. テスト

### 6.1 テストケース（`tests/scripts/test_convert_json_to_pose_store.py`）

共通の準備（`tmp_path` に作る）:

- **合成動画** `video/cam01.mp4`: `cv2.VideoWriter(パス, cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (32, 32))` で 12 フレームを書く（フレーム `i` は全画素の値が `i * 10` の `uint8` の画像）。12 フレームを読めること、fps が 30.0 であることは本環境で確認済み
- **期待する経過時間**: 同じ合成動画を `cv2.VideoCapture` で先頭から `read()` し、各フレームで `CAP_PROP_POS_MSEC / 1000.0` を記録したリスト（テスト内で求める。変換ツールの関数は使わない）
- **旧形式の JSON**: `json/cam01_{i:06d}.json` にフレーム辞書 `{"version": 1.3, "people": [{"person_id": [-1], "pose_keypoints_2d": [float(i), float(i) + 0.5, 0.9], "pink_id": i % 2}]}` を `json.dump` で書く
- **旧形式の zip**（C13 以降で使う）: テスト内の補助関数 `make_zip(json_dir, zip_path, arcdir="cam01_json", compression=zipfile.ZIP_DEFLATED)` で作る。`zipfile.ZipFile(zip_path, "w", compression)` に、まずディレクトリの項目 `{arcdir}/` を `writestr` で書き、続けて `json_dir` の項目を名前の昇順に、`{arcdir}/{項目名}` の名前で `write` する
- 変換ツールは `convert_json_to_pose_store.main([...])` を呼んで実行し、戻り値を終了コードとして確認する。標準出力・標準エラー出力は `capsys` で読む
- 「C3 と同じ」は、戻り値 1、標準エラー出力が `ERROR: ` で始まる、`{out}.jsonl.gz`・`{out}.idx.jsonl` が存在しない、の 3 つを確かめることを指す

| ID | 要求 | 入力 | 期待結果 |
|---|---|---|---|
| C1 | FR-001-1〜6、FR-002-1 | フレーム 0〜11 のうち 5 を除く 11 個の旧形式の JSON。加えて `json/notes.txt` と `json/cam01_00012.json`（桁数が 5。旧形式の JSON ではない）。`--out {tmp}/out/cam01` | 戻り値 0。`{tmp}/out` の中身が `cam01.jsonl.gz` と `cam01.idx.jsonl` の 2 つだけ。読み出し器の `len` が 11。`iter_frames()` の `frame_idx` の列が `[0,1,2,3,4,6,7,8,9,10,11]`。各フレームレコードから 2 キーを除いた dict が書いたフレーム辞書と `==`。各 `elapsed_sec` が期待する経過時間の同じフレーム番号の値と `==`。ヘッダが `{"format": "pose-store-jsonl", "format_version": 1, "video": "cam01", "fps": 30.0, "block_lines": pose_store.DEFAULT_BLOCK_LINES}` と `==` |
| C2 | FR-001-5 | C1 と同じ入力に `--block-lines 4` | 戻り値 0。ヘッダの `block_lines` が 4。索引ファイルのブロックの記録（2 行目以降）の `count` が `[4, 4, 3]` |
| C3 | FR-003-1 | 空の `json/` | 戻り値 1。標準エラー出力が `ERROR: ` で始まる。`{out}.jsonl.gz`・`{out}.idx.jsonl` が存在しない |
| C4 | FR-003-2 | フレーム 0〜11 の `cam01_` の 12 個に加えて `json/cam02_000001.json`（フレーム番号 1 が重複） | C3 と同じ |
| C5 | FR-003-3 | フレーム 0〜12 の 13 個（動画は 12 フレーム） | C3 と同じ（書き始めた後の失敗で、出力が削除されていること） |
| C6 | FR-003-4 | フレーム 0〜11。`--video` に存在しないパス `{tmp}/video/none.mp4` | C3 と同じ |
| C7 | FR-003-5 | フレーム 0〜11 のうち、フレーム 7 のファイルの中身を `{`（JSON として不正）にしたもの。別に、フレーム 7 の中身を `[]`（トップレベルが list）にしたもの（2 回実行する） | どちらも C3 と同じ |
| C8 | FR-003-6 | C1 と同じ入力。事前に `{out}.jsonl.gz` に `b"old"` を書いておく。`--overwrite` なし | 戻り値 1。標準エラー出力が `ERROR: ` で始まる。`{out}.jsonl.gz` の中身が `b"old"` のまま。`{out}.idx.jsonl` が存在しない |
| C9 | FR-003-7 | C8 と同じ事前状態で `--overwrite` あり | 戻り値 0。読み出し器の `len` が 11 |
| C10 | FR-001（列挙） | `list_json_frames` を直接呼ぶ。`json/` に `cam01_000003.json`・`cam01_1000000.json`・`cam01_000001.json`・`x_y_000005.json`・`cam01_00002.json`（5 桁）・`cam01_000004.txt` を置く（中身は `{}`） | 戻り値が `([(1, "cam01_000001.json"), (3, "cam01_000003.json"), (5, "x_y_000005.json"), (1000000, "cam01_1000000.json")], 2)` |
| C11 | FR-003（信頼性: 書き出し器の作成中の I/O エラー） | C1 と同じ入力。事前に `{out}.idx.jsonl` という名前のディレクトリを作っておく。`--overwrite` あり（書き出し器は本体ファイルを開いた後、索引ファイルを開くときに `IsADirectoryError` を送出する） | 戻り値 1。標準エラー出力が `ERROR: ` で始まる。`{out}.jsonl.gz` が存在しない。`{out}.idx.jsonl` のディレクトリは残っている |
| C12 | FR-001-7 | フレーム 0〜11 の旧形式の JSON を `other_{i:06d}.json` の名前で置く（接頭辞が動画名 `cam01` と異なる）。`--out {tmp}/out/cam01` | 戻り値 0。読み出し器の `len` が 12。ヘッダの `video` が `"cam01"` |
| C13 | FR-001-1〜6・8、FR-002-1 | C1 と同じ `json/` を `make_zip` で `{tmp}/in.zip` にする。`--json-zip {tmp}/in.zip --video {動画} --out {tmp}/zout/cam01`。比較用に C1 と同じ `--json-dir` の変換を `--out {tmp}/dout/cam01` で行う | 戻り値は両方 0。`{tmp}/zout` の中身が 2 ファイルだけ。`zout` と `dout` の本体ファイルどうし、索引ファイルどうしのバイト列が一致する。標準出力の `ignored entries` の行が両方とも `ignored entries: 2`（zip のディレクトリの項目は数えない） |
| C14 | FR-001-5、FR-002-4 | C1 と同じ `json/`。`--json-dir {json} --fps 30 --out {tmp}/out/cam01`（動画を渡さない） | 戻り値 0。読み出し器の `len` が 11。ヘッダが `{"format": "pose-store-jsonl", "format_version": 1, "video": "cam01", "fps": 30.0, "block_lines": pose_store.DEFAULT_BLOCK_LINES}` と `==`。各フレームレコードの `elapsed_sec` が `float(Fraction(frame_idx) / Fraction(30))` と `==`、2 キーを除いた dict が書いたフレーム辞書と `==`。標準出力に `video: cam01` と `fps source: --fps 30 (= 30/1)` の行がある |
| C15 | FR-001-5・8、FR-002-4 | フレーム 0〜11 の `json/` と、それを `make_zip` した `{tmp}/in.zip`。`--fps 60000/1001` で `--json-dir`（`--out {tmp}/dout/cam01`）と `--json-zip`（`--out {tmp}/zout/cam01`）の両方を変換する | 戻り値は両方 0。本体ファイルどうし、索引ファイルどうしのバイト列が一致する。ヘッダの `fps` が `60000 / 1001` と `==`。各 `elapsed_sec` が `float(Fraction(frame_idx) * 1001 / 60000)` と `==` |
| C16 | FR-003-9 | フレーム 0〜11 の `json/`。`--fps` に `0`・`-30`・`abc`・`1/0`・`nan` のそれぞれ（`pytest.mark.parametrize` で 5 件） | どれも C3 と同じ |
| C17 | FR-003-8 | フレーム 0〜11 の `json/` と `make_zip` した zip。次の 3 通りの引数（`pytest.mark.parametrize` で 3 件）: (a) `--json-dir` も `--json-zip` もない（`--fps 30 --out ...`）、(b) `--json-dir` と `--json-zip` の両方、(d) `--video` と `--fps 30` の両方（イテレーション2 で、(c) `--video` も `--fps` もない場合は誤りでなくなったため外した。C24 で確かめる） | どれも `pytest.raises(SystemExit)` で、その `code` が 2。`{out}.jsonl.gz`・`{out}.idx.jsonl` が存在しない |
| C18 | FR-003-10 | `json/` にフレーム 0〜5 を `cam01_{i:06d}.json`、フレーム 6〜11 を `other_{i:06d}.json` の名前で置く。`--fps 30` | C3 と同じ |
| C19 | FR-003-12 | `zipfile` で直接作った zip: フレーム 0〜5 を `a/cam01_{i:06d}.json`、フレーム 6〜11 を `b/cam01_{i:06d}.json` の名前で書く。`--json-zip` と `--fps 30` | C3 と同じ |
| C20 | FR-003-11 | `--json-zip` に (a) 存在しないパス `{tmp}/none.zip`、(b) 中身が `b"not a zip"` のファイル `{tmp}/bad.zip`（`pytest.mark.parametrize` で 2 件）。`--fps 30` | どれも C3 と同じ |
| C21 | FR-003-13 | フレーム 0〜11 の `json/` を `make_zip(..., compression=zipfile.ZIP_STORED)` で zip にし、zip のバイト列の中の `[7.0, 7.5, 0.9]`（フレーム 7 の JSON の中だけにある。テストの中で出現数が 1 であることを `assert` する）を `[7.0, 7.6, 0.9]` に置き換えて書き戻す（CRC が合わなくなる）。`--json-zip` と `--fps 30` | C3 と同じ（フレーム 0〜6 を書いた後の失敗で、出力が削除されていること） |
| C22 | FR-001（zip の列挙） | `list_zip_frames` を直接呼ぶ。`zipfile` で作った zip に、ディレクトリの項目 `d/` と、`d/cam01_000003.json`・`d/cam01_1000000.json`・`d/cam01_000001.json`・`d/x_y_000005.json`・`d/cam01_00002.json`（5 桁）・`d/cam01_000004.txt` を書く（中身は `{}`） | 戻り値が `([(1, "d/cam01_000001.json"), (3, "d/cam01_000003.json"), (5, "d/x_y_000005.json"), (1000000, "d/cam01_1000000.json")], 2)` |
| C23 | FR-001-9 | `main(["--help"])` | `pytest.raises(SystemExit)` で、その `code` が 0。`capsys` の標準出力に `--json-zip`・`--fps 60000/1001`・`--video` の 3 つの文字列と、`--json-zip IN/NAME_json.zip --out OUT/NAME`（例 1 の fps なしの変換）が含まれる |
| C24 | FR-001-1〜5・8、FR-002-5 | フレーム 0〜11 の `json/` と、それを `make_zip` した `{tmp}/in.zip`。`--video`・`--fps` を指定せずに、`--json-dir`（`--out {tmp}/dout/cam01`）と `--json-zip`（`--out {tmp}/zout/cam01`）の両方を変換する | 戻り値は両方 0。本体ファイルどうし、索引ファイルどうしのバイト列が一致する。読み出し器の `len` が 12。ヘッダが `{"format": "pose-store-jsonl", "format_version": 1, "video": "cam01", "fps": None, "block_lines": pose_store.DEFAULT_BLOCK_LINES}` と `==`。各フレームレコードの `elapsed_sec` が `None`、2 キーを除いた dict が書いたフレーム辞書と `==`。標準出力に `fps: None` と `fps source: none` の行がある |
| C25 | FR-003-10 | C18 と同じ `json/`（接頭辞が 2 種類）。`--video`・`--fps` を指定しない | C3 と同じ |

既存の 42 件と合わせて 62 件が合格する（追加 20 件: C13〜C15・C18・C19・C21〜C25 が各 1 件、C16 が 5 件、C17 が 3 件、C20 が 2 件。イテレーション1 の時点の 61 件から、C17 が 1 件減り、C24・C25 の 2 件が増える）。

### 6.2 実行と結果の保存

```
uv run pytest tests/scripts -v 2>&1 | tee tests/results/feat-063_test_result.txt
```

## 7. ログ・デバッグ設計

- 変換ツールは `print` だけを使う（`logging` を設定しない）。成功時は 4.1 処理手順 9 の 9 行を標準出力に、エラー時は `ERROR: {メッセージ}` の 1 行を標準エラー出力に書く。進捗表示はしない
- 確認スクリプト（zip）は `print` だけを使う。読み出し器の警告（`pose_store` のロガー）は、Python の既定の動作（`logging` を設定しないとき、警告以上を標準エラー出力に書く）のまま出る。警告が出た場合は `experiment_log.md` に記録する
- 読み出し器の警告（`pose_store` のロガー）は確認スクリプト（4.2）で出た場合、標準エラー出力にそのまま出る（`logging.basicConfig(level=logging.WARNING)` を確認スクリプトの先頭で呼ぶ）。警告が出た場合は `experiment_log.md` に記録する

## 8. 設計判断の記録（ADR）

| # | 判断 | 採用案 | 却下案と理由 |
|---|---|---|---|
| ADR-1 | 経過時間の取り方 | 変換しながら動画を読み進め、JSON のフレーム番号に達したときの取得経過時間を使う | 先に動画を全部読んで経過時間の一覧を作る: 一覧がフレーム数に比例してメモリを使う（2 週間分の約 3,600 万フレームで数百 MB）。動画を読む回数はどちらも 1 回で、先に読む利点がない |
| ADR-2 | 旧形式の JSON の接頭辞（動画を使う変換） | 照合しない。末尾が `_{6 桁以上の数字}.json` のファイルをすべて読み、ヘッダの `video` には渡した動画ファイルの動画名を書く。複数の動画の JSON が混ざったディレクトリは、フレーム番号の重複で止める | 接頭辞を動画名と照合する: 接頭辞は解析したときの動画ファイルの名前で、改名・複写した動画では一致しない（実例 `camSony1_json_S_thr03/` の接頭辞 `camSony1`）。カメラ名が同じ別の現場・別の日の動画（`osaka-hosp1-cam05520126` と `tokyo-20261006-01-cam05520126`）の取り違えも防げない。接頭辞を検出してヘッダに書く: 動画ファイルを必ず渡すため、その名前で足りる（利用者と合意、2026-12-08。動画を使わない変換は ADR-11） |
| ADR-3 | JSON として読めないファイル | エラーで止め、出力を残さない | `postprocess_pink_id.py` のように空のフレームとして扱う: 変換で中身が変わり、元と一致しなくなる（`requirements.md` C-3） |
| ADR-4 | フレーム番号の桁数 | 6 桁以上（`\d{6,}`） | 6 桁固定: フレーム番号 1,000,000 以上（30fps で約 9.3 時間以降）の JSON を取りこぼす。ViTPose パイプラインは `:06d` で書くため 7 桁以上になる |
| ADR-5 | 失敗時の出力 | 削除する | 途中まで書いた出力を残す: 圧縮を終えたブロックまでは読めるため、変換が完了したものと区別できない |
| ADR-6 | 確認の方法 | 別の確認スクリプトで全フレームを突き合わせ、経過時間は M2 の取得済み経過時間の記録と照合する | 変換ツールに確認のオプションを付ける: 利用者の変換作業には不要で、変換ツール自身の誤りを同じコードで確認することになる |
| ADR-7 | 置き場所 | 変換ツールは `scripts/`（利用者が使う道具）、確認スクリプトは `{M3}/`（本マイルストーンの確認用） | 両方を `scripts/` に置く: 確認スクリプトは M2 の記録を前提とした実験用のコード |
| ADR-8 | 書き出し器の作成中の失敗の後始末 | `FileExistsError` 以外の例外なら出力先の通常ファイルを削除する（書き出し器の存在の検査を通った後にあるファイルは書き出し器が作ったもの） | 一時ディレクトリで書いて成功後に移す: 書き出し器の作成中の失敗の扱いは上記で足り、移動の失敗という別の失敗点が増える |
| ADR-9 | 旧形式の zip の指定方法 | 新しいオプション `--json-zip` を加え、`--json-dir` と排他にする | `--json-dir` に zip も渡せるようにする: オプションの名前（ディレクトリ）と渡すもの（zip）が食い違い、担当者が `--help` を読んで迷う。既存のオプションの意味を変えないこと（`requirements.md` C-7）にも合わない |
| ADR-10 | 指定 fps の書き方と値 | `fractions.Fraction` で読み、10 進数と分数を受け付ける。書いたとおりの有理数を使う | `59.94` を `60000/1001` に読み替える: 変換ツールが指定と違う値を黙って使うことになり、59.94 ちょうどを指定する手段がなくなる。10 進数だけを受け付ける: 60000/1001 を正確に書けない（`59.94` と書くと、フレーム番号 97,094 で経過時間が約 0.0016 秒ずれ、ずれはフレーム番号に比例して増える）。読み替えない代わりに、使った値を `fps source` の行に分数で表示する |
| ADR-11 | 動画を使わない変換のヘッダの `video` | 旧形式の JSON の接頭辞（全ファイルで 1 種類であることを確かめる） | `--video-name` で利用者に指定させる: 担当者が指定するものが増え、指定の誤りも起きうる。接頭辞は解析したときに渡した動画ファイルの名前で、動画名として使える。zip のファイル名から取る: 本番データの zip の名前は `{接頭辞}_json_pink_id.zip` のように、動画名の後に付いた語を含む |
| ADR-12 | 本番データの zip の変換結果の確認の方法 | 実験用の確認スクリプト `{M3}/verify_zip_conversion.py` を新しく作る | `verify_conversion.py` を使う: 動画と M2 の取得済み経過時間の記録を必須とし、本番データの zip には動画がない。`verify_conversion.py` を改修する: フェーズ B・C の確認の記録を変えることになる。担当者向けの確認ツール（`roadmap.md` M3b）を使う: M3b は M3 の完了の後に作るため、M3 の完了の判定に使えない |
| ADR-13 | zip の中の旧形式の JSON が複数のディレクトリにある場合 | エラーで止める | すべてのディレクトリの JSON をまとめて変換する: 別々の動画の結果を 1 つに混ぜうる。フレーム番号が重ならない場合は重複の検査で止まらない |
| ADR-14 | zip の中の JSON の読み方 | `zf.read(項目名)` で、フレーム番号の昇順に 1 つずつ読む | zip の先頭から順に読む: zip の中の並びがフレーム番号順である保証はない（本番データの zip は昇順だったが、それは作り方による）。zip は中央ディレクトリで項目の位置を引けるため、名前で読んでも先頭から読み直すことにならない |
| ADR-15 | fps が分からないときの書き方 | ヘッダの `fps` と各フレームレコードの `elapsed_sec` を `null` にする（キーは残す） | 推測した fps（たとえば 30）を書く: 誤っていても正しい値と区別できない。`fps` に 0 を書く: 値として読まれ、割り算で 0 除算になる。キーを省く: 読む側がキーの有無で分岐する必要があり、M4 の `in_header["fps"]` のような参照が失敗する |

## 9. 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-08 | 初版（M3 完了の承認まで。フェーズ A〜D 実施） |
| 2026-12-09 | ステップ 7 の差し戻し（`../investigation.md` イテレーション1）: 4.1 に `--json-zip`・`--fps`・`list_zip_frames`・`prefix_of`・`parse_fps`・`_sort_and_check` と `--help` の例を追加し、処理手順を 1〜9 に組み直した（既存の手順の内容は変えない）。正規表現にグループを 1 つ加えた。成功時の標準出力に 2 行を追加。4.3 確認スクリプト（zip）を追加。5 節にフェーズ E〜G、6 節に C13〜C23 を追加。ADR-9〜ADR-14 を追加。2.1・2.2・3 節・7 節を更新。担当者向けの確認ツールは、codex-24 の指摘で `roadmap.md` M3b に分けた（本書に含めない） |
| 2026-12-09 | ステップ 7 の差し戻し（`../investigation.md` イテレーション2）: fps なしの変換を追加。4.1 の CLI（`--video`/`--fps` を任意に）・epilog・処理手順 5・7・8・9・エラーハンドリング、4.3 の `--fps` の省略と `elapsed_null`、3 節の出力、5 節のフェーズ H〜J、6 節の C17・C23 の変更と C24・C25、ADR-15 を追加・変更 |
