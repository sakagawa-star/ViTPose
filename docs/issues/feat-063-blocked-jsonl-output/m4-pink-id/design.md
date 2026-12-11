# feat-063 M4 機能設計書: `postprocess_pink_id.py` の新形式対応

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.1 改修（入力・処理ループ）、6 テスト（P1・P4・P7） |
| FR-002 | 4.1 改修（出力）、4.3 確認スクリプト、5 実施手順（フェーズ D）、6 テスト（P1〜P4・P8） |
| FR-003 | 4.1 改修（照合）、6 テスト（P9・P10） |
| FR-004 | 4.1 改修（確認動画は変えない）、4.3 確認スクリプト（`compare-old`）、6 テスト（P2） |
| FR-005 | 4.2 常駐メモリの測定スクリプト、5 実施手順（フェーズ B・D） |
| FR-006 | 4.1 改修（エラーハンドリング）、6 テスト（P5〜P7・P10・P11） |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 | 作成・変更する者 |
|---|---|---|---|
| `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/measure_rss.py` | 新規 | 常駐メモリの測定（4.2） | 実装者（フェーズ A） |
| `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/verify_m4.py` | 新規 | 実データの出力の確認（4.3） | 実装者（フェーズ A） |
| `scripts/postprocess_pink_id.py` | 変更 | zip の入出力（4.1） | 実装者（フェーズ C） |
| `tests/scripts/test_postprocess_pink_id.py` | 新規 | 改修後の自動テスト（6 節） | 実装者（フェーズ C） |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果 | 実装者（フェーズ C） |
| `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/experiment_log.md` | 新規 | 予測・実測・照合の記録（5 節） | Claude Code 本体（フェーズ B・D・E） |
| `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/check_result.txt` | 新規 | `verify_m4.py` の出力の記録（5 節） | Claude Code 本体（フェーズ D） |
| `experiments/results/feat-063-m4/` 配下 | 新規（git 管理外） | 実データでの確認の入出力（3 節） | 各スクリプト |

上記以外のファイルは変更しない（`scripts/pose_zip.py`・`scripts/visualize_patient_video.py` も変更しない。`requirements.md` C-2・C-4）。以下、`docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/` を `{M4}` と、`experiments/results/feat-063-m4` を `{R}` と書く。

### 2.2 依存関係

- 改修後の本スクリプトは、改修前の import に `import zipfile` と `from pose_zip import PoseZipReader, PoseZipWriter` を加える。`pose_zip` は同じ `scripts/` にあり、改修前の `sys.path.insert(0, os.path.dirname(__file__))` の後、`from visualize_patient_video import (...)` の直後で import する。`re`・`Path` は引き続き使う
- `tests/scripts/test_postprocess_pink_id.py` は `postprocess_pink_id`・`pose_zip`・`cv2`・`numpy`・`pytest`・`functools`・`hashlib`・`json`・`sys`・`zipfile` を import する。`tests/scripts/pytest.ini` の `pythonpath = ../../scripts` で import できる（`pytest.ini` は変更しない）
- `{M4}/measure_rss.py` は標準ライブラリ（`argparse`・`csv`・`json`・`os`・`re`・`subprocess`・`sys`・`threading`・`time`）だけを使う
- `{M4}/verify_m4.py` は標準ライブラリ（`argparse`・`hashlib`・`itertools`・`json`・`os`・`re`・`sys`・`pathlib`）と `cv2`・`pose_zip` を import する。`pose_zip` は、スクリプトの位置から求めたリポジトリのルート（`Path(__file__).resolve().parents[4]`）の `scripts` を `sys.path` の先頭に加えてから import する（M6 の `verify_m6.py` と同じ方法）

## 3. 技術スタック・入出力

- Python 3.10.16（uv 仮想環境）、opencv-python 4.13.0.92、numpy（既存）、pytest 9.2.0、`zip` コマンド（`/usr/bin/zip`、既存）。新たなライブラリは導入しない
- 実行はすべてリポジトリのルートで `uv run python ...` / `uv run pytest ...` で行う

実データでの確認（フェーズ B・D）の入出力（`requirements.md` C-6）:

| 種別 | パス | 形式 |
|---|---|---|
| 入力（動画） | `experiments/input/camSony1_L.mp4` | MP4。公称 30.0 fps、321,239 フレーム |
| 入力（基準実行） | `experiments/results/camSony1_L_json-speedup/camSony1_L_json/` | 旧形式の JSON（321,239 ファイル。名前 `camSony1_L_{6 桁}.json`） |
| 入力（改修後、旧形式の入力） | `{R}/input/camSony1_L_json.zip` | 上のディレクトリを `zip -r` で旧形式の zip にしたもの（フェーズ D で作る。中のエントリは `camSony1_L_json/camSony1_L_{6 桁}.json`） |
| 入力（改修後、新形式の入力） | `experiments/results/feat-063-m6/full_L/camSony1_L_zip/` | M6 の出力（新形式の zip 9 個） |
| 出力（基準実行） | `{R}/old/camSony1_L_json_pink_id/`、`{R}/old/vis_pink_id_filter_camSony1_L.mp4` | 改修前の出力の旧形式の JSON と確認動画（`--vis-out-dir` 省略時の出力先 = `--out-dir` の親） |
| 出力（改修後、旧形式の入力） | `{R}/from_old/camSony1_L_json_pink_id/`、`{R}/from_old/vis_pink_id_filter_camSony1_L.mp4` | 新形式の zip と確認動画 |
| 出力（改修後、新形式の入力） | `{R}/from_new/camSony1_L_zip_pink_id/`、`{R}/from_new/vis_pink_id_filter_camSony1_L.mp4` | 新形式の zip と確認動画 |
| 出力 | `{R}/{old,from_old,from_new}_rss.csv`・`_rss.json`・`_run.log` | 常駐メモリの時系列・集計と、実行時の標準出力（4.2） |
| 出力 | `{R}/compare_old.json`・`{R}/check_new.json` | 確認の結果（4.3） |

## 4. 各機能の詳細設計

### 4.1 `scripts/postprocess_pink_id.py` の改修（FR-001〜FR-004・FR-006）

改修は次の項目に限る。ここに書かない部分（HSV 設定、`pink_id` の選択、付与キーの値、確認動画の描画、集計の数え方、進捗表示、ほかのオプション）は変更しない（`requirements.md` C-3・C-5）。`main()` のシグネチャ（引数なし、`parser.parse_args()`）も変えない。

#### CLI の変更

オプション名・既定値・型は変えない。変えるのは次の 2 つの help の文言だけ（入力と既定の出力先の意味が変わるため）。

| オプション | 改修前の help | 改修後の help |
|---|---|---|
| `--json-dir` | `Input HALPE 26 JSON directory` | `Input HALPE 26 JSON: a directory of zip files, or a zip of an old JSON directory` |
| `--out-dir` | `Output JSON directory (must differ from --json-dir). If omitted, derived as '<json-dir>_pink_id'.` | `Output directory for zip files (must differ from --json-dir). If omitted, derived as '<json-dir>_pink_id' (a trailing '.zip' of a zip file is removed).` |

#### 処理手順（`main` の改修後の流れ。改修前の行との対応を付ける）

1. 引数の解析（改修前のまま）
2. **`--out-dir` の既定値**（改修前の 436〜438 行）: `args.out_dir` が `None` なら、`base = os.path.normpath(args.json_dir)`、`os.path.isfile(base)` が真かつ `base.endswith(".zip")` なら `base = base[:-4]`、`args.out_dir = base + "_pink_id"` とする。表示 `[INFO] --out-dir not specified, using derived path: {args.out_dir}` は改修前のまま
3. `debug_flags` の組み立て（改修前のまま）
4. **上書き防止**（改修前の 449〜451 行）: 改修前のまま（`os.path.realpath(args.json_dir) == os.path.realpath(args.out_dir)` なら `ERROR: --out-dir must differ from --json-dir to prevent overwriting` を表示して `sys.exit(1)`）
5. 改修前の 453 行 `os.makedirs(args.out_dir, exist_ok=True)` を削除する（出力ディレクトリは手順 12 の書き出し器が作る。`requirements.md` FR-006 基準 1・3）
6. `--vis-out-dir` の既定値の解決（改修前の 455〜456 行のまま）
7. HSV 設定の解決（改修前の 458〜466 行のまま）
8. **入力を開く**（改修前の 468〜469 行 `frame_to_json = load_json_frames(args.json_dir)` と `Loaded ... frames from JSON` の表示を置き換える）:
   - `os.path.exists(args.json_dir)` が偽なら `ERROR: Input not found: {args.json_dir}` を表示して `sys.exit(1)`
   - `is_new = os.path.isdir(args.json_dir)`
   - `reader = PoseZipReader(args.json_dir)` を `try` で呼び、`(ValueError, OSError, zipfile.BadZipFile)` を受けたら `ERROR: Cannot read input {args.json_dir}: {例外の文字列}` を表示して `sys.exit(1)`（旧形式の JSON ディレクトリは読み出し器が `ValueError("no zip files in: ...")` を送出する。`requirements.md` FR-001 基準 1、FR-006 基準 3）
   - 表示: 新形式の入力なら `Input: {args.json_dir} (zip directory, video={reader.video_name}, frames {reader.first_frame}-{reader.last_frame})`、旧形式の入力なら `(zip directory` を `(old-format zip` に替えた同じ行
9. 動画を開く（改修前の 471〜474 行のまま。開けない場合の `sys.exit(1)` もそのまま。このときは出力をまだ作っていない）
10. **公称 fps の決定と照合**（改修前の 476 行 `total_frames = ...` の直前に加える）: `cap_fps = cap.get(cv2.CAP_PROP_FPS)`、`video_fps = float(cap_fps) if cap_fps > 0 else None`。新形式の入力で `reader.fps != video_fps` なら `ERROR: fps mismatch: input {reader.fps}, video {video_fps}` を表示して `sys.exit(1)`（`requirements.md` FR-003 基準 1。出力の zip をまだ作っていない）。出力の公称 fps `out_fps` は、新形式の入力なら `reader.fps`、旧形式の入力なら `video_fps`（`requirements.md` 3 節 D-1・D-2）
11. `total_frames`・`progress_interval`、確認動画の初期化、集計変数の初期化（改修前の 476〜512 行のまま）
12. **出力を開き、処理ループを回す**: 次の構造にする（`video_name = reader.video_name`、`created = False` を先に置く）

    ```
    try:
        with PoseZipWriter(args.out_dir, video_name, out_fps, overwrite=True) as store:
            created = True
            records = reader.iter_frames()
            next_rec = next(records, None)
            （改修前の 513〜651 行の start_time と while ループ。変更は下の 4 か所）
    except BaseException:
        if created:
            （手順 13 の後始末）
        raise
    ```

    - `with` を正常に抜けると書き出し器の `close()` で最後の zip が閉じられ、例外（`SystemExit` を含む）で抜けると書き出し器は書き込み中の zip を閉じるだけで名前を変えない（M3c `design.md` の `__exit__`）
    - ループの中の変更:
      - **取得経過時間**: `if not ret:` の分岐（改修前の 517〜520 行）の直後に `elapsed_sec = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0` を加える（M6 と同じ取り方。`requirements.md` 2 節の取得経過時間）
      - **レコードの取り出し**（改修前の 525〜535 行の `entry = frame_to_json.get(frame_idx)` から `filename, content = entry` まで）: `next_rec is not None and next_rec["frame_idx"] == frame_idx` なら `content = next_rec`、`next_rec = next(records, None)` とし、処理を続ける。そうでなければレコードのないフレームとして、改修前の JSON なしフレームの分岐（`summary_json_missing += 1`、連続性切れの数え方、`prev_selected_bbox = None`、`frame_idx += 1`、`continue`）をそのまま行う。読み出し器はフレーム番号の昇順で返すので、`next_rec["frame_idx"]` が `frame_idx` より小さくなることはない
      - **経過時間の照合と設定**（上の取り出しの直後、`people = content.get("people", [])` の前）: 新形式の入力で `content["elapsed_sec"] != elapsed_sec` なら `ERROR: elapsed_sec mismatch at frame {frame_idx}: input {content['elapsed_sec']}, video {elapsed_sec}` を表示して `sys.exit(1)`（`requirements.md` FR-003 基準 2）。旧形式の入力では `content["elapsed_sec"] = elapsed_sec`（読み出し器は旧形式の入力の `elapsed_sec` を `None` にして返す。書き出し器は引数と dict の値が食い違うと `ValueError` を送出するため、先に dict を書き換える）
      - **書き出し**（改修前の 606〜608 行の `out_path = ...` と `write_json_frame(out_path, content)`）: `store.write(frame_idx, content["elapsed_sec"], content)` に置き換える
    - 改修前の 653〜655 行（`cap.release()` と確認動画の `writer.release()`）は `try` の後（正常に抜けた後）に置き、その後に `reader.close()` を加える
13. **後始末**（手順 12 の `except BaseException:` の中。`created` が真のときだけ）: `os.path.isdir(args.out_dir)` が真なら、`os.listdir(args.out_dir)` の各名前のうち、正規表現 `re.escape(video_name) + r"_\d{8}(?:-\d{8})?\.zip(?:\.tmp)?"` に `fullmatch` するものを `os.remove` する（`OSError` は無視する）。書き出し器は作成時に同じ動画名の既存の zip と書き込み中の zip を削除している（`overwrite=True`）ため、この時点で一致するものは本実行が書いたものである（`requirements.md` FR-003 基準 2、FR-006 基準 4）。ほかのファイルと、確認動画（改修前も途中の例外で残していた）は削除しない
14. サマリの表示（改修前の 659〜687 行）は変えない（`Frames without json: ...`・`Output directory: {args.out_dir}` もそのまま）
15. `load_json_frames` と `write_json_frame` の 2 関数を削除する。モジュールの docstring の「入力」の 2 行目を `  - HALPE 26 OpenPose JSON の zip（run_halpe26_pipeline_yolo11.py の zip 出力のディレクトリ、または旧形式の JSON ディレクトリを zip にしたもの）` に、「出力」の本文を `  指定した出力ディレクトリに、新形式の zip（pose_zip.py）で書き出す。` に替え、「処理」の段落の `新しい JSON ディレクトリを出力する。` を `全データを出力する。` に替える

#### エラーハンドリング

| 誤り | 検出 | 動作 | 出力の zip |
|---|---|---|---|
| 入力と出力が同じ | 手順 4 | `ERROR: ...` を表示、`sys.exit(1)` | 作らない |
| 入力がない | 手順 8 | 同上 | 作らない |
| 入力を開けない（旧形式の JSON ディレクトリ、zip のないディレクトリ、壊れた zip ほか） | 手順 8 | 同上 | 作らない |
| 動画を開けない | 手順 9 | 改修前のまま `sys.exit(1)` | 作らない |
| 公称 fps の不一致（新形式の入力） | 手順 10 | `ERROR: ...` を表示、`sys.exit(1)` | 作らない |
| 経過時間の不一致（新形式の入力） | 手順 12 | `ERROR: ...` を表示、`sys.exit(1)`（`SystemExit` で `with` を抜け、手順 13 の後始末をしてから送出し直す） | 削除する |
| 処理中の例外（読み出し器の `ValueError`、I/O エラー、`KeyboardInterrupt` ほか） | 手順 12 | 手順 13 の後始末をしてから送出し直す | 削除する |

#### 境界条件

- 入力に、動画のフレーム数以上のフレーム番号のフレームレコードがある: 動画を読み終えた時点でループを抜けるため、それらは処理せず、出力に書かない（`requirements.md` FR-001 基準 4）
- 動画から読めたフレームのすべてがレコードのないフレーム: 書き出し器は zip を 1 個も作らない（出力ディレクトリだけができる）

### 4.2 常駐メモリの測定スクリプト `{M4}/measure_rss.py`（FR-005）

#### CLI

```
uv run python {M4}/measure_rss.py --csv OUT_CSV --summary OUT_JSON --log OUT_LOG --early-frame N -- COMMAND...
```

| 引数 | 型 | 意味 |
|---|---|---|
| `--csv` | str（必須） | 常駐メモリの時系列の出力 |
| `--summary` | str（必須） | 集計の JSON の出力 |
| `--log` | str（必須） | 測る対象の標準出力と標準エラー出力をそのまま書くファイル |
| `--early-frame` | int（必須） | 「序盤」の終わりとみなす進捗表示のフレーム番号（実データでは 32123） |
| `COMMAND...` | `--` の後の残りすべて | 測る対象のコマンド（`argparse` の `nargs=argparse.REMAINDER` で受け、先頭の `--` を除く） |

#### 処理手順

1. `env = dict(os.environ, PYTHONUNBUFFERED="1")`（対象の Python の標準出力をパイプでも行ごとに出させ、進捗表示の時刻を正しく取るため）。`proc = subprocess.Popen(COMMAND, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)`。開始時刻 `t0 = time.monotonic()`
2. 読み取りスレッド: `proc.stdout` を 1 行ずつ読み、そのまま `--log` のファイルに書く（`flush` する）。行が正規表現 `Processing frame (\d+)/` に一致し、フレーム番号が `--early-frame` 以上で、まだ記録していなければ、その時刻 `t_early = time.monotonic() - t0` を記録する
3. 主スレッド: `proc.poll()` が `None` の間、1.0 秒ごとに次を行う。`/proc` の数字の名前のディレクトリを走査し、各 `/proc/{pid}/stat` の 4 番目の欄（親の pid。2 番目の欄の括弧の後から数える）から親子関係を作り、`proc.pid` とその子孫の pid を集める。それぞれの `/proc/{pid}/status` の `VmRSS:` の行の値（kB）を足し、`t = time.monotonic() - t0` と `rss_mb = 合計 / 1024` を CSV（列 `t_sec`・`rss_mb`）に 1 行書く。読む途中でプロセスが終わった pid（`FileNotFoundError`・`ProcessLookupError`）は飛ばす
4. 対象が終わったら読み取りスレッドの終了を待ち、`exit_code = proc.returncode` とする
5. 集計: `peak_rss_mb` = 全サンプルの `rss_mb` の最大値。`early_peak_rss_mb` = `t_sec <= t_early` のサンプルの最大値（`t_early` が記録されなかった場合は `null`）。`pass_growth` = `early_peak_rss_mb` が `null` でなく、`peak_rss_mb <= early_peak_rss_mb + 100.0`（`requirements.md` FR-005 基準 1）
6. `--summary` に `{"command", "exit_code", "wall_sec", "samples", "early_frame", "t_early_sec", "early_peak_rss_mb", "peak_rss_mb", "peak_t_sec", "growth_mb": peak − early_peak（early_peak が null なら null）, "pass_growth"}` を `indent=2` で書き、標準出力に同じ内容を 1 行ずつ書く。終了コードは対象の `exit_code` をそのまま返す

### 4.3 確認スクリプト `{M4}/verify_m4.py`（FR-002・FR-004）

サブコマンドを 2 つ持つ（`argparse` の subparsers）。どちらも、確認ごとに `PASS {ID} {内容}` または `FAIL {ID} {内容}: {理由}` を 1 行ずつ標準出力に書き、すべて合格なら最後に `ALL PASS` を書いて 0 を、1 つでも不合格なら `NOT ALL PASS` を書いて 2 を返す。`--summary` に `{"checks": {ID: {"passed": 真偽, "reason": 文字列または null}}, "info": {...}, "passed": 真偽}` を `indent=2` で書く。不合格の理由には、最初の 1 件のフレーム番号（または zip の名前）を書く。引数の誤り・ファイルを開けない場合は例外のまま終了する（実験用のスクリプト）。

付与キーの集合 `ADDED = ("pink_id", "pink_ratio", "bb_index", "iou_with_prev", "selection_score", "roi_mode", "roi_bbox")`。

#### `compare-old`（基準実行と、改修後の旧形式の入力の出力の比較）

引数: `--video`、`--old-dir`（基準実行の出力の旧形式の JSON ディレクトリ）、`--new-dir`（改修後の出力ディレクトリ）、`--old-vis`、`--new-vis`、`--summary`

準備: `--old-dir` の項目のうち、正規表現 `^(.+)_(\d{6,})\.json$` に `fullmatch` で一致したものを `(int(グループ 2), 項目名)` として昇順に並べる（`old_list`）。`new = PoseZipReader(--new-dir)`。`--video` を `cv2.VideoCapture` で先頭から `read()` し、読めた各フレームの取得経過時間（`read()` 成功直後の `CAP_PROP_POS_MSEC / 1000.0`）をリスト `elapsed` に記録する。`cap_fps = CAP_PROP_FPS`、`video_fps = float(cap_fps) if cap_fps > 0 else None`。

| ID | 対応 | 内容 |
|---|---|---|
| O1 | FR-002-1 | `new.video_name` が、`old_list` の名前のグループ 1（接頭辞。すべて同じであること）と一致する |
| O2 | FR-002-2 | `new.fps == video_fps` |
| O3 | FR-002-5 | `old_list` のフレーム番号の集合と、`new.iter_frames()` の `frame_idx` の集合が一致する |
| O4 | FR-002-4・5 | `itertools.zip_longest(new.iter_frames(), old_list, fillvalue=None)` で 1 件ずつ、フレームレコードから `frame_idx` と `elapsed_sec` を除いた dict が、旧形式の JSON を `json.load` した dict と `==`（片側が `None` の組は不一致） |
| O5 | FR-002-2 | `new.iter_frames()` の各フレームレコードの `elapsed_sec` が `elapsed[frame_idx]` と `==` |
| O6 | FR-004-1 | 2 つの確認動画のファイルの MD5（`hashlib.md5` で 1MB ずつ読む）が一致する |

`info` に `old_count`・`new_count`・2 つの確認動画の MD5・`CAP_PROP_FRAME_COUNT`・大きさ（バイト）、`--new-dir` の zip の数と合計バイト数を記録する。

#### `check-new`（改修後の新形式の入力の出力の確認）

引数: `--in-dir`（入力の出力ディレクトリ）、`--out-dir`（改修後の出力ディレクトリ）、`--summary`

準備: `inp = PoseZipReader(--in-dir)`、`out = PoseZipReader(--out-dir)`。

| ID | 対応 | 内容 |
|---|---|---|
| N1 | FR-002-1・2 | `out.video_name == inp.video_name` かつ `out.fps == inp.fps` |
| N2 | FR-002 | `--out-dir` の中のファイル名の集合が、`--in-dir` の中の zip のファイル名の集合と一致する（C-6 の新形式の入力は、全フレームのフレーム番号が動画のフレーム数より小さく、レコードのないフレームもないため、同じ名前の zip になる） |
| N3 | FR-002-2〜4 | `itertools.zip_longest(inp.iter_frames(), out.iter_frames(), fillvalue=None)` で 1 件ずつ、出力のフレームレコードの各人物から `ADDED` のキーを除いた dict（フレームレコードの他のキー、`frame_idx`・`elapsed_sec` を含む）が、入力のフレームレコードと `==`（片側が `None` の組は不一致） |
| N4 | FR-002-4 | 出力の各フレームレコードの各人物が `pink_id`・`pink_ratio`・`bb_index`・`iou_with_prev`・`selection_score` の 5 キーを持ち、`pink_id` は 1 か -1 で、1 の人物はフレームあたり 1 人以下 |

`info` に `in_count`・`out_count`・`pink1_frames`（`pink_id` = 1 の人物がいるフレームの数）、`--out-dir` の zip の数と合計バイト数を記録する。

## 5. 実施手順

| フェーズ | 内容 | 実施者 |
|---|---|---|
| A | `{M4}/measure_rss.py` と `{M4}/verify_m4.py` を作る（本スクリプトはまだ変更しない）。`measure_rss.py` の動作確認: スクラッチディレクトリに、1 秒ごとに `Processing frame 0/9`・`Processing frame 2/9`・`Processing frame 4/9` を表示し、その間に 200MB の `bytearray` を確保して 3 秒保持するスクリプトを書き、`measure_rss.py --early-frame 2 ... -- uv run python {そのスクリプト}` を実行して、`exit_code` 0、サンプル数 3 以上、`peak_rss_mb` が 200 以上、`t_early_sec` が記録されることを確認する。`verify_m4.py` の動作確認はフェーズ C の後に行う（下記） | 実装者（Sonnet サブエージェント） |
| B | **基準実行**（改修前の本スクリプトで行う。フェーズ C より前に行うこと）。`experiment_log.md` に予測（`requirements.md` 5 節）を書く。利用者の承認を得て、`mkdir -p {R}/old` の後に `uv run python {M4}/measure_rss.py --csv {R}/old_rss.csv --summary {R}/old_rss.json --log {R}/old_run.log --early-frame 32123 -- uv run python scripts/postprocess_pink_id.py --video experiments/input/camSony1_L.mp4 --json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --out-dir {R}/old/camSony1_L_json_pink_id --draw-start 0 --draw-end 2999` を実行する。実測を記録して照合する | Claude Code 本体 |
| C | 本スクリプトを 4.1 のとおり改修し、`tests/scripts/test_postprocess_pink_id.py`（6 節）を作る。`uv run pytest tests/scripts -v` の全件合格を確認し、結果を `tests/results/feat-063_test_result.txt` に上書き保存する。続けて `verify_m4.py` の動作確認として、スクラッチディレクトリで、6 節の合成データを使い次を行う: (1) P4 と同じ旧形式の入力を改修後で処理した出力ディレクトリと、同じ出力の各フレームレコードから `frame_idx`・`elapsed_sec` を除いて `cam01_{フレーム番号:06d}.json` に書いた旧形式の JSON ディレクトリと、同じ確認動画を `--old-vis`・`--new-vis` の両方に与えて `compare-old` を実行し、終了コード 0 を確認する。旧形式の JSON の 1 つの `people` を空にして再実行し、終了コード 2 と `FAIL O4` を確認する。(2) P1 と同じ新形式の入力（`frames` は 0〜9 の 10 個）と、それを改修後で処理した出力ディレクトリで `check-new` を実行し、終了コード 0 を確認する | 実装者（Sonnet サブエージェント） |
| D | **改修後の実データでの実行**。`experiment_log.md` に予測を書く。利用者の承認を得て、次を順に実行する。(1) `mkdir -p {R}/input && (cd experiments/results/camSony1_L_json-speedup && zip -r -q ../feat-063-m4/input/camSony1_L_json.zip camSony1_L_json)`。(2) `mkdir -p {R}/from_old` の後に `uv run python {M4}/measure_rss.py --csv {R}/from_old_rss.csv --summary {R}/from_old_rss.json --log {R}/from_old_run.log --early-frame 32123 -- uv run python scripts/postprocess_pink_id.py --video experiments/input/camSony1_L.mp4 --json-dir {R}/input/camSony1_L_json.zip --out-dir {R}/from_old/camSony1_L_json_pink_id --draw-start 0 --draw-end 2999`。(3) `uv run python {M4}/verify_m4.py compare-old --video experiments/input/camSony1_L.mp4 --old-dir {R}/old/camSony1_L_json_pink_id --new-dir {R}/from_old/camSony1_L_json_pink_id --old-vis {R}/old/vis_pink_id_filter_camSony1_L.mp4 --new-vis {R}/from_old/vis_pink_id_filter_camSony1_L.mp4 --summary {R}/compare_old.json`。(4) `mkdir -p {R}/from_new` の後に (2) の `from_old` を `from_new` に、`--json-dir` を `experiments/results/feat-063-m6/full_L/camSony1_L_zip` に、`--out-dir` を `{R}/from_new/camSony1_L_zip_pink_id` に替えて実行する。(5) `uv run python {M4}/verify_m4.py check-new --in-dir experiments/results/feat-063-m6/full_L/camSony1_L_zip --out-dir {R}/from_new/camSony1_L_zip_pink_id --summary {R}/check_new.json`。(3) と (5) の標準出力を `{M4}/check_result.txt` に `## compare-old`・`## check-new` の見出しを付けて書く。実測を記録して照合する | Claude Code 本体 |
| E | 判定（`compare_old.json` と `check_new.json` の `passed` が真、`from_new_rss.json` の `pass_growth` が真）を `experiment_log.md` に記録し、利用者の手動テスト（ステップ 7）に進む | Claude Code 本体 |

フェーズ B と D の利用者の承認は、それぞれの実行の前に得る（フェーズ D はフェーズ C の実装の後になるため、1 回の承認にまとめない）。フェーズ B で乖離が出た場合は原因を記録するまでフェーズ C に進まない。`passed` が偽、または `pass_growth` が偽の場合は、その場で直さずに中断し、原因を調べて報告する（`CLAUDE.md`「ロードマップの改訂（再計画）」）。

## 6. テスト

### 6.1 テストケース（`tests/scripts/test_postprocess_pink_id.py`）

共通の準備（`tmp_path` に作る。ヘルパー関数にまとめる）:

- **合成動画** `{tmp}/cam01.mp4`: `cv2.VideoWriter(パス, cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (64, 64))` で 10 フレームを書く。各フレームは黒（全画素 0）の上に、`[8:24, 8:24]`（y, x）の範囲を BGR `(180, 105, 255)` で塗った画像（HSV に直すと `(165, 150, 255)` で、既定の HSV 範囲に入ることを本環境で確認済み）
- **動画の値**: 合成動画を `cv2.VideoCapture` で開き、`CAP_PROP_FPS` が 0 より大きければその `float`（`vfps`）、先頭から `read()` して読めた各フレームの取得経過時間のリスト（`vel`）を求める
- **フレーム辞書** `frame_dict()`: `{"version": 1.3, "people": [人物 A, 人物 B]}`。人物 A は `{"person_id": [-1], "pose_keypoints_2d": kA, "bbox": [8.0, 8.0, 24.0, 24.0], "bbox_score": 0.9}`、人物 B は `{"person_id": [-1], "pose_keypoints_2d": [0.0] * 78, "bbox": [40.0, 40.0, 56.0, 56.0], "bbox_score": 0.8}`。`kA` は長さ 78 の 0.0 の list で、胴体の 4 点（インデックス 5・6・11・12）の (x, y, 信頼度) を (8, 8, 0.9)・(24, 8, 0.9)・(8, 24, 0.9)・(24, 24, 0.9) にしたもの
- **新形式の入力** `make_new_input(tmp_path, frames, fps=vfps, elapsed=None)`: `with PoseZipWriter(str(tmp_path / "in" / "cam01_zip"), "cam01", fps) as w:` で、`frames` の各フレーム番号 `i` について `w.write(i, e, frame_dict())` を書く。`e` は、`elapsed` に `i` があればその値、なければ `i < 10` なら `vel[i]`、そうでなければ `i / 30.0`
- **旧形式の入力** `make_old_input(tmp_path, frames)`: `zipfile.ZipFile(tmp_path / "cam01_json.zip", "w")` に、`frames` の各 `i` について `cam01_json/cam01_{i:06d}.json` の名前で `json.dumps(frame_dict())` を書く
- 既定の `frames` は「0〜11 のうち 4 を除く 11 個」（動画は 10 フレームなので 10・11 は動画のフレーム数以上）
- 各ケースの「入力・引数」の欄に書いた引数がすべてで、ほかの引数は与えない
- 実行は `monkeypatch.setattr(sys, "argv", ["postprocess_pink_id.py", ...引数])` の後に `postprocess_pink_id.main()` を呼ぶ。`sys.exit` は `pytest.raises(SystemExit)` で受け、`.value.code` を見る。標準出力は `capsys` で読む
- 「区切りを小さくする」とは、`monkeypatch.setattr(postprocess_pink_id, "PoseZipWriter", functools.partial(pose_zip.PoseZipWriter, frames_per_zip=3))` をすること
- 「出力の zip の名前」とは、出力ディレクトリの中の名前のうち `.zip` または `.zip.tmp` で終わるものの集合

付与キー以外の比較は、出力の各人物から付与キー（`pink_id`・`pink_ratio`・`bb_index`・`iou_with_prev`・`selection_score`、keypoint-rect では加えて `roi_mode`・`roi_bbox`）を除いた dict を、入力の同じ人物と `==` で比べる。

| ID | 要求 | 入力・引数 | 期待結果 |
|---|---|---|---|
| P1 | FR-001-2〜4、FR-002-1〜4 | 新形式の入力（既定の `frames`）。`--video {tmp}/cam01.mp4 --json-dir {tmp}/in/cam01_zip --out-dir {tmp}/out/pink --no-visualize` | 正常終了（例外なし）。出力の zip の名前が `{"cam01_00000000-00000009.zip"}`。出力の読み出し器で `video_name` が `"cam01"`、`fps` が `vfps`。`frame_idx` の列が `[0, 1, 2, 3, 5, 6, 7, 8, 9]`。各フレームレコードの `elapsed_sec` が `vel[frame_idx]` と `==`。各フレームで人物 A の `pink_id` が 1、人物 B の `pink_id` が -1、`bb_index` がそれぞれ 0・1。各人物の付与キー以外が入力と `==`、フレームレコードのトップレベルのキーの集合が `{"version", "people", "frame_idx", "elapsed_sec"}`。標準出力に `Frames without json: 1` の行がある |
| P2 | FR-002-6、FR-004-2 | 新形式の入力（既定の `frames`）。`--video {tmp}/cam01.mp4 --json-dir {tmp}/in/cam01_zip`（`--out-dir`・`--vis-out-dir`・`--visualize` を省略） | `{tmp}/in/cam01_zip_pink_id/cam01_00000000-00000009.zip` がある。確認動画 `{tmp}/in/vis_pink_id_filter_cam01.mp4` があり、`CAP_PROP_FRAME_COUNT` が 9（レコードのないフレーム 4 は書かれない。改修前と同じ） |
| P3 | FR-002-4（keypoint-rect） | P1 の引数に `--roi-mode keypoint-rect` | 正常終了。各フレームで人物 A の `roi_mode` が `"keypoint-rect"`、`roi_bbox` が `[8, 8, 24, 24]`、`pink_id` が 1。人物 B の `roi_bbox` が `None` |
| P4 | FR-001-1、FR-002-1〜4・6、FR-003-3 | 旧形式の入力（既定の `frames`）。`--video {tmp}/cam01.mp4 --json-dir {tmp}/cam01_json.zip --no-visualize` | 正常終了。`{tmp}/cam01_json_pink_id/cam01_00000000-00000009.zip` がある。出力の読み出し器で `video_name` が `"cam01"`、`fps` が `vfps`。`frame_idx` の列が `[0, 1, 2, 3, 5, 6, 7, 8, 9]`、各 `elapsed_sec` が `vel[frame_idx]` と `==`。人物 A の `pink_id` が 1 |
| P5 | FR-006-1 | 入力を作らない（合成動画は作る）。`--video {tmp}/cam01.mp4 --json-dir {tmp}/none --out-dir {tmp}/out/pink --no-visualize` | `SystemExit` の `code` が 1。標準出力に `ERROR: ` で始まる行がある。`{tmp}/out/pink` がない |
| P6 | FR-006-2 | 新形式の入力（既定の `frames`）。`--video {tmp}/cam01.mp4 --json-dir {tmp}/in/cam01_zip --out-dir {tmp}/in/cam01_zip --no-visualize` | `SystemExit` の `code` が 1。入力のディレクトリの各ファイルの名前とバイト列が実行前と同じ |
| P7 | FR-001-1、FR-006-3 | `{tmp}/oldjson/` に `cam01_{i:06d}.json`（i = 0〜9、中身は `json.dumps(frame_dict())`）を作る。`--video {tmp}/cam01.mp4 --json-dir {tmp}/oldjson --out-dir {tmp}/out/pink --no-visualize` | `SystemExit` の `code` が 1。標準出力に `ERROR: Cannot read input` で始まる行がある。`{tmp}/out/pink` がない |
| P8 | FR-002-7 | 新形式の入力（既定の `frames`）。事前に `{tmp}/out/pink/` に `cam01_00000000-00000099.zip`（中身 `b"old"`）・`cam01_00000050.zip.tmp`（中身 `b"old"`）・`note.txt` を作っておく。P1 と同じ引数 | 正常終了。出力の zip の名前が `{"cam01_00000000-00000009.zip"}`。`note.txt` が残っている |
| P9 | FR-003-1 | 新形式の入力（既定の `frames`、`fps=25.0`）。P1 と同じ引数 | `SystemExit` の `code` が 1。標準出力に `ERROR: fps mismatch` で始まる行がある。`{tmp}/out/pink` がない |
| P10 | FR-003-2、FR-006-4 | 新形式の入力（既定の `frames`、`elapsed={7: vel[7] + 0.001}`）。区切りを小さくする。事前に `{tmp}/out/pink/note.txt` を作っておく。P1 と同じ引数 | `SystemExit` の `code` が 1。標準出力に `ERROR: elapsed_sec mismatch at frame 7` で始まる行がある。出力の zip の名前が空集合（フレーム 0〜2・3〜5 の zip は閉じた後に削除されている）。`note.txt` が残っている |
| P11 | FR-006-4 | 新形式の入力（既定の `frames`）。区切りを小さくする。`monkeypatch.setattr(postprocess_pink_id, "select_pink_bbox", 5 回目の呼び出しで RuntimeError を送出する関数)`（1〜4 回目は元の関数を呼ぶ）。P1 と同じ引数 | `RuntimeError` が送出される。出力の zip の名前が空集合 |

既存の 32 件と合わせて 43 件が合格する。

### 6.2 実行と結果の保存

```
uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1
```

終了コード 0、集計行が `43 passed` で `failed`・`error`・`skipped` を含まないことを確認する。

## 7. ログ・デバッグ設計

- 改修後の本スクリプトは、改修前と同じく `print` だけを使う。追加・変更する表示は 4.1 の手順 8・10・12 の行（`ERROR: Input not found`・`ERROR: Cannot read input`・`Input: ...`・`ERROR: fps mismatch`・`ERROR: elapsed_sec mismatch`）だけで、`Loaded ... frames from JSON` の行はなくなる
- 実データでの実行の標準出力は `measure_rss.py` の `--log` に残る

## 8. 設計判断の記録（ADR）

| # | 判断 | 採用案 | 却下案と理由 |
|---|---|---|---|
| ADR-1 | 入力の読み方 | 動画の読み進めに合わせて `iter_frames()` から 1 件ずつ取り出す | `get(frame_idx)` をフレームごとに呼ぶ: 同じ結果だが、zip の位置を毎回探す分だけ手数が増え、利点がない |
| ADR-2 | CLI | オプション名を変えず、help の文言だけを入力と既定の出力先の意味に合わせる | `--input`・`--out` に改名する: 2026-12-08 の人レビューで却下された（`requirements.md` 3 節） |
| ADR-3 | 旧形式の入力の既定の出力先 | ファイル名の末尾の `.zip` を除いて `_pink_id` を付ける | そのまま `_pink_id` を付ける: `camSony1_L_json.zip_pink_id` のように拡張子が名前の途中に残る |
| ADR-4 | 既存の出力 | 置き換える（書き出し器の `overwrite=True`） | 止める: 改修前は確認なしに上書きしており、使い方が変わる |
| ADR-5 | 途中の例外での出力 | 本実行が書いた zip（閉じた zip を含む）と書き込み中の zip を削除する | 閉じた zip を残す: 途中までの出力を、完了した出力と区別できない |
| ADR-6 | 経過時間の照合の位置 | フレームを取り出した直後に、1 フレームずつ比べる | 処理の前に全フレームを比べる: 入力と動画を 2 回読むことになり、処理時間が倍近くになる |
| ADR-7 | 改修前との比較の方法 | 改修の前に、改修前のスクリプトで基準実行をして出力を残し、同じ入力を zip にしたものでの改修後の出力と全フレームで比べる | M6 の出力（新形式の入力）で比べる: 改修前は zip を読めないため、同じ入力で比べられない |
| ADR-8 | 新形式の入力の確認 | 入力と出力を全フレームで比べ、付与キー以外が一致することを確かめる（`check-new`） | 基準実行と比べる: 入力（M6 の出力）が基準実行の入力と別の推論の結果で、同じとは限らない |
| ADR-9 | メモリの判定方法 | 1 回の実行の中で、序盤（10%）の最大値と全体の最大値を比べる | 長さの違う入力で 2 回実行して比べる: 入力を短くしても動画は最後まで読むため、処理の長さが変わらない |
| ADR-10 | 確認動画の比較 | ファイルの MD5 の一致 | 復号したフレームの比較: 同じフレームを mp4v で書くと同じバイト列になることを確認済みで、MD5 で足りる |
| ADR-11 | `main()` のシグネチャ | 変えない（テストは `sys.argv` を差し替える） | `main(argv)` に変える: 要求にない変更 |

## 9. 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-08 | 初版（ブロック圧縮 JSONL の形式を前提にしたもの。人レビューの途中で保留） |
| 2026-12-11 | 2026-12-10 のロードマップの改訂（形式を zip に替えた）と `requirements.md` 3 節の決定事項に合わせて作り直した |
