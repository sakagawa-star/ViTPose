# codex-35 レビュー結果

- 日付: 2026-12-10
- 対象ファイル: `roadmap.md`（2026-12-10 の改訂。関連: `concept.md` 8 節、`investigation.md` イテレーション3、`README.md`）
- ストリーム名: `rev-vitpose-feat-063`
- 依頼種別: A（初回レビュー。ロードマップの改訂の新しいレビュー単位）
- 直前に `/new` を送ったか: No
- ゲート状態: 未実施
- 指摘数: 高 0 / 中 2 / 低 0
- 収束判定: 未収束（次: 全件反映 → B）
- トークン実測: "total_token_usage":{"input_tokens":732297,"cached_input_tokens":578688,"cache_write_input_tokens":0,"output_tokens":2642,"reasoning_output_tokens":327,"total_tokens":734939}（会話の累積値）
- rollout: `/home/sakagawa/.codex/sessions/2026/12/09/rollout-2026-12-09T16-09-00-01a259a2-562e-7652-be47-e8f2d707eac7.jsonl`

## 指摘

### 1. 中: 旧形式 zip の構成が本番データの調査記録と矛盾

`roadmap.md` A14 は zip の中のディレクトリを `{接頭辞}_json/` としているが、`investigation.md` イテレーション1 の調査結果は `{接頭辞}_json_pink_id/` である。A15 が対応対象を「A14 の形」と限定しているため、そのまま設計すると本番データの zip を対象外にするおそれがある。

修正提案: A14 を調査結果に合わせ、旧形式 zip の対応範囲に ViTPose 出力と `pink_id` 付与後の両方を明記する。

### 2. 中: M5 に旧形式 zip の直接読み出しが含まれていない

M5 の目的・入力・完了条件が新形式と M4 の出力のみである。一方、`investigation.md` イテレーション3 の経緯 5 では、`visualize_patient_video.py` も旧形式 zip をそのまま読む決定になっている。CLI から旧形式 zip を指定して描画できることが完了条件から漏れている。

修正提案: M5 の目的・入力に旧形式 zip を追加し、旧形式 zip からの描画も確認する完了条件を加える。
