# codex-42 レビュー結果

- 日付: 2026-12-10
- 対象ファイル: `m3c-zip-module/requirements.md`、`m3c-zip-module/design.md`（関連: `roadmap.md`）
- ストリーム名: rev-vitpose-feat-063
- 依頼種別: C（全文ゲート）
- 直前に `/new` を送ったか: Yes
- ゲート状態: 実施済み: codex-42.result.md
- 指摘数: 高 0 / 中 1 / 低 0
- 収束判定: 未収束（次: B）
- トークン実測: total_tokens 462,841（input 460,275、cached 389,120、output 2,566、reasoning 735。`/new` 後のセッション累積）
- rollout jsonl: `~/.codex/sessions/2026/12/10/rollout-2026-12-10T13-48-00-01a25e47-99e2-7e43-8e19-b8bd799a5c7a.jsonl`

## 回答

[AGENTS.md適用]

中：イテレータが閉じた ZipFile の目次を保持し、メモリ制限を超える実装になります。

design.md:221 の手順では、取得した ZipFile をローカル変数に保持したまま yield できます。T28 のようにイテレータを中断して別の zip の get() を呼ぶと、旧 zip は閉じられますが、Python の ZipFile.close() は目次の filelist・NameToInfo を解放しません。このため、中断中の旧目次と新キャッシュの目次が同時に残ります。

これは requirements.md:153 の目次を最大1個分とするメモリ要件を満たしません。T28 の zf.fp is None の確認だけでは検出できません。

修正案： yield 前にイテレータ側の ZipFile への参照を手放し、キャッシュ切替時にも旧オブジェクトを保持しない手順を明記してください。テストにも、閉じた旧 ZipFile がイテレータに保持されないことの確認を追加してください。

対象2文書の全文、参照先、工程上の文書配置、ロードマップの目的・完了条件を確認し、ほかに重大な問題は見つかりませんでした。

高0・中1。最終ゲートは未収束です。

## 対応

- 中 1: `design.md` 4.2 に、キャッシュの切り替えで閉じた `ZipFile` とフレームの一覧への参照を `None` にして手放すこと、1 フレームの読み出しをメソッド `_read_frame` に置いて `ZipFile` への参照をその中だけで持ち、イテレータのローカル変数に `ZipFile` を置かないことを書いた。T28 を、`gc.collect()` の後に、それまでに開いた `ZipFile` の弱参照がすべて解放済みであることを確かめるものにした（閉じただけで参照が残る場合も検出する）
