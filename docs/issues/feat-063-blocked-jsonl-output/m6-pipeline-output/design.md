# feat-063 M6 機能設計書: ViTPose パイプラインの新形式出力

用語は `requirements.md` 2 節（と、そこから参照する M3c の `requirements.md` 2 節）の定義に従う。

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.1 引数、7.3 手順 9・10 |
| FR-002 | 4.2〜4.4、5.2 `check-clip`・5.3 `check-full`・5.4 `check-split`、7.3 |
| FR-003 | 4.2〜4.4、5.2 `check-clip`、7.3 |
| FR-004 | 7.3 手順 1〜6 |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 内容 |
|---|---|---|
| `scripts/run_halpe26_pipeline_yolo11.py` | 変更 | 本書 4 節 |
| `docs/issues/feat-063-blocked-jsonl-output/m6-pipeline-output/verify_m6.py` | 新規 | 確認スクリプト（本書 5 節） |
| `docs/issues/feat-063-blocked-jsonl-output/m6-pipeline-output/check_result.txt` | 新規 | 確認の出力（7.3） |
| `tests/results/feat-063_test_result.txt` | 上書き | 自動テストの全件実行の結果（7.2） |

上記以外のファイルは変更しない。実行の出力は git 管理外の `experiments/results/feat-063-m6/` に置く。

### 2.2 依存関係

- 本スクリプトは `scripts/pose_zip.py` の `PoseZipWriter` を import する（既存の `merge_halpe26` などと同じく、`sys.path.insert(0, os.path.dirname(__file__))` の後で import する）
- `verify_m6.py` は `scripts/pose_zip.py`（`PoseZipReader`）・`cv2`・標準ライブラリを使う。`scripts/` を `sys.path` の先頭に加えてから `pose_zip` を import する（パスは `verify_m6.py` の位置から `../../../../scripts` を `os.path.abspath` で求める）

## 3. 技術スタック

改修前と同じ（Python 3.10.16、OpenCV、ultralytics、MMPose）。新たなライブラリを導入しない。

## 4. 本スクリプトの変更

変更は次の 4.1〜4.4 だけとする。ほかの行は変えない。

### 4.1 import と引数

1. `from pose_accel import accelerate_pose_model` の次の行に `from pose_zip import PoseZipWriter` を加える
2. `parse_args` の `--mode` の `add_argument` の直後に次を加える

```python
parser.add_argument('--json-format', type=str, default='zip',
                    choices=['zip', 'dir'],
                    help='JSON output format: zip (default; {out-dir}/{video}_zip/, '
                         'one JSON per frame in zip files) or dir (one file per frame '
                         'in {out-dir}/{video}_json/) (feat-063)')
```

3. `main` の `print(f'Output mode: {args.mode}')` の直後に、`do_json` が真のときだけ `print(f'JSON format: {args.json_format}')` を加える

### 4.2 出力先の準備（`# 4. Create output targets`）

`json_dir = None` の次の行に `zip_writer = None` を加え、`if do_json:` のブロックを次に置き換える。

```python
if do_json:
    if args.json_format == 'dir':
        json_dir = os.path.join(args.out_dir, f'{video_stem}_json')
        os.makedirs(json_dir, exist_ok=True)
    else:
        json_dir = os.path.join(args.out_dir, f'{video_stem}_zip')
        zip_fps = float(fps) if fps > 0 else None
        zip_writer = PoseZipWriter(json_dir, video_stem, zip_fps, overwrite=True)
```

- `'dir'` の分岐は改修前のブロックと同じ 2 行
- `PoseZipWriter` は区切りフレーム数を渡さない（既定 36,000）。`overwrite=True` で、同じ動画の既存の新形式の zip と書き込み中の zip を削除してから書く（`requirements.md` FR-002 の再実行）

### 4.3 フレームループ

1. `ret, frame = cap.read()` の後の `if not ret:` / `break` の直後に、次の 1 行を加える（取得経過時間。`requirements.md` 2 節）

```python
elapsed_sec = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
```

2. `# 5f. JSON output` の中の、`json_path = ...` と `with open(json_path, 'w') as f:` / `json.dump(openpose_dict, f)` の 3 行を次に置き換える（`openpose_dict` を作るまでの行は変えない）

```python
if zip_writer is not None:
    zip_writer.write(frame_idx, elapsed_sec, openpose_dict)
else:
    json_path = os.path.join(json_dir, f'{video_stem}_{frame_idx:06d}.json')
    with open(json_path, 'w') as f:
        json.dump(openpose_dict, f)
```

### 4.4 終了処理

1. `# 6. Release` の `if writer is not None:` / `writer.release()` の直後に、次を加える

```python
if zip_writer is not None:
    zip_writer.close()
```

2. 最後の `if do_json:` / `print(f'Saved {frame_idx} JSON files to {json_dir}')` を次に置き換える

```python
if do_json:
    if zip_writer is not None:
        print(f'Saved {frame_idx} frames to {json_dir} (zip)')
    else:
        print(f'Saved {frame_idx} JSON files to {json_dir}')
```

- 処理の途中で例外が出た場合、`zip_writer.close()` は呼ばれず、書き込み中の zip が残る（`requirements.md` 5 節の信頼性。`try` / `finally` で閉じない。閉じると途中までの出力が完全な出力に見えるため）

### 4.5 境界条件

| 条件 | 振る舞い |
|---|---|
| `--mode video` | `do_json` が偽のため、`zip_writer` も `json_dir` も作らない（改修前と同じ） |
| 動画から 1 フレームも読めない | `PoseZipWriter` は zip を作らず、出力ディレクトリ `{動画の stem}_zip/` だけが空で残る。`Saved 0 frames ...` と表示する |
| `CAP_PROP_FPS` が 0 以下 | 公称 fps を `None` として書く（4.2） |
| 出力先に同じ動画の新形式の zip がある | 削除してから書く（4.2） |
| 出力先に `{動画の stem}_json/` がある（旧形式出力の過去の結果） | zip 出力では触らない |

## 5. 確認スクリプト `verify_m6.py`

`docs/issues/feat-063-blocked-jsonl-output/m6-pipeline-output/verify_m6.py`。サブコマンドを 4 つ持つ（`check-split` は 2026-12-10 の差し戻しで追加）。各チェックは 1 行 `PASS {ID} {内容}` または `FAIL {ID} {内容}: {理由}` を標準出力に書く。最後に `ALL PASS` または `SOME FAILED` を書き、すべて PASS なら終了コード 0、そうでなければ 1 で終わる。

### 5.1 `make-clip`

引数: `--src`（入力動画）、`--dst`（出力動画）、`--frames`（int）

手順: `--src` を `cv2.VideoCapture` で開き、先頭から `--frames` フレームを読み、`cv2.VideoWriter(dst, cv2.VideoWriter_fourcc(*'mp4v'), 入力の CAP_PROP_FPS, (幅, 高さ))` に書く。`--dst` の親ディレクトリがなければ作る。`--frames` フレームを読めなかったら標準エラーにメッセージを書いて終了コード 1。書いた後に `--dst` を開き直し、`CAP_PROP_FRAME_COUNT` と、`read()` で読めたフレーム数を `frames={n} readable={m}` と表示する。

### 5.2 `check-clip`

引数: `--video`（確認用クリップ）、`--before`（改修前のスクリプトの `--out-dir`）、`--after-dir`（改修後 `--json-format dir` の `--out-dir`）、`--after-zip`（改修後の既定の `--out-dir`）、`--pink`（`postprocess_pink_id.py` の `--out-dir`）

`stem` は `--video` のファイル名から拡張子を除いたもの。`N` は `--video` を `cv2.VideoCapture` で先頭から `read()` して読めたフレーム数。同じ読み出しで、各フレームの取得経過時間（`read()` 成功直後の `CAP_PROP_POS_MSEC / 1000.0`）をリストに記録する。

| ID | 対応 | 内容 |
|---|---|---|
| K1 | FR-003-1 | `{before}/{stem}_json/` と `{after-dir}/{stem}_json/` のファイル名の集合が一致し、要素数が `N`。各ファイルのバイト列が一致する |
| K2 | FR-003-3 | `{after-dir}/{stem}_zip` が存在しない |
| K3 | FR-002-1 | `{after-zip}/{stem}_zip/` の中のファイルがすべて名前 `.zip` で終わり、`.zip.tmp` がない。`{after-zip}/{stem}_json` が存在しない |
| K4 | FR-002-2 | `PoseZipReader({after-zip}/{stem}_zip)` の `iter_frames()` の `frame_idx` の列が `list(range(N))` と一致する |
| K5 | FR-002-3 | 各フレームレコードから `frame_idx` と `elapsed_sec` を除いた dict が、`{before}/{stem}_json/{stem}_{frame_idx:06d}.json` を `json.load` した dict と `==` |
| K6 | FR-002-4 | 読み出し器の `video_name == stem`、`fps == cv2.VideoCapture(video).get(cv2.CAP_PROP_FPS)` |
| K7 | FR-002-5 | 各フレームレコードの `elapsed_sec` が、記録した取得経過時間の同じフレーム番号の値と `==`。各 zip について、フレームのエントリ名の 8 桁の数字とそのレコードの `frame_idx` が一致する（`zipfile` で各エントリを読んで確かめる） |
| K8 | FR-003-2 | `{pink}` の中の名前が `.json` で終わるファイルの数が `N` |

K1 と K5 で一致しないものがあれば、最初の 1 件のファイル名（フレーム番号）を理由に書く。

### 5.3 `check-full`

引数: `--video`、`--zip-dir`、`--expect-frames`（int）、`--expect-zip`（期待する zip のファイル名）

| ID | 対応 | 内容 |
|---|---|---|
| F1 | FR-002-6 | `--zip-dir` の中のファイルが `--expect-zip` の 1 個だけ |
| F2 | FR-002-6 | 読み出し器の `iter_frames()` の `frame_idx` の列が `list(range(expect-frames))` |
| F3 | FR-002-6 | 読み出し器の `fps` が `cv2.VideoCapture(video).get(cv2.CAP_PROP_FPS)` と `==`、`video_name` が `--video` の stem |

### 5.4 `check-split`（FR-002-8）

引数: `--video`、`--zip-dir`、`--frames-per-zip`（int）

`stem` は `--video` のファイル名から拡張子を除いたもの。`P` は `--frames-per-zip`。`N` は `--video` を `cv2.VideoCapture` で先頭から `read()` して読めたフレーム数で、同じ読み出しで各フレームの取得経過時間（`read()` 成功直後の `CAP_PROP_POS_MSEC / 1000.0`）をリストに記録する。期待する zip の一覧は、k = 0, 1, …, ⌈N / P⌉ − 1 について `(a, b) = (P×k, min(P×(k+1), N) − 1)` とし、名前 `f"{stem}_{a:08d}-{b:08d}.zip"` とする。

| ID | 内容 |
|---|---|
| S1 | `--zip-dir` の中のファイル名の集合が、期待する zip の名前の集合と一致する（ほかのファイル・`.zip.tmp` がない） |
| S2 | 期待する各 zip について、`zipfile` で `f"{stem}_{a:08d}/header.json"` を読み、`json.loads` の結果が `{"video": {"name": stem, "fps": CAP_PROP_FPS}, "zip": {"first_frame": a, "last_frame": b}}` と `==` |
| S3 | 期待する各 zip のエントリ数（`len(namelist())`）が `b − a + 2` |
| S4 | `PoseZipReader(--zip-dir)` の `iter_frames()` の `frame_idx` の列が `list(range(N))` と一致する |
| S5 | S4 の各フレームレコードの `elapsed_sec` が、記録した取得経過時間の同じフレーム番号の値と `==` |

一致しないものがあれば、最初の 1 件（zip の名前またはフレーム番号）を理由に書く。最後に `N`、zip の数、zip の合計バイト数を 1 行 `info N={N} zips={個数} bytes={合計}` で書く（判定には使わない）。

## 6. ログ・デバッグ設計

本スクリプトの表示は 4.1・4.4 のとおり（`JSON format: ...`、`Saved ... (zip)`）。それ以外の表示は変えない。

## 7. テスト

### 7.1 自動テスト

本スクリプトは import 時に GPU の設定とモデルのライブラリを読み込むため、自動テストは追加しない。zip の書き出しそのものは M3c の自動テスト（`tests/scripts/test_pose_zip.py`）で確認済み。

### 7.2 自動テストの全件実行

リポジトリのルートで `uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1` を実行し、終了コード 0、集計行が `32 passed` で `failed`・`error`・`skipped` を含まないことを確認する。

### 7.3 実データでの確認

リポジトリのルートで、次の順に実行する。`R=experiments/results/feat-063-m6`、`V=docs/issues/feat-063-blocked-jsonl-output/m6-pipeline-output/verify_m6.py` とする。各コマンドの標準出力と標準エラーを `$R/logs/{手順番号}.log` に保存する（`mkdir -p $R/logs`）。**手順 1・2 は本スクリプトを変更する前に行う**（改修前のスクリプトの出力を得るため）。`$R` が既にある場合は、実行前に削除する。

| 手順 | 時点 | コマンド |
|---|---|---|
| 1 | 変更前 | `uv run python $V make-clip --src testdata/camSony1_S.mp4 --dst $R/clip/camSony1_S_clip30.mp4 --frames 30` |
| 2 | 変更前 | `uv run python scripts/run_halpe26_pipeline_yolo11.py --video $R/clip/camSony1_S_clip30.mp4 --out-dir $R/before --device cpu --mode json` |
| 3 | — | 本書 4 節のとおり本スクリプトを変更する |
| 4 | 変更後 | `uv run python scripts/run_halpe26_pipeline_yolo11.py --video $R/clip/camSony1_S_clip30.mp4 --out-dir $R/after_dir --device cpu --mode json --json-format dir` |
| 5 | 変更後 | `uv run python scripts/run_halpe26_pipeline_yolo11.py --video $R/clip/camSony1_S_clip30.mp4 --out-dir $R/after_zip --device cpu --mode json` |
| 6 | 変更後 | `uv run python scripts/postprocess_pink_id.py --video $R/clip/camSony1_S_clip30.mp4 --json-dir $R/after_dir/camSony1_S_clip30_json --out-dir $R/pink --no-visualize` |
| 7 | 変更後 | `uv run python $V check-clip --video $R/clip/camSony1_S_clip30.mp4 --before $R/before --after-dir $R/after_dir --after-zip $R/after_zip --pink $R/pink` |
| 8 | 変更後 | `uv run python scripts/run_halpe26_pipeline_yolo11.py --video testdata/camSony1_S.mp4 --out-dir $R/full_gpu --mode json` の後に `uv run python $V check-full --video testdata/camSony1_S.mp4 --zip-dir $R/full_gpu/camSony1_S_zip --expect-frames 900 --expect-zip camSony1_S_00000000-00000899.zip` |
| 9 | 変更後 | `uv run python scripts/run_halpe26_pipeline_yolo11.py --help` の出力に `--json-format {zip,dir}` を含むこと。`uv run python scripts/run_halpe26_pipeline_yolo11.py --video $R/clip/camSony1_S_clip30.mp4 --out-dir $R/bad --json-format foo` の終了コードが 2 であること |
| 10 | 変更後 | `uv run python scripts/run_halpe26_pipeline_yolo11.py --video $R/clip/camSony1_S_clip30.mp4 --out-dir $R/video_only --mode video` の後、`$R/video_only` に `camSony1_S_clip30_zip` と `camSony1_S_clip30_json` がなく、`vis_halpe26_camSony1_S_clip30.mp4` があること |

- 手順 1 の表示が `frames=30 readable=30` でなければ中断して報告する
- 手順 7 と 8 の `verify_m6.py` の出力、手順 9・10 の確認結果（各 1 行 `PASS`/`FAIL`）を `docs/issues/feat-063-blocked-jsonl-output/m6-pipeline-output/check_result.txt` にまとめる（手順番号の見出しを付けて、この順に書く）
- 合格: 手順 7 と 8 が `ALL PASS`、手順 9・10 が PASS
- 手順 7 の K1 または K5 が FAIL の場合は、`requirements.md` FR-004 基準 2 のとおり、回避策を取らずに中断して報告する

#### 手順 11（2026-12-10 の差し戻しで追加。`investigation.md` イテレーション4）

手順 1〜10 は完了済みで、やり直さない（`$R` を削除しない）。本イテレーションでは手順 11 だけを行う。

1. `verify_m6.py` に 5.4 の `check-split` を加える（既存のサブコマンドは変えない）
2. リポジトリのルートで次を実行する。処理に数時間かかるため、`nohup` でバックグラウンドに実行し、標準出力と標準エラーを `$R/logs/11.log` に保存する。開始と終了の時刻を記録する

```bash
uv run python scripts/run_halpe26_pipeline_yolo11.py --video experiments/input/camSony1_L.mp4 --out-dir $R/full_L --mode json
```

3. 終了コードが 0 で、`11.log` の最後に `Saved 321239 frames to $R/full_L/camSony1_L_zip (zip)` があることを確かめる（違えば中断して報告する）
4. 次を実行し、出力を `$R/logs/11_check.log` に保存する

```bash
uv run python $V check-split --video experiments/input/camSony1_L.mp4 --zip-dir $R/full_L/camSony1_L_zip --frames-per-zip 36000
```

5. `check_result.txt` の末尾に「## 手順 11」の見出しを付けて、手順 4 の出力と、手順 2 の開始・終了の時刻を追記する（既存の手順 7〜10 の部分は変えない）

- 合格: 手順 4 の出力が `ALL PASS`
- 期待する zip は 9 個（`camSony1_L_00000000-00035999.zip` 〜 `camSony1_L_00288000-00321238.zip`）

## 8. 設計判断の記録（ADR）

| ID | 採用 | 却下案と理由 |
|---|---|---|
| ADR-1 | 既定は `zip`（`requirements.md` D-1） | 既定を `dir`: 付け忘れで 1 フレーム 1 ファイルが出る |
| ADR-2 | 再実行では同じ動画の zip を削除してから書く（`overwrite=True`） | 既存の出力があればエラーにする案: 改修前の旧形式出力は黙って上書きしており、使い方が変わる |
| ADR-3 | 例外で止まったときは `close()` しない | `try` / `finally` で閉じる案: 途中までの出力が完全な出力に見える（`roadmap.md` 前提 A5） |
| ADR-4 | 内容の比較は CPU で、確認用クリップ（30 フレーム）で行う | GPU で比べる案: 実行ごとに値の最下位桁が揺れることがあり、書き出し方の違いと区別できない。全フレームを CPU で処理する案: 時間がかかる。GPU の実行は全体の構造の確認（手順 8）にだけ使う |
| ADR-5 | 自動テストを追加しない | 本スクリプトを import するテスト: import 時に GPU の設定とモデルのライブラリを読み込み、テストが重くなる。書き出しは M3c で確認済み |

## 9. 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-10 | 初版（人レビュー承認） |
| 2026-12-10 | ステップ 7 の差し戻し（`investigation.md` イテレーション4）: 既定の区切りフレーム数での分割の確認として、5.4 `check-split` と 7.3 手順 11（`camSony1_L` 全体）を追加 |
