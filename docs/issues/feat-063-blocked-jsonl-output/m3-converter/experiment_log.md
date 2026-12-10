# feat-063 M3 実験ログ

判定基準は `requirements.md`（FR-001・FR-002・FR-004）を参照する。本書には予測・実行・実測・照合だけを書く。

## フェーズ A の動作確認（参考。判定ではない）

2026-12-08、実装者がスクラッチディレクトリで、ViTPose の出力の先頭 300 ファイルを使って実行した。

- 変換ツール: 終了コード 0。`written frames: 300`、`missing frame numbers: 0`、`ignored entries: 0`、`fps: 30.0`、`block_lines: 100`、`wall_sec: 0.2`
- 確認スクリプト: 終了コード 0、`passed` 真（8 項目すべて合格、不一致 0 件）。`max_abs_dev_nominal_sec` 約 1.8e-15 秒
- 不足・余剰の検出の確認（JSON を 1 つ追加して再実行）: 終了コード 2、`passed` 偽。`count`・`iterated` が偽（`json_count` 301、`record_count` 300）、`frame_idx`・`content`・`elapsed_csv`・`elapsed_nominal` が各 1 件の不一致（フレーム番号 300）。期待どおり

## フェーズ B: ViTPose の出力の変換と確認

### 直前予測（2026-12-08）

根拠:
- 入力 `experiments/results/camSony1_L_json-speedup/camSony1_L_json/` は、ディレクトリ内の項目が 321,239 個で、すべて旧形式の JSON（`ls -f` で確認）
- M2 で同じ入力をブロック行数 100 で書いた合計サイズは 155,831,280 バイト。M2 では経過時間に名目経過時間を書いたが、取得経過時間との差は最大 1.8e-12 秒で、JSON の数値表記の桁数がフレームによって数文字変わる程度
- M2 の書き込み時間は、ファイルがキャッシュに乗っていない初回で 157.7 秒、乗った後で約 30 秒。動画の全フレームの読み込みは 56.7 秒（M2 フェーズ B）。変換ツールは両者を同じループで交互に行う

| 項目 | 予測 | 乖離とみなす範囲 |
|---|---|---|
| 書いたフレーム数 | 321,239 | 321,239 以外 |
| 飛んでいたフレーム番号の数（`missing frame numbers`） | 0 | 0 以外 |
| `ignored entries` | 0 | 0 以外 |
| 本体ファイルと索引ファイルの合計サイズ | 約 155.8MB（155,831,280 バイトの ±0.5%） | 155.0〜156.6MB の外 |
| 変換の所要時間（`wall_sec`） | 約 120 秒（キャッシュ済みの書き込み 30 秒 + 動画の読み込み 57 秒 + JSON の読み込み。キャッシュに乗っていなければ約 220 秒） | 60〜400 秒の外 |
| 確認スクリプトの各確認（`files`・`header`・`count`・`iterated`・`frame_idx`・`content`・`elapsed_csv`・`elapsed_nominal`） | すべて合格、不一致 0 件 | いずれかが不合格 |
| `max_abs_dev_nominal_sec` | 1e-9 秒未満（M2 の実測 1.82e-12 秒） | 1e-6 秒以上 |
| 判定 | `passed` 真 | 偽 |

### 実行

- 2026-12-08 14:13:57〜14:15:36、利用者の承認を得て実行（フェーズ B・C を続けて行う承認）。変換ツール・確認スクリプトとも終了コード 0
- 変換: `uv run python scripts/convert_json_to_pose_store.py --json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --video experiments/input/camSony1_L.mp4 --out experiments/results/feat-063-m3/vitpose/camSony1_L`（出力は `experiments/results/feat-063-m3/vitpose_convert.log`）
- 確認: `uv run python docs/issues/feat-063-blocked-jsonl-output/m3-converter/verify_conversion.py --json-dir experiments/results/camSony1_L_json-speedup/camSony1_L_json --video experiments/input/camSony1_L.mp4 --base experiments/results/feat-063-m3/vitpose/camSony1_L --elapsed-csv experiments/results/feat-063-m2/elapsed.csv --block-lines 100 --summary experiments/results/feat-063-m3/vitpose_verify.json`

### 実測

| 項目 | 実測 |
|---|---|
| 書いたフレーム数 | 321,239 |
| `missing frame numbers` | 0 |
| `ignored entries` | 0 |
| 合計サイズ | 155,840,730 バイト（本体 155,559,765、索引 280,965） |
| 変換の所要時間（`wall_sec`） | 87.4 秒（確認スクリプトは約 11 秒） |
| 確認スクリプトの各確認 | 8 項目すべて合格。`json_count`・`record_count` とも 321,239、不一致 0 件 |
| `max_abs_dev_nominal_sec` | 1.82e-12 秒 |
| 判定 | `passed` 真 |

### 照合

- すべての項目が予測の範囲内。合計サイズは M2 の 155,831,280 バイトより 9,450 バイト（0.006%）大きい。索引は M2 と同じ 280,965 バイトで、差は本体だけ。経過時間の値が名目経過時間から取得経過時間に変わり、数値表記の桁数が一部のフレームで変わったため（予測の根拠のとおり）
- 所要時間は予測の約 120 秒より短い 87.4 秒（範囲内）。旧形式の JSON がキャッシュに乗っていた（M2 から間がない）と考えられる

## フェーズ C: `pink_id` 付与後の変換と確認

### 直前予測（2026-12-08）

根拠:
- 入力 `experiments/results/camSony1_L_speedup_downstream/track_pink_json/` は、ディレクトリ内の項目が 321,239 個で、すべて旧形式の JSON（`ls -f` で確認）
- 旧形式の JSON の合計（`du --apparent-size`）は 548,654,778 バイトで、ViTPose の出力（509,038,176 バイト）の 1.078 倍。フェーズ B の出力 155.84MB に同じ比を掛けて約 168MB と見込む。`pink_ratio` などの追加の値は圧縮の効き方が違いうるため、範囲を広めに取る
- 所要時間: フェーズ B の 87.4 秒に、JSON の量の比 1.078 を掛けて約 95 秒。この入力は M2 で読んでおらずキャッシュに乗っていない可能性があるため、上限は M2 の初回の書き込み（157.7 秒）+ 動画の読み込み（57 秒）から約 220 秒

| 項目 | 予測 | 乖離とみなす範囲 |
|---|---|---|
| 書いたフレーム数 | 321,239 | 321,239 以外 |
| `missing frame numbers` | 0 | 0 以外 |
| `ignored entries` | 0 | 0 以外 |
| 本体ファイルと索引ファイルの合計サイズ | 約 168MB | 135〜210MB（予測の 0.8〜1.25 倍）の外 |
| 変換の所要時間（`wall_sec`） | 約 95〜220 秒 | 60〜400 秒の外 |
| 確認スクリプトの各確認 | 8 項目すべて合格、不一致 0 件 | いずれかが不合格 |
| `max_abs_dev_nominal_sec` | 1.82e-12 秒（フェーズ B と同じ動画・同じ取り方） | 1e-6 秒以上 |
| 判定 | `passed` 真 | 偽 |

### 実行

- 2026-12-08 14:15:59〜14:19:07（フェーズ B の照合で乖離がないことを確かめてから続けて実行）。変換ツール・確認スクリプトとも終了コード 0
- 変換: `uv run python scripts/convert_json_to_pose_store.py --json-dir experiments/results/camSony1_L_speedup_downstream/track_pink_json --video experiments/input/camSony1_L.mp4 --out experiments/results/feat-063-m3/pink/camSony1_L`（出力は `experiments/results/feat-063-m3/pink_convert.log`）
- 確認: `uv run python docs/issues/feat-063-blocked-jsonl-output/m3-converter/verify_conversion.py --json-dir experiments/results/camSony1_L_speedup_downstream/track_pink_json --video experiments/input/camSony1_L.mp4 --base experiments/results/feat-063-m3/pink/camSony1_L --elapsed-csv experiments/results/feat-063-m2/elapsed.csv --block-lines 100 --summary experiments/results/feat-063-m3/pink_verify.json`
- 出力の合計（`du -sh experiments/results/feat-063-m3`）: 305MB（`requirements.md` 5 節の上限 1GB 以内）

### 実測

| 項目 | 実測 |
|---|---|
| 書いたフレーム数 | 321,239 |
| `missing frame numbers` | 0 |
| `ignored entries` | 0 |
| 合計サイズ | 163,028,788 バイト（本体 162,747,709、索引 281,079） |
| 変換の所要時間（`wall_sec`） | 176.4 秒（確認スクリプトは約 12 秒） |
| 確認スクリプトの各確認 | 8 項目すべて合格。`json_count`・`record_count` とも 321,239、不一致 0 件 |
| `max_abs_dev_nominal_sec` | 1.82e-12 秒 |
| 判定 | `passed` 真 |

### 照合

- すべての項目が予測の範囲内
- 合計サイズは予測の約 168MB に対し 163.0MB（0.97 倍）。旧形式の JSON の量の比（1.078 倍）より、新形式のサイズの比（163.03 ÷ 155.84 = 1.046 倍）が小さい。追加のキー（`track_id`・`pink_id`・`pink_ratio`・`bb_index`・`iou_with_prev`・`selection_score`）は、キー名が全フレームで繰り返されるため、圧縮でよく縮んだと考えられる
- 所要時間は 176.4 秒で、予測の上限寄り（約 220 秒）。フェーズ B の 2 倍で、この入力の旧形式の JSON がキャッシュに乗っていなかったため（予測の根拠のとおり）

## フェーズ D: 判定（2026-12-08）

| 対象 | 基準（`requirements.md`） | 結果 |
|---|---|---|
| ViTPose の出力（フェーズ B） | FR-004 基準 1: FR-001 基準 1〜5、FR-002 基準 2・3 | すべて満たす（`vitpose_verify.json` の `passed` 真） |
| `pink_id` 付与後（フェーズ C） | 同上 | すべて満たす（`pink_verify.json` の `passed` 真） |
| 確認の範囲 | FR-004 基準 2: 全 321,239 フレームを別の確認スクリプトで確認 | 満たす（`record_count` 321,239、`iterated` 真） |
| 自動テスト | FR-001 基準 6・7、FR-002 基準 1、FR-003 | 42 passed（フェーズ A） |

FR-004 は合格。手動テスト（ステップ 7）に進む。

## 差し戻し（`../investigation.md` イテレーション1）

判定基準は `requirements.md` FR-005 を参照する。

### フェーズ E の動作確認（参考。判定ではない）

2026-12-09、実装者がスクラッチディレクトリで、ViTPose の出力の先頭 300 ファイルを `camSony1_L_json/` の下に入れた zip を使って実行した。自動テストは 61 passed。

- 変換ツール（`--json-zip`、`--fps 30`）: 終了コード 0。`written frames: 300`、`missing frame numbers: 0`、`ignored entries: 0`、`fps: 30.0`、`block_lines: 100`、`wall_sec: 0.1`、`video: camSony1_L`、`fps source: --fps 30 (= 30/1)`
- 確認スクリプト（zip）: 終了コード 0、`passed` 真（8 項目すべて合格）
- 不足・余剰の検出の確認（zip に JSON を 1 つ追記して再実行）: 終了コード 2、`passed` 偽。`count`・`iterated` が偽（`json_count` 301、`record_count` 300）、`frame_idx`・`content`・`elapsed_exact` が各 1 件の不一致（フレーム番号 300）。`files`・`prefix_single`・`header` は真。期待どおり

### フェーズ F: 本番データの zip の変換と確認

#### 直前予測（2026-12-09）

根拠:
- 本番データの zip の中は、旧形式の JSON 97,095 個（フレーム番号 0〜97,094、抜けなし、1 つのディレクトリ、接頭辞 1 種類）とディレクトリの項目 1 つ（2026-12-09 に利用者の許可を得て一覧で確認）。展開後の合計 233,824,678 バイト
- フェーズ C（`pink_id` 付与後の旧形式の JSON）で、旧形式の JSON の合計 548,654,778 バイトが新形式 163,028,788 バイト（0.297 倍）になった。同じ比で約 69MB。本番データは `roi_mode`・`roi_bbox` のキーを持ち、圧縮の効き方が違いうるため範囲を広めに取る
- 所要時間: フェーズ C は 176.4 秒（動画の読み込み約 57 秒を含み、JSON はキャッシュに乗っていなかった）。動画の読み込みを除いた約 119 秒をファイル数の比（97,095 ÷ 321,239 = 0.302）で割り引いて約 36 秒。zip の展開はメモリ上で行う
- 確認スクリプト: フェーズ C の確認は約 12 秒。ファイル数の比で約 4 秒、zip の展開を加えて 10 秒程度

| 項目 | 予測 | 乖離とみなす範囲 |
|---|---|---|
| 変換ツールの終了コード | 0 | 0 以外 |
| 書いたフレーム数 | 97,095 | 97,095 以外 |
| `missing frame numbers` | 0 | 0 以外 |
| `ignored entries` | 0（ディレクトリの項目は数えない） | 0 以外 |
| 本体ファイルと索引ファイルの合計サイズ | 約 69MB | 50〜100MB の外 |
| 変換の所要時間（`wall_sec`） | 約 36 秒 | 10〜200 秒の外 |
| 確認スクリプトの所要時間 | 約 10 秒 | 2〜100 秒の外 |
| 出力先のディレクトリの項目 | 本体ファイルと索引ファイルの 2 つ | それ以外 |
| 確認スクリプトの各確認（`files`・`prefix_single`・`header`・`count`・`iterated`・`frame_idx`・`content`・`elapsed_exact`） | すべて合格、不一致 0 件 | いずれかが不合格 |
| 確認スクリプトの終了コード・`passed` | 0・真 | それ以外 |

#### 実行

- 2026-12-09 15:05:24〜15:05:46、利用者の承認を得て実行。変換ツール・確認スクリプトとも終了コード 0
- 変換: `uv run python scripts/convert_json_to_pose_store.py --json-zip experiments/input/feat-063-prod-base/*.zip --fps 60000/1001 --out experiments/results/feat-063-m3/prod/prod`（出力は `experiments/results/feat-063-m3/prod_convert.log`。本番データの名前を含むため中身は写さない）
- 確認: `uv run python docs/issues/feat-063-blocked-jsonl-output/m3-converter/verify_zip_conversion.py --json-zip experiments/input/feat-063-prod-base/*.zip --fps 60000/1001 --base experiments/results/feat-063-m3/prod/prod --block-lines 100 --summary experiments/results/feat-063-m3/prod_verify.json`（標準出力は `prod_verify.log`）

#### 実測

| 項目 | 実測 |
|---|---|
| 変換ツールの終了コード | 0 |
| 書いたフレーム数 | 97,095 |
| `missing frame numbers` | 0 |
| `ignored entries` | 0 |
| `fps` / `fps source` | 59.94005994005994 / `--fps 60000/1001 (= 60000/1001)` |
| 合計サイズ | 67,905,307 バイト（本体 67,822,006、索引 83,301） |
| 変換の所要時間（`wall_sec`） | 14.9 秒 |
| 確認スクリプトの所要時間 | 6.7 秒 |
| 出力先のディレクトリの項目 | 本体ファイルと索引ファイルの 2 つ（`files` 真、`count` 2） |
| 確認スクリプトの各確認 | 8 項目すべて合格。`json_count`・`record_count` とも 97,095、`prefix_count` 1、`video_matches_prefix` 真、ヘッダの `fps` 59.94005994005994・`block_lines` 100、不一致 0 件 |
| 確認スクリプトの終了コード・`passed` | 0・真 |

#### 照合

- すべての項目が予測の範囲内
- 合計サイズは予測の約 69MB に対し 67.9MB（0.98 倍）。旧形式の JSON の合計に対する比は 0.290 で、フェーズ C の 0.297 とほぼ同じ
- 変換の所要時間は予測の約 36 秒より短い 14.9 秒（範囲内）。予測は、フェーズ C で JSON がキャッシュに乗っていなかったときの値から立てた。今回は zip 1 ファイル（137MB）を読むだけで、9.7 万個のファイルを開く処理がないためと考えられる

### フェーズ G: 判定（2026-12-09）

| 基準（`requirements.md` FR-005） | 結果 |
|---|---|
| 基準 1: 変換ツールの終了コード 0、書いたフレーム数 97,095、飛んでいたフレーム番号 0 | 満たす |
| 基準 2: 出力先のディレクトリに本体ファイルと索引ファイルの 2 つだけ | 満たす |
| 基準 3: 全 97,095 フレームの件数・内容・フレーム番号・経過時間（`float(Fraction(フレーム番号) / Fraction(60000, 1001))` と `==`） | 満たす（不一致 0 件） |
| 基準 4: ヘッダの `format`・`format_version`・`video`（接頭辞と一致、接頭辞は 1 種類）・`fps`（60000/1001 の `float`）・`block_lines`（100） | 満たす |
| 自動テスト（FR-001 基準 8・9、FR-002 基準 4、FR-003 基準 8〜13 ほか） | 61 passed（フェーズ E） |

FR-005 は合格。手動テスト（ステップ 7）に進む。


## 差し戻し（`../investigation.md` イテレーション2）

### フェーズ H の動作確認（参考。判定ではない）

2026-12-09、実装者（Sonnet サブエージェント）が実施。自動テストは 62 passed（Claude Code 本体も再実行して 62 passed を確認）。

- 入力: ViTPose の出力の先頭 300 ファイル（`camSony1_L_000000.json`〜`camSony1_L_000299.json`）を `camSony1_L_json/` の下に入れた zip（スクラッチディレクトリ）
- 変換ツール（`--json-zip` だけ。`--video`・`--fps` なし）: 終了コード 0。`written frames: 300`、`missing frame numbers: 0`、`ignored entries: 0`、`fps: None`、`block_lines: 100`、`wall_sec: 0.1`、`video: camSony1_L`、`fps source: none`
- 確認スクリプト（zip。`--fps` なし、`--block-lines 100`）: 終了コード 0、`passed` 真。`files`・`prefix_single`・`header`・`count`・`iterated`・`frame_idx`・`content`・`elapsed_null` すべて真

### フェーズ I: 本番データの zip の fps なしの変換と確認

#### 直前予測（2026-12-09）

根拠:
- 入力はフェーズ F と同じ本番データの zip（旧形式の JSON 97,095 個、フレーム番号 0〜97,094、抜けなし、接頭辞 1 種類）
- フェーズ F の実測: 合計 67,905,307 バイト、変換 14.9 秒、確認 6.7 秒
- フェーズ F との違いは、各フレームレコードの `elapsed_sec` が浮動小数（`repr` で十数文字）から `null`（4 文字）になることだけ。圧縮前で 1 フレームあたり十数バイト、全体で 1MB 余り減る。浮動小数の数字の並びは圧縮が効きにくいため、圧縮後も 0.5〜1.5MB 程度減ると見込む
- 所要時間は、フェーズ F と同じ読み込み・書き出しで、`Fraction` の計算がなくなるだけなので、ほぼ同じ

| 項目 | 予測 | 乖離とみなす範囲 |
|---|---|---|
| 変換ツールの終了コード | 0 | 0 以外 |
| 書いたフレーム数 | 97,095 | 97,095 以外 |
| `missing frame numbers` | 0 | 0 以外 |
| `ignored entries` | 0 | 0 以外 |
| `fps` / `fps source` | `None` / `none` | それ以外 |
| 本体ファイルと索引ファイルの合計サイズ | 約 67MB（フェーズ F より 0.5〜1.5MB 小さい） | 60〜68MB の外 |
| 変換の所要時間（`wall_sec`） | 約 15 秒 | 5〜60 秒の外 |
| 確認スクリプトの所要時間 | 約 7 秒 | 2〜30 秒の外 |
| 出力先のディレクトリの項目 | 本体ファイルと索引ファイルの 2 つ | それ以外 |
| 確認スクリプトの各確認（`files`・`prefix_single`・`header`・`count`・`iterated`・`frame_idx`・`content`・`elapsed_null`） | すべて合格、不一致 0 件 | いずれかが不合格 |
| 確認スクリプトの終了コード・`passed` | 0・真 | それ以外 |

#### 実行

- 2026-12-09 16:20:05〜16:20:26、利用者の承認を得て実行。変換ツール・確認スクリプトとも終了コード 0
- 変換: `uv run python scripts/convert_json_to_pose_store.py --json-zip experiments/input/feat-063-prod-base/*.zip --out experiments/results/feat-063-m3/prod_nofps/prod`（出力は `experiments/results/feat-063-m3/prod_nofps_convert.log`。本番データの名前を含むため中身は写さない）
- 確認: `uv run python docs/issues/feat-063-blocked-jsonl-output/m3-converter/verify_zip_conversion.py --json-zip experiments/input/feat-063-prod-base/*.zip --base experiments/results/feat-063-m3/prod_nofps/prod --block-lines 100 --summary experiments/results/feat-063-m3/prod_nofps_verify.json`（標準出力は `prod_nofps_verify.log`）

#### 実測

| 項目 | 実測 |
|---|---|
| 変換ツールの終了コード | 0 |
| 書いたフレーム数 | 97,095 |
| `missing frame numbers` | 0 |
| `ignored entries` | 0 |
| `fps` / `fps source` | `None` / `none` |
| 合計サイズ | 67,314,734 バイト（本体 67,231,435、索引 83,299） |
| 変換の所要時間（`wall_sec`） | 14.5 秒 |
| 確認スクリプトの所要時間 | 6.5 秒 |
| 出力先のディレクトリの項目 | 本体ファイルと索引ファイルの 2 つ（`files` 真、`count` 2） |
| 確認スクリプトの各確認 | 8 項目すべて合格。`json_count`・`record_count` とも 97,095、`prefix_count` 1、`video_matches_prefix` 真、ヘッダの `fps` `null`・`block_lines` 100、不一致 0 件 |
| 確認スクリプトの終了コード・`passed` | 0・真 |

#### 照合

- すべての項目が予測の範囲内
- 合計サイズはフェーズ F より 590,573 バイト（0.59MB）小さい。予測の 0.5〜1.5MB 減の下端寄り
- 所要時間はフェーズ F（変換 14.9 秒、確認 6.7 秒）とほぼ同じ

### フェーズ J: 判定（2026-12-09）

| 基準（`requirements.md` FR-006） | 結果 |
|---|---|
| 基準 1: 変換ツールの終了コード 0、書いたフレーム数 97,095、飛んでいたフレーム番号 0 | 満たす |
| 基準 2: 出力先のディレクトリに本体ファイルと索引ファイルの 2 つだけ | 満たす |
| 基準 3: 全 97,095 フレームの件数・内容・フレーム番号、`elapsed_sec` が `None` | 満たす（不一致 0 件） |
| 基準 4: ヘッダの `format`・`format_version`・`video`（接頭辞と一致、接頭辞は 1 種類）・`fps`（`None`）・`block_lines`（100） | 満たす |
| 自動テスト（FR-001 基準 8・9、FR-002 基準 5、FR-003 基準 8・10 ほか） | 62 passed（フェーズ H） |

FR-006 は合格。手動テスト（ステップ 7）に進む。
