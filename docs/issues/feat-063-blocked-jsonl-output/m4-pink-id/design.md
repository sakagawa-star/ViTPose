# feat-063 M4 機能設計書: `postprocess_pink_id.py` の新形式対応

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.1 改修（入力・処理ループ）、6 テスト（P1） |
| FR-002 | 4.1 改修（出力）、4.3 比較スクリプト、5 実施手順（フェーズ D）、6 テスト（P1・P2・P8） |
| FR-003 | 4.1 改修（確認動画）、4.3 比較スクリプト、6 テスト（P2） |
| FR-004 | 4.2 常駐メモリの測定スクリプト、5 実施手順（フェーズ B・D） |
| FR-005 | 4.1 改修（エラーハンドリング）、6 テスト（P4〜P7・P9） |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 | 作成・変更する者 |
|---|---|---|---|
| `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/measure_rss.py` | 新規 | 常駐メモリの測定（4.2） | 実装者（フェーズ A） |
| `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/compare_pink_outputs.py` | 新規 | 改修前と改修後の出力の比較（4.3） | 実装者（フェーズ A） |
| `scripts/postprocess_pink_id.py` | 変更 | 新形式の入出力（4.1） | 実装者（フェーズ C） |
| `tests/scripts/test_postprocess_pink_id.py` | 新規 | 改修後の自動テスト（6 節） | 実装者（フェーズ C） |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果 | 実装者（フェーズ C） |
| `docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/experiment_log.md` | 新規 | 予測・実測・照合の記録（5 節） | Claude Code 本体（フェーズ B・D・E） |
| `experiments/results/feat-063-m4/` 配下 | 新規（git 管理外） | 実データでの確認の出力（3 節） | 各スクリプト |

上記以外のファイルは変更しない（`scripts/pose_store.py`・`scripts/visualize_patient_video.py` も変更しない。`requirements.md` C-2・C-4）。以下、`docs/issues/feat-063-blocked-jsonl-output/m4-pink-id/` を `{M4}` と書く。

### 2.2 依存関係

- 改修後の `scripts/postprocess_pink_id.py` は、改修前の import から `re` を除き、`from pose_store import PoseStoreReader, PoseStoreWriter` を加える。`pose_store` は同じ `scripts/` にあり、改修前の `sys.path.insert(0, os.path.dirname(__file__))` の後で import する（`visualize_patient_video` と同じ方法）
- `tests/scripts/test_postprocess_pink_id.py` は `postprocess_pink_id`・`pose_store`・`cv2`・`numpy`・`pytest` を import する。`tests/scripts/pytest.ini` の `pythonpath = ../../scripts` で import できる（`pytest.ini` は変更しない）
- `{M4}/measure_rss.py` は標準ライブラリ（`argparse`・`csv`・`json`・`os`・`re`・`subprocess`・`sys`・`threading`・`time`）だけを使う。`pose_store` を import しない
- `{M4}/compare_pink_outputs.py` は標準ライブラリ（`argparse`・`hashlib`・`itertools`・`json`・`logging`・`os`・`re`・`sys`・`pathlib`）と `cv2`・`pose_store` を import する。`pose_store` は、スクリプトの位置から求めたリポジトリのルート（`Path(__file__).resolve().parents[4]`）の `scripts` を `sys.path` の先頭に加えてから import する（M3 の確認スクリプトと同じ方法）

## 3. 技術スタック・入出力

- Python 3.10.16（uv 仮想環境）、opencv-python 4.13.0.92、numpy（既存）、pytest 9.2.0。新たなライブラリは導入しない
- 実行はすべてリポジトリのルートで `uv run python ...` / `uv run pytest ...` で行う

実データでの確認（フェーズ B・D）の入出力（`requirements.md` C-6）:

| 種別 | パス | 形式 |
|---|---|---|
| 入力（動画） | `experiments/input/camSony1_L.mp4` | MP4。公称 30.0 fps、321,239 フレーム |
| 入力（改修前） | `experiments/results/camSony1_L_json-speedup/camSony1_L_json/` | 旧形式の JSON（321,239 ファイル） |
| 入力（改修後） | `experiments/results/feat-063-m3/vitpose/camSony1_L`（`.jsonl.gz`・`.idx.jsonl`） | 新形式（M3 で上の旧形式から変換し、全フレームの一致を確認済み） |
| 出力（基準実行） | `experiments/results/feat-063-m4/old/camSony1_L_json_pink_id/` | 改修前の出力の旧形式の JSON |
| 出力（基準実行） | `experiments/results/feat-063-m4/old/vis_pink_id_filter_camSony1_L.mp4` | 改修前の確認動画（`--vis-out-dir` 省略時の出力先 = `--out-dir` の親） |
| 出力（改修後） | `experiments/results/feat-063-m4/new/camSony1_L_pink_id.jsonl.gz`・`.idx.jsonl` | 改修後の出力 |
| 出力（改修後） | `experiments/results/feat-063-m4/new/vis_pink_id_filter_camSony1_L.mp4` | 改修後の確認動画（`--vis-out-dir` 省略時の出力先 = 出力ベースパスの親） |
| 出力 | `experiments/results/feat-063-m4/{old,new}_rss.csv`・`{old,new}_rss.json`・`{old,new}_run.log` | 常駐メモリの時系列・集計と、実行時の標準出力（4.2） |
| 出力 | `experiments/results/feat-063-m4/compare.json` | 比較の結果（4.3） |

## 4. 各機能の詳細設計

### 4.1 `scripts/postprocess_pink_id.py` の改修（FR-001〜FR-005）

改修は次の項目に限る。ここに書かない部分（HSV 設定、`pink_id` の選択、付与キーの値、確認動画の描画、集計の数え方、進捗表示）は変更しない（`requirements.md` C-3）。

#### CLI の変更

| 改修前 | 改修後 |
|---|---|
| `--json-dir`（必須。入力の旧形式の JSON ディレクトリ） | 削除し、`--input`（必須。入力ベースパス。help: `Input pose_store base path (without .jsonl.gz)`）を加える |
| `--out-dir`（省略時 `{json-dir}_pink_id`） | 削除し、`--out`（省略時 `os.path.normpath(args.input) + "_pink_id"`。help: `Output pose_store base path (must differ from --input). If omitted, derived as '<input>_pink_id'.`）を加える |
| `--vis-out-dir`（省略時は `--out-dir` の親） | オプションはそのまま。help の `--out-dir` を `--out` に替え、省略時は `os.path.dirname(os.path.normpath(args.out)) or "."` |

ほかのオプション（`--video`・`--roi-mode`・`--kpt-conf-min`・`--min-roi-area`・`--min-pink-ratio`・`--hsv-config`・`--visualize`・`--vis-mode`・`--vis-filter-values`・`--vis-kpt-thr`・`--draw-start`・`--draw-end`・`--show-*`）は変えない。`main()` のシグネチャ（引数なし、`parser.parse_args()`）も変えない。

#### 処理手順（`main` の改修後の流れ。改修前の行との対応を付ける）

1. 引数の解析（上の CLI）。`args.out` が `None` なら `os.path.normpath(args.input) + "_pink_id"` にし、`[INFO] --out not specified, using derived path: {args.out}` を表示する（改修前の 436〜438 行に当たる）
2. `debug_flags` の組み立て（改修前のまま）
3. **上書き防止**: `os.path.realpath(args.input) == os.path.realpath(args.out)` なら `ERROR: --out must differ from --input to prevent overwriting` を表示して `sys.exit(1)`（改修前の 449〜451 行に当たる）
4. **入力の存在**: `os.path.isfile(args.input + ".jsonl.gz")` が偽なら `ERROR: Input not found: {args.input}.jsonl.gz` を表示して `sys.exit(1)`
5. 改修前の `os.makedirs(args.out_dir, exist_ok=True)` は削除する。代わりに `out_parent = os.path.dirname(args.out)` が空文字列でなければ `os.makedirs(out_parent, exist_ok=True)`
6. `--vis-out-dir` の既定値の解決（上の CLI の表）
7. HSV 設定の解決（改修前のまま）
8. **入力を開く**: 改修前の `frame_to_json = load_json_frames(args.json_dir)` と `Loaded ... frames from JSON` の表示を、次に置き換える: `reader = PoseStoreReader(args.input)`、`in_header = reader.header`、`records = reader.iter_frames()`、`next_rec = next(records, None)`。`Input: {args.input}.jsonl.gz ({len(reader)} frames)` を表示する
9. 動画を開く、確認動画の初期化（改修前のまま。動画を開けない場合の `sys.exit(1)` もそのまま。このときは出力をまだ作っていない）
10. **出力を開く**: `store = PoseStoreWriter(args.out, video=in_header["video"], fps=in_header["fps"], overwrite=True)`（ブロック行数は既定値。`requirements.md` FR-005 基準 3 のとおり既存の出力を置き換える）
11. 集計変数の初期化と処理ループ（改修前の 502〜651 行）。ループの中の変更は次の 3 か所だけ:
    - **レコードの取り出し**（改修前の 525〜535 行の `entry = frame_to_json.get(frame_idx)` から `filename, content = entry` まで）: `next_rec is not None and next_rec["frame_idx"] == frame_idx` なら `content = next_rec`、`next_rec = next(records, None)` とし、処理を続ける。そうでなければレコードのないフレームとして、改修前の JSON なしフレームの分岐（`summary_json_missing += 1`、連続性切れの数え方、`prev_selected_bbox = None`、`frame_idx += 1`、`continue`）をそのまま行う。入力のフレームレコードはフレーム番号の昇順で 1 つずつ増えるので、`next_rec["frame_idx"]` が `frame_idx` より小さくなることはない
    - **書き出し**（改修前の 606〜608 行の `write_json_frame`）: `store.write(content["frame_idx"], content["elapsed_sec"], content)` に置き換える（`content` は入力のフレームレコードで `frame_idx`・`elapsed_sec` を持ち、同じ値を引数に渡すため、書き出し器の検査に通る）
    - 変数名 `summary_json_missing` はそのまま使う
12. ループの後: `cap.release()` と確認動画の `writer.release()`（改修前のまま）に加えて、`store.close()` と `reader.close()` を呼ぶ
13. **途中の例外**: 手順 10 の `store` の作成（`PoseStoreWriter(...)` の呼び出しを含む）から手順 12 の `store.close()` までを `try` で囲み（`try` の前に `store = None` とする）、`except BaseException:` で次を行ってから送出し直す: `store` が `None` でなければ `store.close()` を呼ぶ（`close` 自身の例外は無視する）、`args.out + ".jsonl.gz"` と `args.out + ".idx.jsonl"` のうち通常ファイルであるもの（`os.path.isfile`）を `os.remove` する。`cap`・確認動画の `writer`・`reader` の解放は行わない（プロセスの終了で解放される）。書き出し器の作成中の失敗（索引ファイルを開けない、ヘッダを書けない）では、書き出し器は開いたファイルを閉じてから送出する（M2 `design.md` 5.3）が削除はしないため、ここで削除する。`overwrite=True` で作るので、書き出し器が `FileExistsError` を送出することはなく、出力先のパスにある通常ファイルは、置き換えると決めた既存のもの（`requirements.md` FR-005 基準 3）か書き出し器が作ったものである
14. サマリの表示（改修前の 659〜687 行）の変更は 2 行だけ: `Frames without json: ...` を `Frames without record: {summary_json_missing}` に、`Output directory: {args.out_dir}` を `Output: {args.out}.jsonl.gz, {args.out}.idx.jsonl` に替える
15. `load_json_frames` と `write_json_frame` の 2 関数を削除し、`import re` を削除する。モジュールの docstring の「入力」「出力」の記述を、新形式（入力ベースパス・出力ベースパス）に書き替える（「処理」の段落は変えない）

#### エラーハンドリング

| 誤り | 検出 | 動作 | 出力 |
|---|---|---|---|
| 入力と出力が同じ | 手順 3 | `ERROR: ...` を表示、`sys.exit(1)` | 作らない |
| 入力の本体ファイルがない | 手順 4 | 同上 | 作らない |
| 入力の形式が不正（読み出し器の `ValueError`） | 手順 8 | 例外のまま終了（改修前も入力の JSON ディレクトリの誤りは例外か `sys.exit(1)` だった。出力を作る前なので後始末は不要） | 作らない |
| 動画を開けない | 手順 9 | 改修前のまま `sys.exit(1)` | 作らない |
| 書き出し器の作成中の例外（索引ファイルを開けない、ヘッダを書けない） | 手順 13 | 後始末をしてから送出し直す | 削除する（通常ファイルだけ） |
| 処理中の例外（I/O エラー、`KeyboardInterrupt` ほか） | 手順 13 | 後始末をしてから送出し直す | 削除する |

#### 境界条件

- 入力のフレームレコードが 0 件: ループは動画を最後まで読み、すべてのフレームをレコードのないフレームとして数える。出力はヘッダだけの本体ファイルと、ブロックの記録のない索引ファイルになる
- 入力に、動画のフレーム数以上のフレーム番号のフレームレコードがある: 動画を読み終えた時点でループを抜けるため、それらは取り出さず、出力に書かない（`requirements.md` FR-001 基準 4）

### 4.2 常駐メモリの測定スクリプト `{M4}/measure_rss.py`（FR-004）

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
5. 集計: `peak_rss_mb` = 全サンプルの `rss_mb` の最大値。`early_peak_rss_mb` = `t_sec <= t_early` のサンプルの最大値（`t_early` が記録されなかった場合は `null`）。`pass_growth` = `early_peak_rss_mb` が `null` でなく、`peak_rss_mb <= early_peak_rss_mb + 100.0`（`requirements.md` FR-004 基準 1）
6. `--summary` に `{"command", "exit_code", "wall_sec", "samples", "early_frame", "t_early_sec", "early_peak_rss_mb", "peak_rss_mb", "peak_t_sec", "growth_mb": peak − early_peak, "pass_growth"}` を `indent=2` で書き、標準出力に同じ内容を 1 行ずつ書く。終了コードは対象の `exit_code` をそのまま返す

### 4.3 比較スクリプト `{M4}/compare_pink_outputs.py`（FR-002・FR-003）

#### CLI

```
uv run python {M4}/compare_pink_outputs.py --old-dir DIR --new-base BASE --input-base BASE --old-vis MP4 --new-vis MP4 --summary OUT_JSON
```

| 引数 | 意味 |
|---|---|
| `--old-dir` | 基準実行の出力の旧形式の JSON ディレクトリ |
| `--new-base` | 改修後の出力ベースパス |
| `--input-base` | 改修後の入力ベースパス |
| `--old-vis` / `--new-vis` | 基準実行と改修後の確認動画 |
| `--summary` | 結果の JSON の出力パス |

#### 処理手順

1. `logging.basicConfig(level=logging.WARNING)`
2. 旧形式の JSON を列挙する: `os.listdir(--old-dir)` の項目のうち、正規表現 `^.+_(\d{6,})\.json$` に `fullmatch` で一致したものを `(int(グループ 1), 項目名)` として昇順に並べる（M3 の変換ツールと同じ規則）
3. `new = PoseStoreReader(--new-base)`、`inp = PoseStoreReader(--input-base)`
4. **確認 `header`**（FR-002 基準 1）: `new.header["video"] == inp.header["video"]` かつ `new.header["fps"] == inp.header["fps"]`
5. **確認 `frame_set`**（FR-002 基準 4 の前半）: 旧形式の JSON のフレーム番号の集合と、`new.iter_frames()` の `frame_idx` の集合が一致する
6. `itertools.zip_longest(new.iter_frames(), 旧形式の JSON のリスト, fillvalue=None)` で 1 件ずつ、次の 3 つの確認の不一致を数える（M3 の確認スクリプトと同じく、片側が `None` の組は 3 つすべてで不一致に数え、不一致のフレーム番号を最大 10 個記録する。記録するのは旧形式の JSON 側の番号、それが `None` ならフレームレコードの `frame_idx`）:
   - **`content`**（FR-002 基準 3・4）: フレームレコードから `frame_idx` と `elapsed_sec` を除いた dict が、旧形式の JSON を `json.load` した dict と `==` で一致する
   - **`frame_idx_inherited`**（FR-002 基準 2）: `inp.get(rec["frame_idx"])` が `None` でなく、その `frame_idx` が `rec["frame_idx"]` と一致する
   - **`elapsed_inherited`**（FR-002 基準 2）: 上と同じ入力のフレームレコードの `elapsed_sec` が `rec["elapsed_sec"]` と `==` で一致する
7. **確認 `vis_md5`**（FR-003 基準 1）: 2 つの確認動画のファイルの MD5（`hashlib.md5` で 1MB ずつ読む）が一致する。参考として、それぞれの `cv2.VideoCapture(...).get(cv2.CAP_PROP_FRAME_COUNT)` と大きさ（バイト）も記録する
8. `passed` は 5 つの確認がすべて合格のとき真。`--summary` に `{"old_dir", "new_base", "input_base", "old_count", "new_count", "checks": {...}, "vis": {"old_md5", "new_md5", "old_frames", "new_frames", "old_bytes", "new_bytes"}, "passed"}` を `indent=2` で書き、標準出力に `passed: {真偽}` と各確認の合否を 1 行ずつ書く。`passed` が真なら 0、偽なら 2 を返す

引数の誤り・ファイルを開けない場合は例外のまま終了する（実験用のスクリプト）。

## 5. 実施手順

| フェーズ | 内容 | 実施者 |
|---|---|---|
| A | `{M4}/measure_rss.py` と `{M4}/compare_pink_outputs.py` を作る（`scripts/postprocess_pink_id.py` はまだ変更しない）。動作確認: `measure_rss.py --early-frame 2 ... -- uv run python -c "<1 秒ごとに Processing frame 0/9・2/9・4/9 を表示し、その間に 200MB の bytearray を確保して 3 秒保持するスクリプト>"` をスクラッチディレクトリで実行し、`exit_code` 0、サンプル数 3 以上、`peak_rss_mb` が 200 以上、`t_early_sec` が記録されることを確認する。`compare_pink_outputs.py` の動作確認はフェーズ C の後にテストの合成データで行う（下記） | 実装者（Sonnet サブエージェント） |
| B | **基準実行**。`experiment_log.md` に予測（`requirements.md` 4 節）を書く。利用者の承認を得て、`mkdir -p experiments/results/feat-063-m4/old` の後に `uv run python {M4}/measure_rss.py --csv experiments/results/feat-063-m4/old_rss.csv --summary experiments/results/feat-063-m4/old_rss.json --log experiments/results/feat-063-m4/old_run.log --early-frame 32123 -- uv run python scripts/postprocess_pink_id.py --video experiments/input/camSony1_L.mp4 --json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --out-dir experiments/results/feat-063-m4/old/camSony1_L_json_pink_id --draw-start 0 --draw-end 2999` を実行する（改修前の `scripts/postprocess_pink_id.py` で行う。フェーズ C より前に行うこと）。実測を記録して照合する | Claude Code 本体 |
| C | `scripts/postprocess_pink_id.py` を 4.1 のとおり改修し、`tests/scripts/test_postprocess_pink_id.py`（6 節）を作る。`uv run pytest tests/scripts -v` の全件合格を確認し、結果を `tests/results/feat-063_test_result.txt` に上書き保存する。続けて `compare_pink_outputs.py` の動作確認として、スクラッチディレクトリで、6 節の合成データ（`frames` に 0〜9 の 10 個、動画 10 フレーム）を改修後で処理した出力と、同じ出力の各フレームレコードから `frame_idx`・`elapsed_sec` を除いて `{名前}_{フレーム番号:06d}.json` に書いた旧形式の JSON ディレクトリと、同じ確認動画を `--old-vis`・`--new-vis` の両方に与えて実行し、終了コード 0 を確認する。さらに旧形式の JSON の 1 つの `people` を空にして再実行し、終了コード 2 と `content` の不一致 1 件を確認する | 実装者（Sonnet サブエージェント） |
| D | **改修後の実データでの実行**。`experiment_log.md` に予測を書く。利用者の承認を得て、`uv run python {M4}/measure_rss.py --csv experiments/results/feat-063-m4/new_rss.csv --summary experiments/results/feat-063-m4/new_rss.json --log experiments/results/feat-063-m4/new_run.log --early-frame 32123 -- uv run python scripts/postprocess_pink_id.py --video experiments/input/camSony1_L.mp4 --input experiments/results/feat-063-m3/vitpose/camSony1_L --out experiments/results/feat-063-m4/new/camSony1_L_pink_id --draw-start 0 --draw-end 2999` を実行し、続けて `uv run python {M4}/compare_pink_outputs.py --old-dir experiments/results/feat-063-m4/old/camSony1_L_json_pink_id --new-base experiments/results/feat-063-m4/new/camSony1_L_pink_id --input-base experiments/results/feat-063-m3/vitpose/camSony1_L --old-vis experiments/results/feat-063-m4/old/vis_pink_id_filter_camSony1_L.mp4 --new-vis experiments/results/feat-063-m4/new/vis_pink_id_filter_camSony1_L.mp4 --summary experiments/results/feat-063-m4/compare.json` を実行する。実測を記録して照合する | Claude Code 本体 |
| E | 判定（`compare.json` の `passed` 真、`new_rss.json` の `pass_growth` 真）を `experiment_log.md` に記録し、利用者の手動テスト（ステップ 7）に進む | Claude Code 本体 |

フェーズ B と D の利用者の承認は、それぞれの実行の前に得る（フェーズ D はフェーズ C の実装の後になるため、1 回の承認にまとめない）。フェーズ B で乖離が出た場合は原因を記録するまでフェーズ C に進まない。`compare.json` の `passed` 偽、または `pass_growth` 偽の場合は、その場で直さずに中断し、原因を調べて報告する（`CLAUDE.md`「ロードマップの改訂（再計画）」）。

## 6. テスト

### 6.1 テストケース（`tests/scripts/test_postprocess_pink_id.py`）

共通の準備（`tmp_path` に作る。ヘルパー関数 `make_env(tmp_path, frames)` にまとめる）:

- **合成動画** `cam01.mp4`: `cv2.VideoWriter(パス, cv2.VideoWriter_fourcc(*"mp4v"), 30.0, (64, 64))` で 10 フレームを書く。各フレームは黒（全画素 0）の上に、`[8:24, 8:24]`（y, x）の範囲を BGR `(180, 105, 255)` で塗った画像（HSV に直すと `(165, 150, 255)` で、既定の HSV 範囲のマゼンタ・ピンク赤尾部に入ることを本環境で確認済み）
- **入力の新形式** `in/cam01`: `PoseStoreWriter(str(tmp_path / "in" / "cam01"), "cam01", 30.0)` で、引数 `frames` の各フレーム番号 `i` について `write(i, i / 30.0, {"version": 1.3, "people": [人物 A, 人物 B]})` を書く。人物 A は `{"person_id": [-1], "pose_keypoints_2d": kA, "bbox": [8.0, 8.0, 24.0, 24.0], "bbox_score": 0.9}`、人物 B は `{"person_id": [-1], "pose_keypoints_2d": [0.0] * 78, "bbox": [40.0, 40.0, 56.0, 56.0], "bbox_score": 0.8}`。`kA` は長さ 78 の 0.0 の list で、胴体の 4 点（インデックス 5・6・11・12）の (x, y, 信頼度) を (8, 8, 0.9)・(24, 8, 0.9)・(8, 24, 0.9)・(24, 24, 0.9) にしたもの
- 既定の `frames` は「0〜11 のうち 4 を除く 11 個」（動画は 10 フレームなので 10・11 は動画のフレーム数以上）
- 各ケースの「入力・引数」の欄に書いた引数がすべてで、ほかの引数は与えない（必須の `--video` と `--input` は各ケースに書いてある）
- 実行は `monkeypatch.setattr(sys, "argv", ["postprocess_pink_id.py", ...引数])` の後に `postprocess_pink_id.main()` を呼ぶ。`sys.exit` は `pytest.raises(SystemExit)` で受け、`.value.code` を見る。標準出力と標準エラー出力は `capsys` で読む

付与キー以外の比較は、出力の各人物から付与キー（`pink_id`・`pink_ratio`・`bb_index`・`iou_with_prev`・`selection_score`、keypoint-rect では加えて `roi_mode`・`roi_bbox`）を除いた dict を、入力の同じ人物と `==` で比べる。

| ID | 要求 | 入力・引数 | 期待結果 |
|---|---|---|---|
| P1 | FR-001-2〜4、FR-002-1〜3 | 既定の `frames`。`--video {tmp}/cam01.mp4 --input {tmp}/in/cam01 --out {tmp}/out/cam01_pink --no-visualize` | 正常終了（例外なし）。出力の読み出し器で、ヘッダの `video` が `"cam01"`、`fps` が `30.0`。`frame_idx` の列が `[0, 1, 2, 3, 5, 6, 7, 8, 9]`。各フレームレコードの `elapsed_sec` が入力の同じフレームの値と `==`。各フレームで人物 A の `pink_id` が 1、人物 B の `pink_id` が -1、`bb_index` がそれぞれ 0・1。各人物の付与キー以外が入力と `==`、フレームレコードのトップレベルのキーの集合が `{"version", "people", "frame_idx", "elapsed_sec"}`。標準出力に `Frames without record: 1` の行がある |
| P2 | FR-002-5、FR-003-2 | 既定の `frames`。`--video {tmp}/cam01.mp4 --input {tmp}/in/cam01`（`--out`・`--vis-out-dir`・`--visualize` を省略） | `{tmp}/in/cam01_pink_id.jsonl.gz` と `.idx.jsonl` がある。確認動画 `{tmp}/in/vis_pink_id_filter_cam01.mp4` があり、`CAP_PROP_FRAME_COUNT` が 9（レコードのないフレーム 4 は書かれない。改修前と同じ） |
| P3 | FR-002-3（keypoint-rect） | P1 の引数に `--roi-mode keypoint-rect` | 正常終了。各フレームで人物 A の `roi_mode` が `"keypoint-rect"`、`roi_bbox` が `[8, 8, 24, 24]`、`pink_id` が 1。人物 B の `roi_bbox` が `None` |
| P4 | FR-005-1 | 入力を作らない（合成動画は作る）。`--video {tmp}/cam01.mp4 --input {tmp}/none/cam01 --out {tmp}/out/x --no-visualize` | `SystemExit` の `code` が 1。標準出力に `ERROR: ` で始まる行がある。`{tmp}/out/x.jsonl.gz`・`.idx.jsonl` がない |
| P5 | FR-005-2 | 既定の `frames`。`--video {tmp}/cam01.mp4 --input {tmp}/in/cam01 --out {tmp}/in/cam01 --no-visualize` | `SystemExit` の `code` が 1。入力の 2 ファイルのバイト列が実行前と同じ |
| P6 | FR-005-3 | 既定の `frames`。事前に `{tmp}/out/cam01_pink.jsonl.gz` に `b"old"` を書いておき、P1 と同じ引数 | 正常終了。出力の読み出し器の `len` が 9 |
| P7 | FR-005-4 | 既定の `frames`。`monkeypatch.setattr(postprocess_pink_id, "select_pink_bbox", 3 回目の呼び出しで RuntimeError を送出する関数)`（1・2 回目は元の関数を呼ぶ）。P1 と同じ引数 | `RuntimeError` が送出される。`{tmp}/out/cam01_pink.jsonl.gz`・`.idx.jsonl` がない |
| P8 | FR-001-1 | 既定の `frames`。`--video {tmp}/cam01.mp4 --json-dir {tmp}/in --input {tmp}/in/cam01 --no-visualize`（必須の引数をすべて与えたうえで旧オプションを加える） | `SystemExit` の `code` が 2（`argparse` が未知のオプションを拒否する）。標準エラー出力に `unrecognized arguments: --json-dir` を含む |
| P9 | FR-005-4（書き出し器の作成中の失敗） | 既定の `frames`。事前に `{tmp}/out/cam01_pink.idx.jsonl` という名前のディレクトリを作っておく（書き出し器は本体ファイルを開いた後、索引ファイルを開くときに `IsADirectoryError` を送出する）。P1 と同じ引数 | `IsADirectoryError` が送出される。`{tmp}/out/cam01_pink.jsonl.gz` がない。`{tmp}/out/cam01_pink.idx.jsonl` のディレクトリは残っている |

既存の 42 件と合わせて 51 件が合格する。

### 6.2 実行と結果の保存

```
uv run pytest tests/scripts -v 2>&1 | tee tests/results/feat-063_test_result.txt
```

## 7. ログ・デバッグ設計

- 改修後の `postprocess_pink_id.py` は、改修前と同じく `print` だけを使う。追加・変更する表示は 4.1 の手順 1・3・4・8・14 の行だけ
- 読み出し器の警告（`pose_store` のロガー）は、`logging` を設定しないため Python の既定（WARNING 以上を標準エラー出力）で出る。`measure_rss.py` の `--log` に残るため、出た場合は `experiment_log.md` に記録する

## 8. 設計判断の記録（ADR）

| # | 判断 | 採用案 | 却下案と理由 |
|---|---|---|---|
| ADR-1 | 入力の読み方 | 動画の読み進めに合わせて `iter_frames()` から 1 件ずつ取り出す | `get(frame_idx)` をフレームごとに呼ぶ: 同じ結果だが、ブロックの位置を毎回二分探索する分だけ手数が増え、利点がない |
| ADR-2 | CLI | `--json-dir`・`--out-dir` を削除し、`--input`・`--out`（ベースパス）を加える | 旧名のまま意味だけ変える: ディレクトリではなくなるため名前が誤解を招く。両方を受け付ける: 旧形式を残さない方針（`roadmap.md` 前提 A6） |
| ADR-3 | 既存の出力 | 置き換える | `--overwrite` を必須にする: 改修前は確認なしに上書きしており、使い方が変わる |
| ADR-4 | 途中の例外での出力 | 削除する | 残す: 圧縮を終えたブロックまで読めるため、完了した出力と区別できない（M3 ADR-5） |
| ADR-5 | 出力のブロック行数 | `pose_store` の既定値 | 入力のヘッダの `block_lines` を引き継ぐ: 引き継ぐ必要がない（既定値は M2 で決めた値で、読み出しはヘッダのブロック行数を使わない） |
| ADR-6 | 改修前との比較の方法 | 改修の前に、改修前のスクリプトで基準実行をして出力を残し、改修後の出力と全フレームで比べる | 既存の `pink_id` 付与後の出力（`camSony1_L_speedup_downstream/track_pink_json/`）と比べる: 入力（`track_json`）と実行時のオプションが記録されておらず、同じ条件か確かめられない |
| ADR-7 | メモリの判定方法 | 1 回の実行の中で、序盤（10%）の最大値と全体の最大値を比べる | 長さの違う入力で 2 回実行して比べる: 入力を短くしても動画は最後まで読むため、処理の長さが変わらない。動画を切り出すと入力の準備が増える |
| ADR-8 | 確認動画の比較 | ファイルの MD5 の一致 | 復号したフレームの比較: 同じフレームを mp4v で書くと同じバイト列になることを確認済みで、MD5 で足りる |
| ADR-9 | `main()` のシグネチャ | 変えない（テストは `sys.argv` を差し替える） | `main(argv)` に変える: 要求にない変更 |
