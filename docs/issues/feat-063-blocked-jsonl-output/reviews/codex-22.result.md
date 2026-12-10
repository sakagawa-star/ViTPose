# codex-22 レビュー結果

- 日付: 2026-12-08
- 対象ファイル: `m4-pink-id/requirements.md`、`m4-pink-id/design.md`（関連: `roadmap.md`）
- ストリーム名: `rev-vitpose-feat-063`
- 依頼種別: C（全文ゲート）
- 直前に `/new` を送ったか: Yes
- ゲート状態: 実施済み: codex-22.result.md
- 指摘数: 高 0 / 中 1 / 低 0
- 収束判定: 未収束（次: 全件反映 → B）
- トークン実測: "total_token_usage":{"input_tokens":437554,"cached_input_tokens":356608,"cache_write_input_tokens":0,"output_tokens":1956,"reasoning_output_tokens":545,"total_tokens":439510}（会話の累積値）
- rollout: `/home/sakagawa/.codex/sessions/2026/12/08/rollout-2026-12-08T14-36-02-01a25426-d9da-73d1-841b-a27625e80e32.jsonl`

## 指摘

### 中: P4・P5 が対象の異常系に到達せず、期待結果を満たせない（`design.md` 6.1）

P4・P5 には必須引数 `--video` がない。4.1 ではこの引数を変更しないため、記載どおり実装すると `argparse` が終了コード 2 で終了し、期待する終了コード 1 や入力保護の処理を検証できない。P8 も同じ不足により、旧オプションの拒否を確認できないまま合格し得る。

修正提案: P4・P5・P8 に `--video {tmp}/cam01.mp4` を追加するか、全ケースに付与する共通引数として明記する。P8 はエラー内容が未知の `--json-dir` を示すことも確認する。

その他: 必須文書の存在・配置、必須項目、参照先、セクション間の整合性、ロードマップの目的・M4 完了条件との整合に重大な問題なし。

## 対応

- `design.md` 6.1: P4・P5・P8 に `--video {tmp}/cam01.mp4` を追加（P4 は合成動画を作り、入力だけ作らない。P8 は既定の `frames` を作る）
- P8 の期待結果に「標準エラー出力に `unrecognized arguments: --json-dir` を含む」を追加
- 共通の準備に「各ケースの欄に書いた引数がすべて」と、標準エラー出力も `capsys` で読むことを明記
