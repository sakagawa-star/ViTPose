# feat-063: 2D ポーズ推定結果の zip 形式への置き換え

## ステータス

Closed（2026-12-11 完了）

経緯: 2026-12-07 起票。2026-12-10 に形式を zip に替えるロードマップの改訂を承認。M6 完了。M4 完了。2026-12-11 に旧形式のディレクトリの受け付けを直す M4b を挿入するロードマップの改訂を作成。改訂を承認。同日、旧形式の出力と解析できないフレームの続行を加える 2 回目の改訂を作成。2 回目の改訂を承認。M4b 完了。M5 完了。同日、完了処理

## 概要

2D ポーズ推定の結果を 1 フレーム 1 ファイルの JSON で出力している現状を改め、1 フレーム 1 JSON を zip に入れた形式
（一定のフレーム数ごとに zip を分ける）で出力する形式に置き換える。
ファイル数の過多（inode の枯渇）と、結果を後から圧縮する手間を同時に解消し、
あわせて動画のフレームレートと各フレームの経過時間を出力に残す。
起票時はブロック圧縮 JSONL（本体と索引の 2 ファイル）としていたが、2026-12-10 に zip に替えた（`concept.md` 8 節）。

背景・決定事項・採らなかった案は `concept.md` を参照する。計画は `roadmap.md` を参照する。

## マイルストーン

| ID | 名称 | フォルダ | 状態 |
|---|---|---|---|
| M1-1 | pytest の導入と初回疎通 | `m1-1-pytest-setup/` | 完了 |
| M1 | 新形式の共通読み書きモジュール（ブロック圧縮 JSONL） | `m1-format-module/` | 完了（2026-12-10 の改訂で、成果物は M3c で削除する） |
| M2 | ブロック行数と経過時間の取得方法の決定 | `m2-block-size-and-time/` | 完了（経過時間の取得方法は引き続き使う） |
| M3 | 旧形式からの変換ツール | `m3-converter/` | 中止（2026-12-10。形式を zip に替え、旧形式の zip をそのまま読むことにしたため） |
| M3b | 変換の結果の確認ツール | `m3b-check-tool/` | 中止（2026-12-10。M3 の中止に伴う。フォルダは作っていない） |
| M3c | zip の形式の共通読み書きモジュール | `m3c-zip-module/` | 完了 |
| M4 | `postprocess_pink_id.py` の新形式対応 | `m4-pink-id/` | 完了（旧形式のディレクトリの入出力と解析できないフレームの続行を保っていない誤りがあり、M4b で直す） |
| M4b | `postprocess_pink_id.py` の旧形式のディレクトリの入出力 | `m4b-old-dir-io/` | 完了 |
| M5 | `visualize_patient_video.py` の新形式対応 | `m5-visualize/` | 完了 |
| M6 | ViTPose パイプラインの新形式出力 | `m6-pipeline-output/` | 完了 |

## 実施記録

| 日付 | 内容 | 判定 | 承認 | 詳細 |
|---|---|---|---|---|
| 2026-12-07 | 起票。壁打ちで目的・範囲・形式・作る順番を決定 | — | 利用者 | `concept.md` |
| 2026-12-07 | ロードマップの Codex レビュー（codex-01〜04）。中 4 件を反映し、全文ゲート codex-04 で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-07 | ロードマップの人レビュー | 承認 | 利用者 | `roadmap.md` |
| 2026-12-07 | M1-1 の `requirements.md` / `design.md` を作成 | — | — | `m1-1-pytest-setup/` |
| 2026-12-07 | M1-1 文書の Codex レビュー（codex-05〜06）。指摘なし、全文ゲート codex-06 で収束 | 収束 | — | `reviews/` |
| 2026-12-07 | M1-1 文書の人レビュー、および pytest 導入（環境変更）の承認 | 承認 | 利用者 | `m1-1-pytest-setup/` |
| 2026-12-07 | M1-1 実装（Sonnet サブエージェント）。pytest 9.2.0 導入（追加 4 パッケージ、既存の変更なし）、`uv run pytest tests/scripts -v` で 1 passed | 自動テスト合格 | — | `tests/results/feat-063_test_result.txt` |
| 2026-12-07 | M1-1 手動テスト（利用者が `uv run pytest tests/scripts -v` を実行し 1 passed）。M1-1 完了 | 合格 | 利用者 | `tests/results/feat-063_test_result.txt` |
| 2026-12-07 | M1 文書の Codex レビュー（codex-07〜08）。codex-08 でメモリ保持量の指摘が 2 回続いたため「行き詰まり検出」を発動し、要求を「読み出し器全体で最大 1 ブロック」から「キャッシュ 1 ブロック + 実行途中のイテレータごとに 1 ブロック（動画の長さに比例しない）」に見直した（A13 の目的に立ち返った） | 継続 | — | `reviews/codex-08.result.md` |
| 2026-12-07 | M1 文書の Codex レビュー（codex-09〜10）。全文ゲート codex-10 で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-07 | M1 文書の人レビュー | 承認 | 利用者 | `m1-format-module/` |
| 2026-12-07 | M1 実装（Sonnet サブエージェント）。23 passed。実装者が判断した 3 点を設計の欠陥として扱い、`design.md` を補修（変更履歴参照）。補修版を新しいレビュー単位としてレビューする | 差し戻し | 利用者（方針 A） | `m1-format-module/design.md` |
| 2026-12-07 | M1 設計補修版の Codex レビュー（codex-11〜12）。全文ゲート codex-12 で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-07 | M1 設計補修版の人レビュー | 承認 | 利用者 | `m1-format-module/design.md` |
| 2026-12-07 | M1 設計補修の反映（Sonnet サブエージェント）。索引ヘッダ不正時の警告を 1 件化、T23 追加。`uv run pytest tests/scripts -v` で 24 passed | 自動テスト合格 | — | `tests/results/feat-063_test_result.txt` |
| 2026-12-07 | M1 手動テスト（利用者が `uv run pytest tests/scripts -v` を実行し 24 passed）。M1 完了 | 合格 | 利用者 | `tests/results/feat-063_test_result.txt` |
| 2026-12-08 | M2 の判定基準を利用者が承認（実際に使って変更する可能性があることを前提とする）。M1 の設計外の振る舞い 3 点は M2 で設計に定めて直す方針を承認。M2 の `requirements.md` / `design.md` を作成 | — | 利用者 | `m2-block-size-and-time/` |
| 2026-12-08 | M2 文書の Codex レビュー（codex-13〜14）。指摘なし、全文ゲート codex-14 で収束 | 収束 | — | `reviews/` |
| 2026-12-08 | M2 文書の人レビュー | 承認 | 利用者 | `m2-block-size-and-time/` |
| 2026-12-08 | M2 フェーズ A 実装（Sonnet サブエージェント）。`pose_store.py` の 3 点の確定・修正、T2 変更と T24〜T27 追加、測定スクリプト 2 本。`uv run pytest tests/scripts -v` で 29 passed。`--limit` 付きの動作確認は 2 本とも終了コード 0 | 自動テスト合格 | — | `tests/results/feat-063_test_result.txt`、`m2-block-size-and-time/experiment_log.md` |
| 2026-12-08 | M2 フェーズ B（経過時間の全量測定）: 321,239 フレームで基準をすべて満たし合格。所要時間のみ予測から乖離（原因特定済み） | 合格 | 利用者（実行） | `m2-block-size-and-time/experiment_log.md` |
| 2026-12-08 | M2 フェーズ C（ブロック行数の全量測定）: 合格は 100・300・1,000、採用値 100。ファイルサイズのみ予測から乖離（原因特定済み） | 合格 | 利用者（実行） | `m2-block-size-and-time/experiment_log.md` |
| 2026-12-08 | M2 フェーズ D: ブロック行数 100、経過時間は `read()` 直後の `CAP_PROP_POS_MSEC` ÷ 1000 を採用 | 採用 | 利用者 | `m2-block-size-and-time/experiment_log.md` |
| 2026-12-08 | M2 フェーズ E（Sonnet サブエージェント）: `DEFAULT_BLOCK_LINES` を 1000 → 100 に更新。`uv run pytest tests/scripts -v` で 29 passed | 自動テスト合格 | — | `tests/results/feat-063_test_result.txt` |
| 2026-12-08 | M2 手動テスト（利用者が `uv run pytest tests/scripts -v` を実行し 29 passed） | 合格 | 利用者 | `tests/results/feat-063_test_result.txt` |
| 2026-12-08 | M2 完了の承認（採用値: ブロック行数 100、経過時間は `read()` 直後の `CAP_PROP_POS_MSEC` ÷ 1000） | 完了 | 利用者 | `m2-block-size-and-time/experiment_log.md` |
| 2026-12-08 | M3 の `requirements.md` / `design.md` を作成（変換ツール `scripts/convert_json_to_pose_store.py`、確認スクリプト、自動テスト C1〜C10） | — | — | `m3-converter/` |
| 2026-12-08 | M3 文書の Codex レビュー（codex-15〜18）。A で中 1 件（書き出し器の作成中の失敗の後始末）、全文ゲート C（codex-17）で中 1 件（確認スクリプトの件数の照合）を反映し、codex-18 で収束 | 収束 | — | `reviews/` |
| 2026-12-08 | M3 文書の人レビュー: JSON の接頭辞を動画名と照合する設計を取り下げ（接頭辞は解析時の名前で一致するとは限らず、照合しても取り違えを防げない）。FR-001 基準 7・FR-003 基準 2 を変更、テスト C4・C10 変更と C12 追加 | 修正 | 利用者 | `m3-converter/` |
| 2026-12-08 | 人レビューの指摘の反映を Codex で確認（codex-19）。指摘なし、収束 | 収束 | — | `reviews/codex-19.result.md` |
| 2026-12-08 | M3 文書の人レビュー（7 桁以上のフレーム番号の扱いを確認） | 承認 | 利用者 | `m3-converter/` |
| 2026-12-08 | M3 フェーズ A 実装（Sonnet サブエージェント）。変換ツール・確認スクリプト・テスト C1〜C12。`uv run pytest tests/scripts -v` で 42 passed（design.md の想定件数 41 は C7 の 2 件を 1 件と数えた誤りで、42 に訂正）。先頭 300 フレームでの動作確認と、不足・余剰の検出の確認は期待どおり | 自動テスト合格 | — | `tests/results/feat-063_test_result.txt`、`m3-converter/experiment_log.md` |
| 2026-12-08 | M3 フェーズ B（ViTPose の出力の全量変換と確認）: 321,239 フレームで確認 8 項目すべて合格。155.8MB、87.4 秒。予測どおり | 合格 | 利用者（実行） | `m3-converter/experiment_log.md` |
| 2026-12-08 | M3 フェーズ C（`pink_id` 付与後の全量変換と確認）: 321,239 フレームで確認 8 項目すべて合格。163.0MB、176.4 秒。予測どおり | 合格 | 利用者（実行） | `m3-converter/experiment_log.md` |
| 2026-12-08 | M3 フェーズ D: FR-004 合格。手動テスト（ステップ 7）待ち | 合格 | — | `m3-converter/experiment_log.md` |
| 2026-12-08 | M3 手動テスト（利用者が `uv run pytest tests/scripts -v` を実行し 42 passed。`zcat` で `pink_id` 付与後の変換結果の先頭 2 行を確認し、ヘッダと、元の構造に `frame_idx`・`elapsed_sec` が加わった最初のフレームを確認） | 合格 | 利用者 | `tests/results/feat-063_test_result.txt` |
| 2026-12-08 | M3 完了の承認（変換ツール `scripts/convert_json_to_pose_store.py`。ViTPose の出力・`pink_id` 付与後の両方を全フレーム一致で確認） | 完了 | 利用者 | `m3-converter/` |
| 2026-12-08 | M4 の `requirements.md` / `design.md` を作成（入力・出力の新形式化、改修前の基準実行との全フレーム比較・確認動画の MD5 比較、常駐メモリの測定、自動テスト P1〜P8） | — | — | `m4-pink-id/` |
| 2026-12-08 | M4 文書の Codex レビュー（codex-20〜23）。A で中 1 件（書き出し器の作成中の失敗の後始末）、全文ゲート C（codex-22）で中 1 件（テスト P4・P5・P8 の必須引数の不足）を反映し、codex-23 で収束 | 収束 | — | `reviews/` |
| 2026-12-09 | M3 をステップ 7 に差し戻し（ヒアリング漏れ: 本番データは zip に圧縮され、変換する PC で動画を使えるかは分からない）。範囲は利用者の指示どおり、zip の直接読み込み・動画を使わない変換（指定 fps）・動画を使う変換の維持・担当者向けの確認ツールの 4 点。M4 は人レビューの途中で保留 | 差し戻し | 利用者 | `investigation.md` イテレーション1 |
| 2026-12-09 | `investigation.md` イテレーション1 を作成し、M3 の `requirements.md` / `design.md` を改訂 | — | — | `m3-converter/` |
| 2026-12-09 | M3 差し戻しの文書の Codex レビュー A（codex-24）で中 2 件。C-5 の例外を追記。確認ツールの M3 への併合が併合の規則に合わないため、利用者の承認を得て `roadmap.md` を改訂（前提 A14・A15、M3b の挿入）し、確認ツールを M3 から外した | 修正 | 利用者 | `reviews/codex-24.result.md`、`roadmap.md` |
| 2026-12-09 | M3 差し戻しの文書の Codex レビュー（codex-24〜26）。B（codex-25）で 2 件の解消を確認し、全文ゲート C（codex-26）で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-09 | 改訂した `roadmap.md` の Codex レビュー（codex-27〜29）。A は指摘なし、全文ゲート C（codex-28）で中 1 件（前提 A10〜A12 の典拠の更新漏れ）を反映し、codex-29 で収束 | 収束 | — | `reviews/` |
| 2026-12-09 | 改訂した `roadmap.md` と M3 差し戻しの文書の人レビュー | 承認 | 利用者 | `roadmap.md`、`investigation.md`、`m3-converter/` |
| 2026-12-09 | M3 フェーズ E 実装（Sonnet サブエージェント）。変換ツールに `--json-zip`・`--fps` を追加、確認スクリプト（zip）、テスト C13〜C23。`uv run pytest tests/scripts -v` で 61 passed。先頭 300 フレームの zip での動作確認と、不足・余剰の検出の確認は期待どおり | 自動テスト合格 | — | `tests/results/feat-063_test_result.txt`、`m3-converter/experiment_log.md` |
| 2026-12-09 | M3 フェーズ F（本番データの zip の変換と確認。指定 fps 60000/1001）: 97,095 フレームで確認 8 項目すべて合格。67.9MB、14.9 秒。予測の範囲内 | 合格 | 利用者（実行） | `m3-converter/experiment_log.md` |
| 2026-12-09 | M3 フェーズ G: FR-005 合格。手動テスト（ステップ 7）待ち | 合格 | — | `m3-converter/experiment_log.md` |
| 2026-12-09 | M3 手動テストで差し戻し（イテレーション2）: `--fps 60000/1001` と `--fps 59.94` を別の値として扱うとしたのにヘッダに区別の記録がない、と利用者が指摘。59.94 fps のサンプル動画の調査で、区別の必要性は示せず、OpenCV の `CAP_PROP_FPS` は 60000/1001 でなく平均を返すと判明。利用者の指示で fps なしの変換（`fps`・`elapsed_sec` を `null`）を追加する。`investigation.md` イテレーション2 を作成し、M3 の `requirements.md` / `design.md` と `roadmap.md`（前提 A15）を改訂 | 差し戻し | 利用者 | `investigation.md` イテレーション2 |
| 2026-12-09 | M3 イテレーション2 の文書の Codex レビュー（codex-30〜32）。A で中 1 件（C-5 の例外に確認スクリプト（zip）の改修を追記）、全文ゲート C（codex-32）で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-09 | 改訂した `roadmap.md`（2 回目）の Codex レビュー（codex-33〜34）。A・全文ゲート C とも指摘なしで収束 | 収束 | — | `reviews/` |
| 2026-12-09 | 改訂した `roadmap.md`（2 回目）と M3 イテレーション2 の文書の人レビュー | 承認 | 利用者 | `roadmap.md`、`investigation.md`、`m3-converter/` |
| 2026-12-09 | M3 フェーズ H（イテレーション2 の実装）。fps なしの変換と確認スクリプト（zip）の `--fps` の省略を実装。自動テスト 62 passed。先頭 300 ファイルの zip の fps なしの変換と確認が合格 | 実装完了 | — | `m3-converter/experiment_log.md` |
| 2026-12-09 | M3 フェーズ I・J。本番データの zip を fps なしで変換（97,095 フレーム、67.3MB、14.5 秒）し、確認スクリプトで全フレーム一致・`fps` と `elapsed_sec` が `null` を確認。FR-006 合格。手動テスト（ステップ 7）待ち | 合格 | — | `m3-converter/experiment_log.md` |
| 2026-12-10 | M3 の手動テストで、利用者が新形式（本体と索引の 2 ファイル、専用の道具がないと中身を見られない）は使いにくいと指摘。候補（zip・SQLite 等）を測定し、利用者の決定で形式を zip（1 フレーム 1 エントリ、8 桁のフレーム番号、一定のフレーム数で分割、`header.json`）に替え、変換ツールをやめて旧形式の zip をそのまま読むことにした。M3・M3b を中止し、M3c を追加するロードマップの改訂を作成 | 中止・再計画 | 利用者 | `investigation.md` イテレーション3、`concept.md` 8 節、`roadmap.md` |
| 2026-12-10 | 改訂した `roadmap.md`（zip の形式）の Codex レビュー（codex-35〜37）。A で中 2 件（A14 の本番データの zip の中のディレクトリ名、M5 の旧形式の zip）を反映し、全文ゲート C（codex-37）で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-10 | 改訂した `roadmap.md` の人レビューで、利用者が ViTPose の出力（M6）を先にすることと、出力を zip の形式と旧形式に切り替えるオプションを設けて残すことを指示。順序を M3c → M6 → M4 → M5 に改訂 | 修正 | 利用者 | `roadmap.md`、`concept.md` G7 |
| 2026-12-10 | 人レビューの指示を反映した `roadmap.md` の Codex 解消確認（codex-38）で高・中ゼロに収束し、利用者が人レビューで承認 | 承認 | 利用者 | `roadmap.md`、`reviews/codex-38.result.md` |
| 2026-12-10 | M3c の `requirements.md` / `design.md` を作成。利用者の決定: zip 1 個に 36,000 フレーム、出力ディレクトリ `{--out-dir}/{動画名}_zip/`、zip の名前 `{動画名}_{最初 8 桁}-{最後 8 桁}.zip`、中のディレクトリ `{動画名}_{最初 8 桁}/`、値は確定してから書く（`header.json` は zip を閉じる直前、zip の名前は閉じた後に付ける） | — | 利用者 | `m3c-zip-module/requirements.md` 3 節 |
| 2026-12-10 | M3c 文書の Codex レビュー（codex-39〜43）。A・B で中 2 件（メモリの要求と部分の一覧の区別、イテレータが持つフレームの一覧）、全文ゲート C（codex-42）で中 1 件（閉じた `ZipFile` の目次が残る）を反映し、C の後の B（codex-43）で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-10 | M3c 文書の人レビュー | 承認 | 利用者 | `m3c-zip-module/` |
| 2026-12-10 | M3c 実装（Sonnet）。`scripts/pose_zip.py` を作成し、`pose_store.py`・`convert_json_to_pose_store.py` とそれらのテストを削除。自動テスト 32 passed。本番データの zip（旧形式）を全件読み、97,095 フレーム（0〜97,094 の連続）・公称 fps `None` を確認。手動テスト（ステップ 7）待ち | 実装完了 | — | `m3c-zip-module/prod_check.txt`、`tests/results/feat-063_test_result.txt` |
| 2026-12-10 | M3c 完了の承認（手動テストで問題なし。共通モジュール `scripts/pose_zip.py`） | 完了 | 利用者 | `m3c-zip-module/` |
| 2026-12-10 | M6 の `requirements.md` / `design.md` を作成。利用者の決定: JSON 出力の既定を zip にし、旧形式はオプション（`--json-format dir`）で選ぶ | — | 利用者 | `m6-pipeline-output/requirements.md` 3 節 |
| 2026-12-10 | M6 文書の Codex レビュー（codex-44〜45）。A・全文ゲート C とも指摘なしで収束 | 収束 | — | `reviews/` |
| 2026-12-10 | M6 文書の人レビュー、および確認の推論（CPU 3 回・GPU 3 回）の実行の承認 | 承認 | 利用者 | `m6-pipeline-output/` |
| 2026-12-10 | M6 実装（Sonnet）。`run_halpe26_pipeline_yolo11.py` に `--json-format zip|dir`（既定 zip）を追加。確認用クリップ（30 フレーム、CPU）で旧形式出力が改修前とバイト一致、zip の中身が改修前の JSON と一致、fps・経過時間・動画名が動画と一致、旧形式出力を `postprocess_pink_id.py` に通せることを確認（K1〜K8）。`camSony1_S` 全体（900 フレーム、GPU）で zip 1 個・900 フレーム・fps 30.0（F1〜F3）。`--help`・引数の誤り・`--mode video` も PASS。自動テスト 32 passed。手動テスト（ステップ 7）待ち | 実装完了 | — | `m6-pipeline-output/check_result.txt` |
| 2026-12-10 | M6 の手動テストで、利用者が既定の区切りフレーム数 36,000 での分割を確かめていないことを指摘。利用者の選択で `camSony1_L` 全体（321,239 フレーム）を処理して確かめることにし、`investigation.md` イテレーション4 を追記、`requirements.md` FR-002 基準 8 と `design.md` 5.4・7.3 手順 11 を追加 | 差し戻し | 利用者 | `investigation.md` イテレーション4 |
| 2026-12-10 | M6 差し戻しの文書の Codex レビュー（codex-46〜47）。A・全文ゲート C とも指摘なしで収束 | 収束 | — | `reviews/` |
| 2026-12-10 | M6 差し戻しの文書の人レビュー、および `camSony1_L` 全体の処理（GPU、長時間）の実行の承認 | 承認 | 利用者 | `investigation.md` イテレーション4 |
| 2026-12-10 | M6 差し戻しの実行。`check-split` を追加し（Sonnet）、`camSony1_L` 全体（321,239 フレーム、GPU、14:34〜18:43）を処理。zip 9 個（`camSony1_L_00000000-00035999.zip` 〜 `camSony1_L_00288000-00321238.zip`）、header・エントリ数・frame_idx の連続・elapsed_sec の一致（S1〜S5）が ALL PASS。手動テスト（ステップ 7）待ち | 実装完了 | — | `m6-pipeline-output/check_result.txt` 手順 11 |
| 2026-12-11 | M6 の手動テスト（ステップ 7）。差し戻し後の確認（手順 11）を含めて合格 | 承認 | 利用者 | `m6-pipeline-output/check_result.txt` |
| 2026-12-11 | M4 の `requirements.md` / `design.md` を zip の形式に合わせて作り直した。利用者の決定: 旧形式の zip の入力では公称 fps と経過時間を動画から求めて書く。新形式の zip の入力では入力の値を引き継ぎ、動画から求めた値と一致しなければエラーで止める | — | 利用者 | `m4-pink-id/requirements.md` 3 節 |
| 2026-12-11 | M4 文書の Codex レビュー（codex-48〜49）。A・全文ゲート C とも指摘なしで収束 | 収束 | — | `reviews/` |
| 2026-12-11 | M4 文書の人レビュー、および基準実行（改修前、`camSony1_L` 全体）の実行の承認 | 承認 | 利用者 | `m4-pink-id/` |
| 2026-12-11 | M4 の基準実行（改修前、321,239 フレーム、3 分）。予測との乖離 3 件（`pink_id` = 1 の数・所要時間・常駐メモリ）は予測の根拠の誤りと特定。実装（Sonnet）: 自動テスト 43 passed。フェーズ D（改修後の実データでの 2 回の実行）の承認 | 承認 | 利用者 | `m4-pink-id/experiment_log.md` |
| 2026-12-11 | M4 フェーズ D。旧形式の入力（`camSony1_L_json` を zip にしたもの）の出力が基準実行と全フレーム一致し、確認動画の MD5 も一致、経過時間が動画と一致（O1〜O6）。M6 の出力を入力にした出力は入力に付与キーを加えたものと一致（N1〜N4）。常駐メモリは序盤から 7.3MB の増加（FR-005 合格）。各 2.6 分。手動テスト（ステップ 7）待ち | 実装完了 | — | `m4-pink-id/check_result.txt`、`experiment_log.md` |
| 2026-12-11 | M4 の手動テスト（ステップ 7）。合格 | 承認 | 利用者 | `m4-pink-id/check_result.txt` |
| 2026-12-11 | M5 の着手時に、利用者が、前段の `--json-format dir` の出力（旧形式のディレクトリ）を改修後の `postprocess_pink_id.py` が受け付けない誤りを指摘。M4 の文書で、改修前の唯一の入力を利用者に確認せずに受け付けないとしていた。前提 A17（前段が出力できる形式はすべて後段が読める）を加え、M4b を M4 と M5 の間に挿入するロードマップの改訂を作成 | 中断・再計画 | 利用者 | `roadmap.md` 改訂履歴 2026-12-11 |
| 2026-12-11 | 改訂した `roadmap.md`（A17・M4b）の Codex レビュー（codex-50〜52）。A は指摘なし、全文ゲート C（codex-51）で中 1 件（CLI オプションの記述）を反映し、codex-52 で収束 | 収束 | — | `reviews/` |
| 2026-12-11 | 改訂した `roadmap.md`（A17・M4b）の人レビュー | 承認 | 利用者 | `roadmap.md` |
| 2026-12-11 | M4b の文書の作成中に、利用者が `postprocess_pink_id.py` の旧形式の出力ができないことを指摘。あわせて、M4 で解析できないフレームの扱いを改修前の「警告して続行」からエラー終了に確認せず変えていたことを報告し、利用者の決定で改修前どおりに戻すことにした。前提 A18 を加え、M4b に旧形式の出力と解析できないフレームの続行を加える 2 回目の改訂を作成 | 中断・再計画 | 利用者 | `roadmap.md` 改訂履歴 2026-12-11（2 行目） |
| 2026-12-11 | 2 回目の改訂の `roadmap.md`（A18・M4b の拡大）の Codex レビュー（codex-53〜55）。A で中 1 件（M5 の完了条件に解析できないフレームの続行の確認）を反映し、全文ゲート C（codex-55）で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-11 | 2 回目の改訂の `roadmap.md` の人レビュー | 承認 | 利用者 | `roadmap.md` |
| 2026-12-11 | M4b の `requirements.md` / `design.md` を作成。利用者の決定: 解析できないフレームは入力の形式によらず改修前どおり警告して続行、旧形式のディレクトリの接頭辞の混在はエラー、出力の切り替えは `--json-format zip\|dir`（既定 zip）、旧形式の出力に `frame_idx`・`elapsed_sec` を入れない | — | 利用者 | `m4b-old-dir-io/requirements.md` 3 節 |
| 2026-12-11 | M4b 文書の Codex レビュー（codex-56〜58）。A で中 2 件（出力の形式を切り替えたときの混在、解析できないフレームの記録の増加）を反映し、全文ゲート C（codex-58）で高・中ゼロに収束 | 収束 | — | `reviews/` |
| 2026-12-11 | M4b 文書の人レビュー、およびフェーズ B（実データでの 3 回の実行）の承認 | 承認 | 利用者 | `m4b-old-dir-io/` |
| 2026-12-11 | M4b 実装（Sonnet）。`pose_zip.py` の読み出し器が旧形式のディレクトリを読み、解析できないフレームを関数で知らせるようにした。`postprocess_pink_id.py` に旧形式のディレクトリの入力・`--json-format zip\|dir`（既定 zip）・解析できないフレームの続行・別の形式の出力の拒否を加えた。自動テスト 60 passed。フェーズ B: 旧形式のディレクトリ → dir の出力が改修前の基準実行と全 321,239 ファイルのバイト列・確認動画の MD5 で一致（D1〜D3）、→ zip の出力が O1〜O6 をすべて満たし、M6 の旧形式の出力（30 フレーム）→ dir の出力が改修前の出力とバイト一致。各 2.5 分前後。手動テスト（ステップ 7）待ち | 実装完了 | — | `m4b-old-dir-io/check_result.txt`、`tests/results/feat-063_test_result.txt` |
| 2026-12-11 | M4b の手動テスト（ステップ 7）。合格 | 承認 | 利用者 | `m4b-old-dir-io/check_result.txt` |
| 2026-12-11 | M5 の `requirements.md` / `design.md` を作成（3 つの入力の形式の読み込み、解析できないフレームの続行、改修前の確認動画との MD5 の一致の確認。新たな利用者の決定はなく、A17・A18・M4b D-1・D-2 を適用） | — | — | `m5-visualize/` |
| 2026-12-11 | M5 文書の Codex レビュー（codex-59〜60）。A・全文ゲート C とも指摘なしで収束 | 収束 | — | `reviews/` |
| 2026-12-11 | M5 文書の人レビュー、および実データでの実行（`zip -r` と描画 4 回）の承認 | 承認 | 利用者 | `m5-visualize/` |
| 2026-12-11 | M5 実装（Sonnet）。`visualize_patient_video.py` が読み出し器で 3 つの入力の形式を読み、解析できないフレームで警告して続けるようにした。自動テスト 70 passed。実データ（フレーム 100000〜102999）: 改修前（旧形式のディレクトリ）と改修後（旧形式のディレクトリ・旧形式の zip・新形式の zip）の確認動画 4 個の MD5 がすべて一致。手動テスト（ステップ 7）待ち | 実装完了 | — | `m5-visualize/check_result.txt`、`tests/results/feat-063_test_result.txt` |
| 2026-12-11 | M5 の手動テスト（ステップ 7）。合格 | 承認 | 利用者 | `m5-visualize/check_result.txt` |
| 2026-12-11 | 案件の完了処理（ステップ 8）。`docs/BACKLOG.md` を Closed にし、`docs/CHANGELOG.md`・`docs/PROJECT_KNOWLEDGE.md`（ディレクトリ構成と「推定結果の保存形式」）・`scripts/README.md`（`--json-format`、推定結果の形式、3 形式の入力）を更新 | 完了 | — | — |
