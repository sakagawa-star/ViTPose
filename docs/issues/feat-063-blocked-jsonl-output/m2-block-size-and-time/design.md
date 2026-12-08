# feat-063 M2 機能設計書: ブロック行数と経過時間の取得方法の決定

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.2 `measure_block_size.py`、6 実施手順（フェーズ C・D） |
| FR-002 | 4.1 `measure_elapsed.py`、6 実施手順（フェーズ B・D） |
| FR-003 | 5.4 既定値の更新、6 実施手順（フェーズ E） |
| FR-004 | 5.1〜5.3 `pose_store.py` の修正、7 テスト |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 | 作成・変更する者 |
|---|---|---|---|
| `scripts/pose_store.py` | 変更 | FR-004 の修正（5.1〜5.3）、FR-003 の既定値の更新（5.4） | 実装者（フェーズ A・E） |
| `tests/scripts/test_pose_store.py` | 変更 | T2 の変更と T24〜T27 の追加（7 節） | 実装者（フェーズ A） |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果 | 実装者（フェーズ A・E） |
| `docs/issues/feat-063-blocked-jsonl-output/m2-block-size-and-time/measure_elapsed.py` | 新規 | 経過時間の測定（4.1） | 実装者（フェーズ A） |
| `docs/issues/feat-063-blocked-jsonl-output/m2-block-size-and-time/measure_block_size.py` | 新規 | ブロック行数の測定（4.2） | 実装者（フェーズ A） |
| `docs/issues/feat-063-blocked-jsonl-output/m2-block-size-and-time/experiment_log.md` | 新規 | 予測・実測・照合の記録（6 節） | Claude Code 本体（フェーズ B〜D） |
| `experiments/results/feat-063-m2/` 配下 | 新規（git 管理外） | 測定の出力（3 節） | 測定スクリプト |

上記以外のファイルは変更しない。以下、`docs/issues/feat-063-blocked-jsonl-output/m2-block-size-and-time/` を `{M2}` と書く。

### 2.2 依存関係

- `{M2}/measure_elapsed.py` は標準ライブラリ（`argparse`・`csv`・`json`・`os`・`sys`・`time`）と `cv2` を import する。`pose_store` は import しない
- `{M2}/measure_block_size.py` は標準ライブラリ（`argparse`・`json`・`logging`・`os`・`random`・`re`・`statistics`・`sys`・`time`・`pathlib`）と `pose_store` を import する。`pose_store` は、スクリプトの位置から求めたリポジトリのルート（`Path(__file__).resolve().parents[4]`）の `scripts` を `sys.path` の先頭に加えてから import する
- `scripts/pose_store.py` の依存は M1 から変えない（標準ライブラリのみ）

## 3. 技術スタック・入出力

- Python 3.10.16（uv 仮想環境）、opencv-python 4.13.0.92、pytest 9.2.0。新たなライブラリは導入しない
- 実行はすべてリポジトリのルートで `uv run python ...` / `uv run pytest ...` で行う

| 種別 | パス | 形式 |
|---|---|---|
| 入力（動画） | `experiments/input/camSony1_L.mp4` | MP4。公称 30.0 fps、321,239 フレーム、960×540 |
| 入力（旧形式） | `experiments/results/camSony1_L_json-speedup/camSony1_L_json/camSony1_L_{6桁}.json` | 1 フレーム 1 ファイルの JSON（321,239 ファイル） |
| 出力 | `experiments/results/feat-063-m2/elapsed.csv` | 経過時間の測定値（4.1） |
| 出力 | `experiments/results/feat-063-m2/elapsed_summary.json` | 経過時間の集計と判定（4.1） |
| 出力 | `experiments/results/feat-063-m2/block_{N}/camSony1_L.jsonl.gz`・`.idx.jsonl` | 候補 N ごとの新形式（4.2） |
| 出力 | `experiments/results/feat-063-m2/block_size_summary.json` | ブロック行数の測定値と判定（4.2） |

## 4. 測定スクリプトの詳細設計

### 4.1 `measure_elapsed.py`（FR-002）

#### CLI

| 引数 | 型 | 既定値 | 意味 |
|---|---|---|---|
| `--video` | str | 必須 | 入力動画のパス |
| `--out` | str | 必須 | 測定値の CSV の出力パス |
| `--summary` | str | 必須 | 集計の JSON の出力パス |
| `--expected-frames` | int | None | 期待するフレーム数。与えた場合だけ FR-002 基準 1 を判定する |
| `--limit` | int | None | 先頭から読む最大フレーム数（動作確認用）。None なら最後まで読む |

出力先の親ディレクトリがなければ作る（`os.makedirs(..., exist_ok=True)`）。既存の出力ファイルは上書きする。

#### 処理手順

1. `cap = cv2.VideoCapture(video)`。`cap.isOpened()` が偽なら、標準エラー出力に `cannot open video: {video}` を書いて終了コード 1 で終わる
2. `fps = cap.get(cv2.CAP_PROP_FPS)`。`fps <= 0` なら標準エラー出力に `invalid fps: {fps}` を書いて終了コード 1
3. 開始時刻 `t0 = time.perf_counter()`
4. `i = 0` から次を繰り返す: `limit` が None でなく `i >= limit` なら終える。`ok, _ = cap.read()`。`ok` が偽なら終える。`ms = cap.get(cv2.CAP_PROP_POS_MSEC)` を読み、CSV に `i, ms` の 1 行を書き、`ms / 1000.0` をリストに加える。`i += 1`
5. `cap.release()`。所要時間 `elapsed_wall = time.perf_counter() - t0`
6. 集計（`t[i]` を取得経過時間、`n` を読めたフレーム数、`half = 0.5 / fps` とする）:
   - `n == 0` の場合は、標準エラー出力に `no frames read` を書いて終了コード 1
   - `diffs = [t[i] - t[i-1] for i in 1..n-1]`（`n == 1` なら空）
   - `dev = [abs(t[i] - i / fps) for i in 0..n-1]`
7. 判定:
   - `pass_count`: `expected_frames` が None なら `null`、それ以外は `n == expected_frames`
   - `pass_first_zero`: `t[0] == 0.0`
   - `pass_increasing`: `diffs` のすべてが `> 0`（`diffs` が空なら真）
   - `pass_within_half_frame`: `max(dev) < half`
   - `passed`: 上の 4 つのうち `null` でないものがすべて真
8. 集計 JSON を書き、同じ内容を標準出力にも書く。終了コード 0（判定が不合格でも 0。不合格は JSON の `passed` で表す）

CSV の形式: 1 行目は見出し `frame_idx,pos_msec`。2 行目以降は `i`（int）と `ms`（float を `repr` した文字列。`csv.writer` に float をそのまま渡す）。

集計 JSON のキー（この順。`json.dump(..., indent=2)`）:

| キー | 型 | 値 |
|---|---|---|
| `video` | str | `--video` の値 |
| `fps` | float | `CAP_PROP_FPS` |
| `half_frame_sec` | float | `half` |
| `frames_read` | int | `n` |
| `expected_frames` | int または null | `--expected-frames` |
| `limit` | int または null | `--limit` |
| `first_elapsed_sec` | float | `t[0]` |
| `diff_min_sec` / `diff_max_sec` | float または null | `diffs` の最小・最大（空なら null） |
| `non_increasing_count` | int | `diffs` のうち `<= 0` の個数 |
| `max_abs_dev_sec` | float | `max(dev)` |
| `max_abs_dev_frame` | int | `dev` が最大になる最初のフレーム番号 |
| `wall_sec` | float | `elapsed_wall` |
| `pass_count` / `pass_first_zero` / `pass_increasing` / `pass_within_half_frame` / `passed` | bool または null | 手順 7 |

### 4.2 `measure_block_size.py`（FR-001）

#### CLI

| 引数 | 型 | 既定値 | 意味 |
|---|---|---|---|
| `--json-dir` | str | 必須 | 旧形式の JSON ディレクトリ |
| `--stem` | str | 必須 | ファイル名の動画名部分（例: `camSony1_L`）。ヘッダの動画名にも使う |
| `--fps` | float | 必須 | ヘッダの公称 fps、および経過時間（名目経過時間）の計算に使う |
| `--out-dir` | str | 必須 | 出力先ディレクトリ |
| `--summary` | str | 必須 | 集計の JSON の出力パス |
| `--candidates` | str | `100,300,1000,3000,10000` | 候補のブロック行数（カンマ区切りの int） |
| `--repeats` | int | 3 | 時間の測定の繰り返し回数 |
| `--random-count` | int | 1000 | ランダム取り出しのフレーム数 |
| `--seed` | int | 0 | ランダム取り出しのフレーム番号を選ぶ乱数の種 |
| `--limit` | int | None | 先頭から使う最大ファイル数（動作確認用）。None なら全ファイル |

モジュール定数（判定の閾値。`requirements.md` FR-001 基準 2 の値）: `SIZE_RATIO_MAX = 1.05`、`REVERSE_RATIO_MAX = 1.2`、`RANDOM_MS_MAX = 50.0`

#### 処理手順

1. 入力の列挙: `--json-dir` 直下のファイル名のうち、正規表現 `^{re.escape(stem)}_(\d{6})\.json$` に一致するものを集め、フレーム番号（6 桁の int）の昇順に並べる。一致しないファイルは無視する。`limit` が None でなければ先頭の `limit` 件だけを使う。0 件なら標準エラー出力に `no input json` を書いて終了コード 1
2. 書き出し（候補ごとに、`--candidates` の順に）:
   - `base = {out_dir}/block_{N}/{stem}`。`{out_dir}/block_{N}` を `os.makedirs(..., exist_ok=True)` で作る
   - `PoseStoreWriter(base, video=stem, fps=fps, block_lines=N, overwrite=True)` を `with` で使い、入力のファイルを順に `json.load`（UTF-8）して `write(frame_idx, frame_idx / fps, frame)` する
   - 書き込みの所要時間 `write_sec`（最初のファイルを開く直前から `with` を抜けた直後まで。`time.perf_counter`）
   - `body_bytes`・`index_bytes`（`os.path.getsize`）、`size_bytes = body_bytes + index_bytes`
   - 確認: `PoseStoreReader(base)` の `len` が入力ファイル数と一致しなければ、標準エラー出力に `frame count mismatch: block_lines={N}` を書いて終了コード 1
3. ランダム取り出しのフレーム番号: `random.Random(seed).sample(frame_list, k)`（`frame_list` は手順 1 のフレーム番号のリスト、`k = min(random_count, len(frame_list))`）。全候補・全回で同じ列を使う
4. 時間の測定: `rep` を 0 から `repeats - 1` まで回し、その内側で候補を `--candidates` の順に回す（候補を交互に測り、測定中の負荷の変動を候補間でならす）。各候補で次の 3 つをこの順に測る。いずれも読み出し器を開く処理と閉じる処理は時間に含めない
   - 順読み: 新しい `PoseStoreReader(base)` を開き、`t0` → `for _ in r.iter_frames(): pass` → `t1`、`forward_sec = t1 - t0`。閉じる
   - 逆読み: 新しい読み出し器で同様に `iter_frames_reverse()`、`reverse_sec`
   - ランダム取り出し: 新しい読み出し器で、`t0` → 手順 3 の各フレーム番号で `r.get(f)` → `t1`、`random_ms = (t1 - t0) / k * 1000`。`get` が `None` を返したら標準エラー出力に `get returned None: block_lines={N} frame={f}` を書いて終了コード 1
5. 集計: 候補ごとに `forward_median`・`reverse_median`・`random_median_ms` を `statistics.median` で求める。`min_size = min(size_bytes)`
6. 判定（候補ごと）:
   - `size_ratio = size_bytes / min_size`、`pass_size = size_ratio <= SIZE_RATIO_MAX`
   - `reverse_ratio = reverse_median / forward_median`、`pass_reverse = reverse_ratio <= REVERSE_RATIO_MAX`
   - `pass_random = random_median_ms <= RANDOM_MS_MAX`
   - `passed = pass_size and pass_reverse and pass_random`
   - `adopted` = `passed` が真の候補のうち最小の `block_lines`。なければ `null`
7. 集計 JSON を書き（`json.dump(..., indent=2)`）、候補ごとに 1 行の表（`block_lines`、`size_bytes`、`size_ratio`、`forward_median`、`reverse_median`、`reverse_ratio`、`random_median_ms`、`passed`）を標準出力に書く。終了コード 0（不合格の候補があっても 0）

集計 JSON のキー:

- トップレベル（この順）: `json_dir`、`stem`、`fps`、`input_frames`（int）、`limit`、`repeats`、`random_count`（= `k`）、`seed`、`thresholds`（`{"size_ratio_max": 1.05, "reverse_ratio_max": 1.2, "random_ms_max": 50.0}`）、`candidates`（下記の list。`--candidates` の順）、`adopted`（int または null）
- `candidates` の各要素（この順）: `block_lines`、`body_bytes`、`index_bytes`、`size_bytes`、`write_sec`、`forward_sec`（list、`repeats` 個）、`reverse_sec`（list）、`random_ms`（list）、`forward_median`、`reverse_median`、`random_median_ms`、`size_ratio`、`reverse_ratio`、`pass_size`、`pass_reverse`、`pass_random`、`passed`

### 4.3 エラーハンドリングと境界条件（測定スクリプト共通）

| 事象 | 振る舞い |
|---|---|
| 引数の不足・型の誤り | `argparse` の既定のエラー（終了コード 2） |
| `--candidates` に int でない値、または 1 未満の値 | 標準エラー出力に `invalid candidates: {値}` を書いて終了コード 1 |
| `--repeats`・`--random-count` が 1 未満 | 標準エラー出力に `invalid {引数名}: {値}` を書いて終了コード 1 |
| 入力 JSON が読めない（`json.JSONDecodeError`・`OSError`） | 例外をそのまま送出する（捕捉しない。終了コード 1） |
| `pose_store` の警告（`measure_block_size.py` のみ） | 標準エラー出力に流す（`measure_block_size.py` の `main` の冒頭で `logging.basicConfig(level=logging.WARNING)` を呼ぶ）。正常な測定では出ない |
| ディスク容量不足 | `OSError` をそのまま送出する |

ログは上記の標準エラー出力と、4.1・4.2 の標準出力だけとする。

## 5. `pose_store.py` の修正（FR-003・FR-004）

M1 の `m1-format-module/design.md` の規定は、本節で変える点を除いてそのまま有効である。

### 5.1 `block_lines` の bool の拒否（FR-004 基準 1）

M1 `design.md` 4.1 の入力検査「ブロック行数」の条件を、「`block_lines` が int でない（bool も拒否）、または 1 未満」と読む。現在の実装（`isinstance(block_lines, bool)` で拒否）はこの規定どおりであり、コードは変えない。T24 で確認する。

### 5.2 索引ヘッダの `header_length` の検査（FR-004 基準 2）

M1 `design.md` 4.3 手順 2 の索引ヘッダの検査に、次の条件を加える: 「`header_length` のキーがない、または値が 0 以上の int（bool を除く）でない場合も、索引ヘッダが不正とする」。不正とした場合の扱い（警告「index header is invalid; rebuilding from body」を 1 回出し、本体ファイルから走査する。「index is incomplete」の警告は出さない）は M1 のとおり。

実装: `PoseStoreReader._build_blocks` で `use_index = True` とする条件に、`header_length` の上記の検査を加える。条件を満たさなければ既存の `else` 節（`index_header_invalid = True` と警告）に進む。

### 5.3 `__init__` の例外時にファイルを閉じる（FR-004 基準 3）

- `PoseStoreWriter.__init__`: 本体ファイルを開いた後の処理（索引ファイルを開く、ヘッダメンバーと索引ヘッダを書く）で例外が出たら、それまでに開いたファイル（本体ファイル、開けていれば索引ファイル）を閉じてから、元の例外をそのまま送出する。閉じる処理で出た `OSError` は無視する（元の例外を優先する）。作成されたファイルは削除しない
- `PoseStoreReader.__init__`: 本体ファイルを開いた後の処理（ヘッダの読み込みと検査、`_build_blocks`）で例外が出たら、本体ファイルを閉じてから元の例外をそのまま送出する。送出する例外の型とメッセージは M1 のまま変えない（`cannot read header`・`unsupported format: ...` を含む）

実装の形（意図の伝達用。そのまま写すことを要求しない）:

```python
self._body = open(body_path, "wb")
self._index = None
try:
    self._index = open(index_path, "wb")
    ...  # ヘッダメンバーと索引ヘッダを書く
except BaseException:
    for f in (self._body, self._index):
        if f is not None:
            try:
                f.close()
            except OSError:
                pass
    raise
```

### 5.4 既定値の更新（FR-003。フェーズ E でだけ行う）

フェーズ D で利用者が承認した採用値を `N_adopted` とする。`scripts/pose_store.py` の `DEFAULT_BLOCK_LINES: int = 1000` を `DEFAULT_BLOCK_LINES: int = {N_adopted}` に変える。ほかは変えない。`N_adopted` が 1000 の場合は変更しない（テストの再実行だけ行う）。

## 6. 実施手順

| フェーズ | 内容 | 行う者 |
|---|---|---|
| A | 実装: 5.1〜5.3 の修正、7 節のテスト、4.1・4.2 のスクリプト。テストの全件実行と、スクリプトの動作確認（下記） | Sonnet 実装者 |
| B | 経過時間の測定: 予測を `experiment_log.md` に書く → 利用者の承認を得て実行 → 照合 | Claude Code 本体 |
| C | ブロック行数の測定: B の実測を踏まえて予測を書く → 利用者の承認を得て実行 → 照合 | Claude Code 本体 |
| D | 判定: `requirements.md` FR-001・FR-002 の基準で判定し、結果を `experiment_log.md` に書いて利用者の承認を得る | Claude Code 本体 |
| E | 既定値の更新（5.4）とテストの全件実行 | Sonnet 実装者 |

フェーズ A の動作確認（実データの全量は使わない。出力は `/tmp` ではなく、Claude Code が指定するスクラッチディレクトリ `{SCRATCH}` に置く）:

```bash
uv run python {M2}/measure_elapsed.py --video experiments/input/camSony1_L.mp4 --limit 300 --out {SCRATCH}/elapsed.csv --summary {SCRATCH}/elapsed_summary.json
uv run python {M2}/measure_block_size.py --json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --stem camSony1_L --fps 30.0 --limit 3000 --repeats 1 --random-count 100 --out-dir {SCRATCH}/block --summary {SCRATCH}/block_size_summary.json
```

確認すること: どちらも終了コード 0。`elapsed_summary.json` の `frames_read` が 300。`block_size_summary.json` の `input_frames` が 3000 で、`candidates` が 5 要素。測定値の合否は問わない（動作確認であり判定ではない）。

フェーズ B のコマンド:

```bash
uv run python {M2}/measure_elapsed.py --video experiments/input/camSony1_L.mp4 --expected-frames 321239 --out experiments/results/feat-063-m2/elapsed.csv --summary experiments/results/feat-063-m2/elapsed_summary.json
```

フェーズ C のコマンド（`--fps` はフェーズ B の `elapsed_summary.json` の `fps` の値を使う。2026-12-07 の調査では 30.0）:

```bash
uv run python {M2}/measure_block_size.py --json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --stem camSony1_L --fps 30.0 --out-dir experiments/results/feat-063-m2 --summary experiments/results/feat-063-m2/block_size_summary.json
```

B・C は時間がかかるため、Bash の `run_in_background` で実行する。測定中は同じマシンでほかの重い処理（GPU 推論、別の測定）を行わない。

`experiment_log.md` の構成: フェーズごとに「直前予測（`requirements.md` 4 節の項目と、乖離とみなす範囲）」「実行（日時・コマンド・終了コード）」「実測（集計 JSON の値）」「照合（予測との差と、乖離した場合の原因）」の 4 項目。フェーズ D に判定結果（基準ごとの合否と採用値）と利用者の承認を書く。

判定後の扱い:

| 結果 | 次の行き先 |
|---|---|
| ブロック行数が採用でき、取得経過時間が合格 | フェーズ E → M2 の完了確認（ステップ7） |
| ブロック行数が採用でき、取得経過時間が不合格 | 作業を止めて利用者に報告する。代替の取得方法は `requirements.md` を改訂し、レビューを経てから評価する（`roadmap.md` M2） |
| 合格する候補がない | 作業を止めて利用者に報告し、`roadmap.md` を改訂する |

## 7. テスト

### 7.1 テストケース（`tests/scripts/test_pose_store.py` に追加・変更）

既存の補助関数（`make_frame`・`expected`・`write_frames`・`read_index`、フィクスチャ `t1`）をそのまま使う。

| ID | 要求 | 内容 | 期待結果 |
|---|---|---|---|
| T2（変更） | FR-003 | ブロック行数を省略して 1,500 フレーム書く（内容は M1 のまま） | ヘッダの `block_lines` が `pose_store.DEFAULT_BLOCK_LINES` と等しい。ブロック記録の行数が `math.ceil(1500 / pose_store.DEFAULT_BLOCK_LINES)`（既定値の値に依存しない形に変える。`import math` を加える） |
| T24 | FR-004-1 | `block_lines=True` と `block_lines=False` でそれぞれ書き出し器を作る | どちらも `ValueError` |
| T25 | FR-004-2 | T1 と同じ条件で書いて閉じた後、索引ファイルの 1 行目を次の 2 通りに書き換え（2 行目以降はそのまま）、読み出し器で開く。(i) `{"format":"pose-store-index","format_version":1}`（`header_length` なし）(ii) `{"format":"pose-store-index","format_version":1,"header_length":-1}`。`pytest.mark.parametrize` で 2 件にする | どちらも `KeyError` が出ず、`len == 2500`、`iter_frames()` が `[expected(i) for i in range(2500)]` と `==`。`caplog` の `pose_store` の WARNING がちょうど 1 件で、`index header is invalid` を含む |
| T26 | FR-004-3 | `monkeypatch.setattr(pose_store, "open", 記録用の関数, raising=False)` で、`pose_store` 内の `open` を「組み込みの `open` を呼び、返したファイルオブジェクトをリストに記録して返す」関数に差し替える。`tmp_path / "cam01.idx.jsonl"` をディレクトリとして作っておき、`PoseStoreWriter(str(tmp_path / "cam01"), "cam01", FPS, overwrite=True)` を作る | `IsADirectoryError` が送出される。記録したファイルオブジェクトが 1 個以上あり、すべて `closed` が真 |
| T27 | FR-004-3 | T1 と同じ条件で書いた後、T26 と同じ `open` の差し替えを行い、`monkeypatch.setattr(PoseStoreReader, "_build_blocks", RuntimeError("simulated") を送出する関数)` として読み出し器を作る | `RuntimeError` が送出される。記録したファイルオブジェクトが 1 個以上あり、すべて `closed` が真 |

### 7.2 実行と結果の保存

リポジトリのルートで `uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1` を実行し、終了コードが 0、集計行が `29 passed`（M1 までの 24 件 + T24 の 1 件 + T25 の 2 件 + T26・T27 の 2 件）で `failed`・`error`・`skipped` を含まないことを確認する。フェーズ E でも同じコマンドで同じ件数を確認する。

測定スクリプト（4.1・4.2）は実験用のコードであり、自動テストは作らない。フェーズ A の動作確認で代える。

## 8. 設計判断の記録（ADR）

| ID | 採用 | 却下案と理由 |
|---|---|---|
| ADR-1 | 経過時間は `read()` の成功直後に `CAP_PROP_POS_MSEC` を読む | `grab()` の後に読む案: 現行パイプライン（`run_halpe26_pipeline_yolo11.py`）は `cap.read()` でフレームを読むため、M6 で組み込むときと同じ呼び方で検証する |
| ADR-2 | ブロック行数の測定に書く経過時間は名目経過時間（フレーム番号 ÷ fps） | 取得経過時間を使う案: 動画の全フレームを再び読む必要があり、測定が長くなる。経過時間の値は 1 行あたり十数バイトで、候補間のサイズの比にほとんど影響しない |
| ADR-3 | 時間は 3 回の中央値、候補を交互に測る | 1 回だけ測る案: 測定中の負荷の変動で判定が変わりうる。候補ごとに続けて測る案: 変動が特定の候補に偏る |
| ADR-4 | 書き込み時間は記録だけにし、判定に使わない | 判定に使う案: 旧形式 JSON の読み込み時間が含まれ、形式の速度を表さない（`requirements.md` 5 節） |
| ADR-5 | ランダム取り出しは読み出し器を 1 つ開いて 1,000 回 `get` する | 1 回ごとに開き直す案: 開く処理（索引の読み込み）の時間が入り、ブロック行数の影響が見えにくくなる |
