# codex-17 レビュー結果

- 日付: 2026-12-08
- 対象ファイル: `m3-converter/requirements.md`、`m3-converter/design.md`（関連: `roadmap.md`）
- ストリーム名: `rev-vitpose-feat-063`
- 依頼種別: C（全文ゲート）
- 直前に `/new` を送ったか: Yes
- ゲート状態: 実施済み: codex-17.result.md
- 指摘数: 高 0 / 中 1 / 低 0
- 収束判定: 未収束（次: 全件反映 → B）
- トークン実測: "total_token_usage":{"input_tokens":774761,"cached_input_tokens":691968,"cache_write_input_tokens":0,"output_tokens":3426,"reasoning_output_tokens":1088,"total_tokens":778187}（会話の累積値）
- rollout: `/home/sakagawa/.codex/sessions/2026/12/08/rollout-2026-12-08T12-47-56-01a253c3-e21f-7281-b820-5b6f4496bd60.jsonl`

## 指摘

### 中: 全フレームを比較できていなくても検証が合格する（`design.md` 4.2 処理手順 7）

件数確認に使う `len(reader)` は索引の `count` の合計である。一方、比較に使う `zip(reader.iter_frames(), JSON 一覧)` は短い側で終了する。そのため、索引が 3 件・実レコードが 2 件の場合、先頭 2 件が一致すれば、不足した 1 件を比較せず `passed` 真になる（既存の読み出し器によるメモリ上の再現で確認）。FR-004 の「全フレームの確認」とロードマップ M3 の完了条件を保証できない。

修正案: `zip_longest` で片側の不足・余剰を不合格にし、実際に読み出した件数も入力件数と照合する。不足・余剰を検出する確認ケースを追加する。

その他: 案件フォルダの文書の存在・配置と、対象 2 文書の必須構成は適合。重大な矛盾・参照切れ・ロードマップとの不整合はなし。

## 対応

- `design.md` 4.2 処理手順 7: `itertools.zip_longest(..., fillvalue=None)` に変え、片側が `None` の組を 4 つの確認すべてで不一致に数える。読み出した件数 `record_count` を数える
- 処理手順 8: 確認 `iterated`（`record_count` が旧形式の JSON の数と一致）を追加。結果の JSON に `count.actual`・`iterated` を追加
- 2.2 依存関係: `itertools`・`logging`（7 節で既に使っていた）を追加
- 5 節フェーズ A: 余剰の検出の確認を追加（JSON を 1 つ追加して再実行し、終了コード 2・`count` と `iterated` 偽・各確認の不一致 1 件を期待）
