# feat-063 M5 機能設計書: `visualize_patient_video.py` の新形式対応

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.1 改修（入力を開く・処理ループ）、5 実施手順（フェーズ A・C）、6 テスト（V1〜V3） |
| FR-002 | 4.1 改修（解析できないフレーム）、6 テスト（V1） |
| FR-003 | 4.1 改修（エラーハンドリング）、6 テスト（V4〜V6） |
| FR-004 | 4.1 改修（変えない部分）、6.2 実行 |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 | 作成・変更する者 |
|---|---|---|---|
| `scripts/visualize_patient_video.py` | 変更 | 入力の読み込み（4.1） | 実装者（フェーズ B） |
| `tests/scripts/test_visualize_patient_video.py` | 新規 | 改修後の自動テスト（6 節） | 実装者（フェーズ B） |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果 | 実装者（フェーズ B） |
| `docs/issues/feat-063-blocked-jsonl-output/m5-visualize/check_result.txt` | 新規 | 実データでの確認の記録（5 節） | Claude Code 本体（フェーズ A・C） |
| `experiments/results/feat-063-m5/` 配下 | 新規（git 管理外） | 実データでの確認の入出力 | 各コマンド |

上記以外のファイルは変更しない（`scripts/pose_zip.py`・`scripts/postprocess_pink_id.py` も変更しない。`requirements.md` C-2・C-3）。以下、`docs/issues/feat-063-blocked-jsonl-output/m5-visualize/` を `{M5}`、`experiments/results/feat-063-m5` を `{R}`、`experiments/results/feat-063-m4` を `{R4}` と書く。

### 2.2 依存関係

- 改修後の本スクリプトは、改修前の import から `import json` と `import re` を削除し（4.1 で使わなくなる）、`import zipfile` を加える（`import time` の次の行）。`from merge_halpe26 import HALPE26_SKELETON  # noqa: E402` の次の行に `from pose_zip import PoseZipReader  # noqa: E402` を加える（`pose_zip` は同じ `scripts/` にあり、改修前の `sys.path.insert(0, os.path.dirname(__file__))` で import できる）
- `tests/scripts/test_visualize_patient_video.py` は `json`・`os`・`sys`・`zipfile`・`pathlib.Path`・`cv2`・`numpy`・`pytest`・`pose_zip`・`visualize_patient_video` を import する。`tests/scripts/pytest.ini` の `pythonpath = ../../scripts` で import できる（`pytest.ini` は変更しない）

## 3. 技術スタック・入出力

- Python 3.10.16（uv 仮想環境）、opencv-python 4.13.0.92、numpy（既存）、pytest 9.2.0、`zip` コマンド（`/usr/bin/zip`、既存）、`md5sum`（coreutils、既存）。新たなライブラリは導入しない
- 実行はすべてリポジトリのルートで `uv run python ...` / `uv run pytest ...` で行う

実データでの確認（フェーズ A・C）の入出力（`requirements.md` C-4）。共通のオプション `OPTS` = `--id-type pink_id --mode all --draw-start 100000 --draw-end 102999`:

| 種別 | パス | 形式 |
|---|---|---|
| 入力（動画） | `experiments/input/camSony1_L.mp4` | MP4。公称 30.0 fps、321,239 フレーム |
| 入力（旧形式のディレクトリ） | `{R4}/old/camSony1_L_json_pink_id/` | 321,239 ファイル。名前 `camSony1_L_{6 桁}.json` |
| 入力（旧形式の zip） | `{R}/input/camSony1_L_json_pink_id.zip` | 上のディレクトリを `zip -r` で zip にしたもの（フェーズ A で作る。中のエントリは `camSony1_L_json_pink_id/camSony1_L_{6 桁}.json`） |
| 入力（新形式の zip） | `{R4}/from_old/camSony1_L_json_pink_id/` | 新形式の zip 9 個 |
| 出力（改修前、旧形式のディレクトリ） | `{R}/before/vis_pink_id_all_camSony1_L.mp4` | 確認動画（フェーズ A） |
| 出力（改修後、旧形式のディレクトリ） | `{R}/after_dir/vis_pink_id_all_camSony1_L.mp4` | 確認動画（フェーズ C） |
| 出力（改修後、旧形式の zip） | `{R}/after_oldzip/vis_pink_id_all_camSony1_L.mp4` | 確認動画（フェーズ C） |
| 出力（改修後、新形式の zip） | `{R}/after_new/vis_pink_id_all_camSony1_L.mp4` | 確認動画（フェーズ C） |
| 出力 | `{R}/before.log`・`{R}/after_dir.log`・`{R}/after_oldzip.log`・`{R}/after_new.log` | 実行時の標準出力 |

## 4. 各機能の詳細設計

### 4.1 `scripts/visualize_patient_video.py` の改修（FR-001〜FR-004）

改修は次の項目に限る。ここに書かない部分（定数、色、描画関数 `get_color_for_mode`・`filter_people`・`draw_skeleton`・`build_debug_label`・`draw_person`・`draw_frame_number`、ほかのオプション、表示、確認動画の書き込み、進捗表示）は変えない（`requirements.md` C-5、FR-004）。`main()` のシグネチャ（引数なし）も変えない。

#### 削除する関数

`# ---------------- JSON helpers ----------------` の見出し行と、関数 `detect_json_stem`・`load_frame_json` を削除する（4.1 の処理で使わなくなる。本リポジトリでほかに使っているところはない）。

#### CLI

| オプション | 変更 | 変更前の help | 変更後の help |
|---|---|---|---|
| `--json-dir` | help だけ | `Input JSON directory` | `Input JSON: a directory of zip files, a directory of JSON files, or a zip of an old JSON directory` |

オプション名・`required=True` は変えない。

#### 処理手順（`main` の改修後の流れ。改修前の行との対応を付ける）

1. 引数の解析と `debug_flags` の組み立て（改修前のまま）
2. **入力の存在の確認**（改修前の `if not os.path.isdir(args.json_dir):`）: 条件を `if not os.path.exists(args.json_dir):` に替える。表示 `ERROR: JSON directory not found: {args.json_dir}` と `sys.exit(1)` は改修前のまま（`requirements.md` FR-003 基準 1）
3. **入力を開く**（手順 2 の直後、`cap = cv2.VideoCapture(args.video)` の前に加える）:

   ```
   def on_bad_json(name: str, n: int) -> None:
       print(f"WARNING: Failed to parse {os.path.join(args.json_dir, name)}")

   try:
       reader = PoseZipReader(args.json_dir, on_bad_json=on_bad_json)
   except (ValueError, OSError, zipfile.BadZipFile) as e:
       print(f"ERROR: Cannot read input {args.json_dir}: {e}")
       sys.exit(1)
   ```

   確認動画（`cv2.VideoWriter`）を作る前に終了するので、確認動画のファイルは作られない（`requirements.md` FR-003 基準 2・3）。`on_bad_json` が返した後、読み出し器は空のフレームレコード（`people` が空）を返す（M4b の `design.md` 4.1）。（コードは意図の伝達のためのもの。同じ動作なら書き方は問わない。以下も同じ）
4. 動画を開く・確認動画を作る（改修前のまま）
5. 改修前の `json_stem = detect_json_stem(args.json_dir)` の行を削除する
6. 表示（`Video: ...` から `Output: ...` まで）は改修前のまま
7. 改修前の `if args.draw_start > 0: cap.set(...)`、`frame_idx = args.draw_start`、`start_time = time.time()` のまま。その直後に次を加える:

   ```
   records = reader.iter_frames(
       start=args.draw_start, end=None if draw_end == -1 else draw_end
   )
   next_rec = next(records, None)
   ```

8. **ループの中のフレームレコードの取り出し**（改修前の `json_path = os.path.join(...)` と `people = load_frame_json(json_path)` の 2 文）を次に替える:

   ```
   if next_rec is not None and next_rec["frame_idx"] == frame_idx:
       people = next_rec.get("people", [])
       next_rec = next(records, None)
   else:
       people = []
   ```

   読み出し器は `--draw-start` 以上のフレーム番号を昇順に返すので、`next_rec["frame_idx"]` が `frame_idx` より小さくなることはない。入力にないフレームは `people = []`（改修前の `load_frame_json` がファイルのない場合に `[]` を返したのと同じ。`requirements.md` FR-001 基準 2）。解析できないフレームは、読み出し器が空のフレームレコードを返すので `people = []` になる（FR-002 基準 2）。`filter_people` 以降のループの処理は改修前のまま
9. **後始末**（改修前の `cap.release()`・`writer.release()` の次の行）: `reader.close()` を加える
10. 処理時間とサマリの表示（改修前のまま）

#### エラーハンドリング

| 誤り | 検出 | 動作 | 確認動画 |
|---|---|---|---|
| 入力が存在しない | 手順 2 | `ERROR: JSON directory not found: ...`（改修前の文言）、`sys.exit(1)` | 作らない |
| 入力を開けない（フレームファイルも zip もないディレクトリ、接頭辞が 2 種類以上、同じフレーム番号が 2 つ以上、新形式の zip とフレームファイルの混在、壊れた zip、新形式の zip のファイルを直接指定） | 手順 3 | `ERROR: Cannot read input ...`、`sys.exit(1)` | 作らない |
| 動画を開けない | 手順 4 | 改修前のまま | 作らない |
| 解析できないフレーム | 手順 8（読み出し器が `on_bad_json` を呼ぶ） | `WARNING: Failed to parse {パス}` を表示し、人物を描かずに続ける | 書く |
| 解析できた JSON が dict でない、処理中の I/O エラー | 手順 8（読み出し器の例外） | 例外のまま終了する（改修前も `load_frame_json` の `data.get` で例外になっていた） | 途中まで書いたものが残る（改修前と同じ） |

#### 境界条件

- 描画範囲に入力のフレームレコードが 1 つもない: すべてのフレームで `people = []` になり、フレーム番号だけを描いた確認動画を書く（改修前と同じ）
- `--draw-end` が動画のフレーム数以上: 動画を読み終えた時点で終わる（改修前と同じ）

## 5. 実施手順

| フェーズ | 内容 | 実施者 |
|---|---|---|
| A | **基準実行**（改修前の本スクリプトで行う。フェーズ B より前に行うこと。利用者の承認は `requirements.md` / `design.md` の人レビューで得る）。リポジトリのルートで、(1) `mkdir -p {R}/input {R}/before`、(2) `(cd {R4}/old && zip -r -q ../../feat-063-m5/input/camSony1_L_json_pink_id.zip camSony1_L_json_pink_id)`、(3) `uv run python scripts/visualize_patient_video.py --video experiments/input/camSony1_L.mp4 --json-dir {R4}/old/camSony1_L_json_pink_id --out-dir {R}/before OPTS > {R}/before.log 2>&1` を実行し、(3) の終了コードが 0 で `{R}/before/vis_pink_id_all_camSony1_L.mp4` ができたことを確認する | Claude Code 本体 |
| B | 4.1 のとおり本スクリプトを改修し、`tests/scripts/test_visualize_patient_video.py`（6 節）を作る。`uv run pytest tests/scripts -v` の全件合格を確認し、結果を `tests/results/feat-063_test_result.txt` に上書き保存する（6.2） | 実装者（Sonnet サブエージェント） |
| C | **改修後の実データでの実行**。リポジトリのルートで、`mkdir -p {R}/after_dir {R}/after_oldzip {R}/after_new` の後、(1) `--json-dir {R4}/old/camSony1_L_json_pink_id --out-dir {R}/after_dir`、(2) `--json-dir {R}/input/camSony1_L_json_pink_id.zip --out-dir {R}/after_oldzip`、(3) `--json-dir {R4}/from_old/camSony1_L_json_pink_id --out-dir {R}/after_new` のそれぞれで `uv run python scripts/visualize_patient_video.py --video experiments/input/camSony1_L.mp4 {上の 2 つ} OPTS > {R}/{after_dir・after_oldzip・after_new}.log 2>&1` を実行する（終了コード 0 を確認する）。`md5sum {R}/before/vis_pink_id_all_camSony1_L.mp4 {R}/after_dir/vis_pink_id_all_camSony1_L.mp4 {R}/after_oldzip/vis_pink_id_all_camSony1_L.mp4 {R}/after_new/vis_pink_id_all_camSony1_L.mp4` の出力と、4 つのログの `Total frames`・`Processing time` の行を `{M5}/check_result.txt` に書く。判定: 4 つの MD5 がすべて同じなら合格（`requirements.md` FR-001 基準 4・5）。合格を案件の `README.md` に記録し、利用者の手動テスト（ステップ 7）に進む | Claude Code 本体 |

MD5 が 1 つでも違えば、その場で直さずに中断し、原因を調べて報告する（`CLAUDE.md`「ロードマップの改訂（再計画）」）。本マイルストーンは数値の閾値で判定する項目を持たない（一致の確認だけ）ため、`experiment_log.md` は作らない。

## 6. テスト

### 6.1 テストケース（`tests/scripts/test_visualize_patient_video.py`）

共通の準備（`tmp_path` に作る。ヘルパー関数にまとめる）:

- **合成動画** `{tmp}/cam01.mp4`: `tests/scripts/test_postprocess_pink_id.py` の `make_video` と同じ（10 フレーム、64×64、30.0 fps、mp4v）。このファイルに同じ関数を定義する（テストファイル間で import しない）
- **フレーム辞書** `frame_dict()`: `{"version": 1.3, "people": [人物 A, 人物 B]}`。人物 A は `{"person_id": [-1], "pose_keypoints_2d": [0.0] * 78, "bbox": [8.0, 8.0, 24.0, 24.0], "bbox_score": 0.9, "pink_id": 1}`、人物 B は `{"person_id": [-1], "pose_keypoints_2d": [0.0] * 78, "bbox": [40.0, 40.0, 56.0, 56.0], "bbox_score": 0.8, "pink_id": -1}`
- **フレーム**: `FRAMES = [0, 1, 2, 3, 5, 6, 7, 8, 9]`（4 がない）。解析できないフレームは 2（中身 `"{broken"`）
- **3 つの入力**（関数 `make_input(tmp_path, kind)` が作り、`--json-dir` に渡すパスと、フレーム 2 のエントリ名・ファイル名を返す）:
  - `new`: `with pose_zip.PoseZipWriter(str(tmp_path / "in" / "cam01_zip"), "cam01", 30.0) as w:` で `FRAMES` の各 `i` について `w.write(i, i / 30.0, frame_dict())` を書いた後、`{tmp}/in/cam01_zip/cam01_00000000-00000009.zip` のエントリ `cam01_00000000/cam01_00000002.json` の中身を `"{broken"` に替える（M4b の `design.md` 6.1 の `break_new_entry` と同じ処理。このファイルに同じ関数を定義する）。パスは `{tmp}/in/cam01_zip`、名前は `cam01_00000000/cam01_00000002.json`
  - `old_zip`: `zipfile.ZipFile(tmp_path / "cam01_json.zip", "w")` に、`FRAMES` の各 `i` について `cam01_json/cam01_{i:06d}.json` の名前で、`i == 2` なら `"{broken"`、そうでなければ `json.dumps(frame_dict())` を書く。パスは `{tmp}/cam01_json.zip`、名前は `cam01_json/cam01_000002.json`
  - `old_dir`: `{tmp}/cam01_json/` に、`FRAMES` の各 `i` について `cam01_{i:06d}.json` に同じ中身を書く。パスは `{tmp}/cam01_json`、名前は `cam01_000002.json`
- **描画の記録**: `events = []` とし、`monkeypatch.setattr(visualize_patient_video, "draw_frame_number", 記録関数 1)` と `monkeypatch.setattr(visualize_patient_video, "draw_person", 記録関数 2)` をする。記録関数 1 は `events.append(("frame", frame_idx))` の後に元の `draw_frame_number` を呼ぶ。記録関数 2 は `events.append(("person", person["bbox"][0], person["pink_id"]))` の後に元の `draw_person` を呼ぶ（引数は元の関数と同じものを受けて渡す）
- **実行**: `monkeypatch.setattr(sys, "argv", ["visualize_patient_video.py", ...引数])` の後に `visualize_patient_video.main()` を呼ぶ。`sys.exit` は `pytest.raises(SystemExit)` で受け、`.value.code` を見る。標準出力は `capsys` で読む
- 共通の引数 `COMMON(tmp)` = `--video {tmp}/cam01.mp4 --out-dir {tmp}/out --id-type pink_id --mode all`。確認動画のパスは `{tmp}/out/vis_pink_id_all_cam01.mp4`
- 「描画の期待値」`expected_events(frames)`: `frames` の各 `f` について `("frame", f)` を加え、`f` が `{0, 1, 3, 5, 6, 7, 8, 9}` にあれば続けて `("person", 8.0, 1)` と `("person", 40.0, -1)` を加えた list

| ID | 要求 | 入力・引数 | 期待結果 |
|---|---|---|---|
| V1 | FR-001-1〜3、FR-002-1〜3 | `pytest.mark.parametrize("kind", ["new", "old_zip", "old_dir"])`。`make_input` のパスを `--json-dir` に、`COMMON` | 正常終了（例外なし）。`events == expected_events(range(10))`（フレーム 2 と 4 は人物なし）。標準出力の行のうち `WARNING: ` で始まるものが `[f"WARNING: Failed to parse {os.path.join(パス, 名前)}"]` と一致する。確認動画の `CAP_PROP_FRAME_COUNT` が 10 |
| V2 | FR-001-5 | `kind` の parametrize は V1 と同じ。V1 の引数に `--draw-start 3 --draw-end 6` | 正常終了。`events == expected_events([3, 4, 5, 6])`。標準出力に `WARNING: ` で始まる行がない（フレーム 2 は描画範囲の外で読まない）。確認動画の `CAP_PROP_FRAME_COUNT` が 4 |
| V3 | FR-001-4 | 1 つのテストの中で、`new`・`old_zip`・`old_dir` の 3 つの入力をそれぞれ別の `tmp_path` の下のディレクトリ（`tmp_path / kind`）に作り（合成動画もそれぞれに作る）、それぞれ `COMMON`（`{tmp}` は `tmp_path / kind`）で実行する。実行ごとに `events` を空にして記録する | 3 回の `events` がすべて等しい |
| V4 | FR-003-1・3 | 入力を作らない（合成動画は作る）。`--json-dir {tmp}/none`、`COMMON` | `SystemExit` の `code` が 1。標準出力に `ERROR: JSON directory not found: {tmp}/none` の行がある。`{tmp}/out/vis_pink_id_all_cam01.mp4` がない |
| V5 | FR-003-2・3 | `{tmp}/mixed/` に `cam01_000000.json` と `cam02_000001.json`（中身はどちらも `json.dumps(frame_dict())`）を作る。`--json-dir {tmp}/mixed`、`COMMON` | `SystemExit` の `code` が 1。標準出力に `ERROR: Cannot read input` で始まる行がある。確認動画がない |
| V6 | FR-003-2・3 | `{tmp}/empty/` を空のディレクトリとして作る。`--json-dir {tmp}/empty`、`COMMON` | `SystemExit` の `code` が 1。標準出力に `ERROR: Cannot read input` で始まる行がある。確認動画がない |

### 6.2 実行と結果の保存

```
uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1
```

終了コード 0、集計行が `70 passed` で `failed`・`error`・`skipped` を含まないことを確認する。内訳: M4b までの 60 件（`postprocess_pink_id.py` のテスト P1〜P21 を含む。`requirements.md` FR-004 基準 1）、V1・V2 の parametrize の 6 件、V3〜V6 の 4 件。60 + 6 + 4 = 70。

## 7. ログ・デバッグ設計

- 本スクリプトは改修前と同じく `print` だけを使う。変わる表示は `ERROR: Cannot read input ...`（改修前の `ERROR: No valid JSON files found in ...` に代わる）だけ。`WARNING: Failed to parse {パス}` は改修前と同じ文言（パスは旧形式のディレクトリでは改修前と同じ、zip ではエントリ名を `--json-dir` に結合したもの）
- 実データでの実行の標準出力は `{R}/*.log` に残す

## 8. 設計判断の記録（ADR）

| # | 判断 | 採用案 | 却下案と理由 |
|---|---|---|---|
| ADR-1 | 入力の読み方 | `iter_frames(start, end)` で描画範囲だけを昇順に取り出し、動画の読み進めに合わせて 1 件ずつ使う（M4 と同じ） | `get(frame_idx)` をフレームごとに呼ぶ: 同じ結果だが、zip の位置を毎回探す分だけ手数が増える |
| ADR-2 | 入力を開く位置 | 確認動画を作る前 | 改修前の位置（確認動画を作った後の `detect_json_stem`）: 開けない入力で空の確認動画が残る |
| ADR-3 | 開けない入力のエラーの文言 | `ERROR: Cannot read input {パス}: {理由}`（M4・M4b と同じ） | 改修前の `ERROR: No valid JSON files found in ...`: 接頭辞の混在や壊れた zip でも同じ文言になり、理由が分からない |
| ADR-4 | `detect_json_stem`・`load_frame_json` | 削除する | 残す: 使われない関数が、改修後と違う読み方（旧形式のディレクトリだけ）のまま残る |
| ADR-5 | 解析できないフレームの警告のパス | `os.path.join(--json-dir, エントリ名またはファイル名)` | エントリ名だけ: 旧形式のディレクトリで改修前の文言（ファイルのパス）と変わる |

## 9. 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-11 | 初版 |
