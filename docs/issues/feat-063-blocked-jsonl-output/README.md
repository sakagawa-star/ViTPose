# feat-063: 2D ポーズ推定結果のブロック圧縮 JSONL 形式への置き換え

## ステータス

In Progress（2026-12-07 起票。M2 ステップ7: 完了確認（手動テスト）待ち）

## 概要

2D ポーズ推定の結果を 1 フレーム 1 ファイルの JSON で出力している現状を改め、入力動画 1 本につき
本体 1 ファイル（ブロック圧縮 JSONL）と索引 1 ファイルで出力する形式に置き換える。
ファイル数の過多（inode の枯渇）と、結果を後から圧縮する手間を同時に解消し、
あわせて動画のフレームレートと各フレームの経過時間を出力に残す。

背景・決定事項・採らなかった案は `concept.md` を参照する。計画は `roadmap.md` を参照する。

## マイルストーン

| ID | 名称 | フォルダ | 状態 |
|---|---|---|---|
| M1-1 | pytest の導入と初回疎通 | `m1-1-pytest-setup/` | 完了 |
| M1 | 新形式の共通読み書きモジュール | `m1-format-module/` | 完了 |
| M2 | ブロック行数と経過時間の取得方法の決定 | `m2-block-size-and-time/` | 実装中 |
| M3 | 旧形式からの変換ツール | `m3-converter/` | 未着手 |
| M4 | `postprocess_pink_id.py` の新形式対応 | `m4-pink-id/` | 未着手 |
| M5 | `visualize_patient_video.py` の新形式対応 | `m5-visualize/` | 未着手 |
| M6 | ViTPose パイプラインの新形式出力 | `m6-pipeline-output/` | 未着手 |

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
