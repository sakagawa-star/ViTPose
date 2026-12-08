# feat-063 M1 機能設計書: 新形式の共通読み書きモジュール

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 3.1 ファイル形式、4.1 `PoseStoreWriter` |
| FR-002 | 4.2 `PoseStoreReader.iter_frames` |
| FR-003 | 4.2 `PoseStoreReader.iter_frames_reverse` |
| FR-004 | 4.2 `PoseStoreReader.get` |
| FR-005 | 4.2 `PoseStoreReader.header` |
| FR-006 | 4.3 索引の読み込みと再構築 |
| FR-007 | 3.1 ファイル形式、7 テスト T12 |
| FR-008 | 4.1 入力検査 |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 |
|---|---|---|
| `scripts/pose_store.py` | 新規 | 新形式の読み書きモジュール（本書 3〜6 節） |
| `tests/scripts/test_pose_store.py` | 新規 | 自動テスト（本書 7 節） |
| `tests/scripts/pytest.ini` | 変更 | `pythonpath` の 1 行を追加（7.1） |
| `tests/results/feat-063_test_result.txt` | 上書き | 全件実行の結果（7.3） |

上記以外のファイルは変更しない。

### 2.2 依存関係

- `scripts/pose_store.py` は Python 標準ライブラリ（`bisect`・`gzip`・`json`・`logging`・`os`・`zlib`・`typing`）だけを import する。本リポジトリのほかのモジュールを import しない
- `tests/scripts/test_pose_store.py` は `pose_store` と標準ライブラリ・pytest を import する

## 3. 技術スタック

- Python 3.10.16（uv 仮想環境）、標準ライブラリのみ
- テスト: pytest 9.2.0（M1-1 で導入済み）

### 3.1 ファイル形式

出力先はベースパス `{base}`（拡張子を含まないパス。例: `out/cam01`）で指定し、次の 2 ファイルを作る。

| ファイル | パス |
|---|---|
| 本体ファイル | `{base}.jsonl.gz` |
| 索引ファイル | `{base}.idx.jsonl` |

#### 本体ファイル

- 複数の gzip メンバーを順に連結したバイト列。gzip の仕様（RFC 1952）上、連結したメンバーは 1 つの gzip ファイルとして展開でき、展開結果は各メンバーの展開結果の連結になる
- 先頭のメンバーはヘッダ 1 行だけを含む（ヘッダメンバー）。2 番目以降の各メンバーが 1 ブロックで、フレームレコードを 1 行ずつ、最大ブロック行数個含む
- 各行は JSON 1 個と改行 `\n`。文字コードは UTF-8（`json.dumps` の既定 `ensure_ascii=True` で書くため、実際には ASCII のみ）
- JSON の直列化は `json.dumps(obj, separators=(",", ":"))`（区切りの空白を省く。それ以外は既定値。`allow_nan=True` は既定のまま）
- 各メンバーは `gzip.compress(data, compresslevel=6, mtime=0)` で作る（`mtime=0` は同じ入力から同じバイト列を作るため）

ヘッダ（1 行目の JSON）のキー（この 5 キーだけを、この順で書く）:

| キー | 型 | 値 |
|---|---|---|
| `format` | str | 固定値 `"pose-store-jsonl"` |
| `format_version` | int | 固定値 `1` |
| `video` | str | 書き出し器に与えた動画名 |
| `fps` | float | 書き出し器に与えた公称 fps |
| `block_lines` | int | ブロック行数 |

フレームレコード（2 行目以降の JSON）: フレーム辞書のキーをそのままの順で書き、その後ろに次の 2 キーを加える。

| キー | 型 | 値 |
|---|---|---|
| `frame_idx` | int | フレーム番号（0 以上） |
| `elapsed_sec` | float または null | 経過時間（秒）。書き出し器に `None` を与えた場合は `null` |

フレーム辞書が既に `frame_idx` / `elapsed_sec` を持ち、値が引数と等しい場合は、キーの位置を変えずにそのまま書く（新形式から読んだフレームレコードを書き戻す場合）。

#### 索引ファイル

- テキストファイル。各行は JSON 1 個と改行 `\n`。直列化は本体ファイルと同じ
- 1 行目は索引ヘッダ、2 行目以降は 1 ブロック 1 行のブロック記録

索引ヘッダのキー（この順）: `format`（固定値 `"pose-store-index"`）、`format_version`（固定値 `1`）、`header_length`（int。本体ファイルのヘッダメンバーのバイト数）

ブロック記録のキー（この順）:

| キー | 型 | 値 |
|---|---|---|
| `offset` | int | 本体ファイル内のメンバー先頭のバイトオフセット |
| `length` | int | メンバーのバイト数 |
| `first_frame` | int | ブロック内の最小フレーム番号 |
| `last_frame` | int | ブロック内の最大フレーム番号 |
| `count` | int | ブロック内のフレームレコード数 |

例（意図の伝達用。値は架空）:

```
{"format":"pose-store-index","format_version":1,"header_length":98}
{"offset":98,"length":51234,"first_frame":0,"last_frame":999,"count":1000}
{"offset":51332,"length":50871,"first_frame":1000,"last_frame":1999,"count":1000}
```

## 4. 各機能の詳細設計

### 4.1 `PoseStoreWriter`（FR-001・FR-008）

#### インターフェース

```python
class PoseStoreWriter:
    def __init__(self, base: str, video: str, fps: float,
                 block_lines: int = DEFAULT_BLOCK_LINES,
                 overwrite: bool = False) -> None: ...
    def write(self, frame_idx: int, elapsed_sec: float | None, frame: dict) -> None: ...
    def close(self) -> None: ...
    def __enter__(self) -> "PoseStoreWriter": ...
    def __exit__(self, exc_type, exc, tb) -> None: ...  # close() を呼ぶ。例外は抑止しない
```

モジュール定数: `DEFAULT_BLOCK_LINES: int = 1000`、`FORMAT_NAME = "pose-store-jsonl"`、`INDEX_FORMAT_NAME = "pose-store-index"`、`FORMAT_VERSION = 1`、`COMPRESS_LEVEL = 6`

#### 処理手順

`__init__`:

1. 入力検査（下表）を行う
2. 本体ファイルと索引ファイルを `"wb"` で開く（`overwrite=True` のときは既存のファイルを切り詰める）
3. ヘッダの dict を作り、`json.dumps(...) + "\n"` を UTF-8 でエンコードし、`gzip.compress(..., compresslevel=6, mtime=0)` でヘッダメンバーを作って本体ファイルに書く。`flush()` する
4. 索引ヘッダ（`header_length` はヘッダメンバーのバイト数）を索引ファイルに 1 行書き、`flush()` する
5. 内部状態: 書き込み位置 `offset`（= ヘッダメンバーのバイト数）、未圧縮のバッファ（フレームレコードの行のリスト）、バッファ内の最小・最大フレーム番号、直前のフレーム番号 `last_frame_idx = None`、`closed = False`、`failed = False`（I/O エラーが起きたことを示す）

`write(frame_idx, elapsed_sec, frame)`:

1. 入力検査（下表）を行う
2. フレームレコードを作る: `record = dict(frame)` とし、`frame_idx` / `elapsed_sec` のキーがなければ末尾に加える（あれば値が等しいことを検査済みなのでそのまま）
3. `json.dumps(record, separators=(",", ":"))` をバッファに追加し、`last_frame_idx = frame_idx` とする
4. バッファの行数がブロック行数に達したら、ブロックを書き出す（下記）

ブロックの書き出し（バッファが空でないときだけ行う）:

1. バッファの各行に `\n` を付けて連結し、UTF-8 でエンコードして `gzip.compress(..., compresslevel=6, mtime=0)` でメンバーを作る
2. 本体ファイルにメンバーを書き、`flush()` する
3. 索引ファイルにブロック記録（`offset`・`length`・`first_frame`・`last_frame`・`count`）を 1 行書き、`flush()` する。この処理はメソッド `_append_index_record(self, record: dict) -> None` に置く（テストで I/O エラーを模擬するため）。本体ファイルの後に索引ファイルを書く順序を守る（索引が本体に存在しない位置を指さないため）
4. `offset += length`、バッファを空にする

ブロックの書き出しで I/O エラーが起きた場合（手順 2・3 で `OSError` が送出された場合）:

1. `failed = True` とし、バッファを空にする（同じブロックを再び書かないため）
2. 本体ファイルと索引ファイルを閉じる。閉じる処理で出た `OSError` は無視する（元の例外を優先する）
3. `closed = True` とし、元の `OSError` をそのまま送出する

この時点の本体ファイルには、失敗したブロックのメンバーが完全に、または途中まで書かれていることがある。読み出し器は 4.3 の走査でこれを扱う（完全に書かれていれば 1 ブロックとして補い、途中までなら切れたブロックとして無視する）。同じフレームが本体に 2 回書かれることはない。

`close()`:

1. `closed` が真なら何もしない（2 回目以降の呼び出し、および I/O エラーの後の呼び出しは無害）
2. バッファが空でなければブロックを書き出す（ここで I/O エラーが起きた場合も上記の手順に従う）
3. 本体ファイルと索引ファイルを閉じ、`closed = True` とする

`__exit__` は例外の有無にかかわらず `close()` を呼ぶ（例外で抜けた場合も、それまでに `write` したフレームを残す）。

#### 入力検査

| 検査 | 時点 | 条件 | 例外とメッセージ |
|---|---|---|---|
| ブロック行数 | `__init__` | `block_lines` が int でない、または 1 未満 | `ValueError(f"block_lines must be an integer >= 1: {block_lines!r}")` |
| 既存ファイル | `__init__` | `overwrite=False` で、本体ファイルまたは索引ファイルが存在する | `FileExistsError(f"output already exists: {path}")`（`path` は存在したファイル。両方あれば本体ファイル） |
| 閉じた後の書き込み | `write` | `closed` が真（I/O エラーの後を含む） | `ValueError("writer is closed")` |
| フレーム番号の型 | `write` | `frame_idx` が int でない（bool も拒否）、または 0 未満 | `ValueError(f"frame_idx must be a non-negative integer: {frame_idx!r}")` |
| フレーム番号の順序 | `write` | `last_frame_idx` が None でなく、`frame_idx <= last_frame_idx` | `ValueError(f"frame_idx must be strictly increasing: {frame_idx} after {last_frame_idx}")` |
| フレーム辞書の型 | `write` | `frame` が dict でない | `TypeError(f"frame must be a dict: {type(frame).__name__}")` |
| 既存キーの不一致 | `write` | `frame` が `frame_idx` を持ち値が引数と異なる、または `elapsed_sec` を持ち値が引数と異なる | `ValueError(f"frame has conflicting {key}: {frame[key]!r} != {value!r}")` |

出力先のディレクトリが存在しない場合は作らない（`open` の `FileNotFoundError` をそのまま送出する）。

### 4.2 `PoseStoreReader`（FR-002〜FR-005）

#### インターフェース

```python
class PoseStoreReader:
    def __init__(self, base: str) -> None: ...
    @property
    def header(self) -> dict: ...                      # FR-005。ヘッダの dict の写し
    def __len__(self) -> int: ...                      # フレームレコードの総数
    def iter_frames(self, start: int | None = None,
                    end: int | None = None) -> Iterator[dict]: ...           # FR-002
    def iter_frames_reverse(self, start: int | None = None,
                            end: int | None = None) -> Iterator[dict]: ...   # FR-003
    def get(self, frame_idx: int) -> dict | None: ...  # FR-004
    def close(self) -> None: ...
    def __enter__(self) -> "PoseStoreReader": ...
    def __exit__(self, exc_type, exc, tb) -> None: ...  # close() を呼ぶ
```

返すフレームレコードは、本体ファイルの 1 行を `json.loads` した dict（フレーム辞書のキー + `frame_idx` + `elapsed_sec`）である。

#### 処理手順

`__init__`:

1. 本体ファイルを `"rb"` で開く。存在しなければ `FileNotFoundError` をそのまま送出する
2. ヘッダを読む: 先頭のメンバーを 4.4 の「メンバーの展開」で展開し、1 行の JSON として読む。`format` が `"pose-store-jsonl"` でない、または `format_version` が 1 でない場合は `ValueError(f"unsupported format: {format!r} version {format_version!r}")`。ヘッダメンバーを展開できない場合、または展開したテキストの 1 行目が JSON として読めない（行がない場合を含む）場合は `ValueError("cannot read header")`（いずれも本体ファイルを閉じてから送出する）
3. ブロックの一覧（ブロック記録のリスト）を 4.3 の手順で作る
4. 展開済みブロックのキャッシュを空にする（キャッシュは 1 ブロック分だけ持つ: ブロック番号と、そのブロックのフレームレコードのリスト）

範囲の指定（`iter_frames` と `iter_frames_reverse` で共通）:

- `start` が None なら下限なし、`end` が None なら上限なし。両端を含む（`start <= frame_idx <= end`）
- `start > end`（両方 None でないとき）の場合は 1 件も返さない
- 対象のブロックは `last_frame >= start` かつ `first_frame <= end` のもの

`iter_frames(start, end)`: 対象のブロックをブロック一覧の順に 1 つずつ展開し（4.4）、ブロック内のフレームレコードを先頭から順に、範囲内のものだけ返す。

`iter_frames_reverse(start, end)`: 対象のブロックをブロック一覧の逆順に 1 つずつ展開し、ブロック内のフレームレコードを末尾から順に、範囲内のものだけ返す。

`get(frame_idx)`: ブロック一覧の `first_frame` を二分探索（`bisect.bisect_right` で `first_frame` の昇順リストを探す）し、`first_frame <= frame_idx <= last_frame` のブロックを特定する。該当ブロックがなければ `None`。あれば展開し、ブロック内で `frame_idx` が一致するフレームレコードを返す。一致するものがなければ（フレーム番号の欠番）`None`。

ブロックの展開はメソッド `_load_block(self, block_no: int) -> _BlockRecords` を通す。`_BlockRecords` は `list` を継承しただけのクラス（`class _BlockRecords(list): pass`。`weakref` で参照できるようにするため）で、1 ブロック分のフレームレコードを持つ。

`_load_block` の手順:

1. 要求されたブロック番号がキャッシュのブロック番号と同じなら、キャッシュを返す
2. 異なれば、まずキャッシュを解放する（`self._cache_no = None`、`self._cache = None`）
3. ブロックのメンバーを展開し（4.4）、展開したテキストを行に分けて各行を `json.loads` し、`_BlockRecords` に入れる。展開したバイト列とテキストはこの時点で参照を捨てる
4. キャッシュに設定して返す

`iter_frames` / `iter_frames_reverse` の各ブロックの処理は、次ブロックを展開する前に、ジェネレータ内の前ブロックへの参照を捨てる。手順は次のとおり（意図の伝達用）:

```python
records = None
for block_no in target_blocks:
    records = None                      # 前ブロックへの参照を捨てる
    records = self._load_block(block_no)
    ...                                 # records から範囲内のレコードを yield する
records = None
```

これにより、展開済みのブロックを参照するのは、読み出し器のキャッシュ（最大 1 ブロック）と、実行途中の各ジェネレータ（それぞれ最大 1 ブロック）だけになる。あるブロックの展開中（`_decompress_member` の呼び出し時点）には、キャッシュは解放済みで、展開を要求したジェネレータも前ブロックを手放している。したがって、そのとき生きている `_BlockRecords` は、ほかの実行途中のジェネレータが参照しているものだけ（ジェネレータが k 個なら最大 k − 1 個。`get` からの展開なら最大 k 個）である（利用側が yield された個々のフレームレコードを保持することは妨げない）。

イテレータの実行途中にほかの読み出し（`get`、別のイテレータ）を呼ぶことは許す。各イテレータは自分が参照しているブロックから読み続けるため、結果はほかの読み出しの影響を受けない。

`__len__`: ブロック一覧の `count` の合計。

`close()`: 本体ファイルを閉じる。2 回目以降は何もしない。

### 4.3 索引の読み込みと再構築（FR-006）

ブロック一覧は次の手順で作る。

1. 本体ファイルのバイト数 `body_size` を `os.path.getsize` で得る
2. 索引ファイルがあれば読む:
   - 1 行目（索引ヘッダ）が JSON として読めない、`format` が `"pose-store-index"` でない、または `format_version` が 1 でない場合は、索引ファイルがないものとして手順 3 に進む（警告「index header is invalid; rebuilding from body」を出す。この場合、手順 4 の警告は出さない）
   - 2 行目以降を順に JSON として読み、ブロック記録とする。JSON として読めない行、必要な 5 キーがない行、`offset + length > body_size` の行に達したら、その行以降を使わない（途中停止で最終行が切れた場合）
   - 採用したブロック記録の末尾位置 `scan_from` = 最後のブロック記録の `offset + length`（ブロック記録が 0 件なら索引ヘッダの `header_length`）
3. 索引ファイルがない場合（または手順 2 で無効とした場合）: ブロック記録を 0 件、`scan_from` = ヘッダメンバーのバイト数（4.2 `__init__` 手順 2 で展開したときの消費バイト数）とする
4. `scan_from < body_size` なら、本体ファイルの `scan_from` 以降を走査してブロック記録を補う（下記）。走査で 1 件以上補った場合は、手順 2 で索引ヘッダを無効とした場合を除き、索引ファイルがあれば警告「index is incomplete; recovered {n} blocks from body」を出す（索引ファイルがない場合は警告「index not found; rebuilt {n} blocks from body」）

本体ファイルの走査:

1. 位置 `pos = scan_from` から、4.4 の「メンバーの展開」で 1 メンバーずつ展開する
2. 展開できた場合: 展開したテキストを行に分け、各行を JSON として読み、`frame_idx` の最小・最大と行数からブロック記録を作って一覧に加える。ただし、JSON として読めない行がある、`frame_idx` を持たない行がある、または行が 0 件の場合は、手順 3 の「展開できない場合」と同じ扱いにする。`pos` に消費バイト数を加え、`pos < body_size` なら次のメンバーへ
3. 展開できない場合（途中で切れたメンバー、壊れたメンバー、および手順 2 のただし書きに当たる場合）: 走査を終え、警告「truncated or corrupt block at offset {pos}; ignored {body_size - pos} bytes」を 1 回出す。それ以降のバイトは読まない

警告は `logging.getLogger("pose_store")` の WARNING で出す。

### 4.4 メンバーの展開

本体ファイルの位置 `pos` から 1 つの gzip メンバーを展開する関数。

```python
def _decompress_member(f: BinaryIO, pos: int, length: int | None) -> tuple[bytes, int]:
    """位置 pos の gzip メンバー 1 個を展開し、(展開後のバイト列, 消費バイト数) を返す。
    length が None のときはメンバーの終端を探しながら読む。展開できない場合は ValueError。"""
```

処理手順:

1. `d = zlib.decompressobj(wbits=31)`（31 = gzip 形式のヘッダ・トレーラを扱う指定）
2. `f.seek(pos)` し、`length` が与えられていればそのバイト数を、None なら 1 MiB ずつ読み、`d.decompress(chunk)` に与える
3. `d.eof` が真になったら終了する。消費バイト数 = 与えたバイト数の合計 − `len(d.unused_data)`
4. ファイル末尾に達しても `d.eof` が偽の場合、または `zlib.error` が出た場合は `ValueError` を送出する
5. `length` が与えられていて、消費バイト数が `length` と異なる場合も `ValueError` を送出する

ブロック記録がある（索引で位置がわかっている）ブロックの展開に失敗した場合は、`ValueError(f"corrupt block {block_no} at offset {offset}")` を送出する（読み出しを続けない。4.3 の走査中の失敗とは扱いが異なる）。

コード例はいずれも意図の伝達用であり、そのまま写すことを要求しない。

## 5. 境界条件

| 条件 | 振る舞い |
|---|---|
| フレームを 1 件も書かずに `close` | 本体ファイルはヘッダメンバーのみ、索引ファイルは索引ヘッダのみ。読み出し器は `len == 0`、`iter_frames` / `iter_frames_reverse` は 0 件、`get` は `None` |
| フレーム数がブロック行数の倍数 | 最後のブロックも満杯で書かれ、`close` で空のブロックは書かない |
| ブロック行数 1 | 1 フレーム 1 ブロック |
| フレーム番号が飛ぶ（例: 0, 1, 5） | そのまま書く。`get(2)` は `None` |
| 途中停止（`close` 前） | 満杯になって書き出したブロックまでが残る。バッファのフレームは失われる（`roadmap.md` 前提 A5） |
| 索引ファイルがない | 本体ファイルを走査して読む（4.3） |
| ディスク容量不足 | `write` / `close` の `OSError` をそのまま送出する（捕捉しない） |

## 6. ログ・デバッグ設計

- ロガー名 `pose_store`（`logging.getLogger("pose_store")`）。ハンドラは設定しない（利用側に任せる）
- WARNING: 4.3 の 4 種類の警告（索引ヘッダ不正・索引の不足分を本体から補った・索引がない・切れた／壊れたブロックを無視）。それぞれ 1 回の読み出し器の生成につき最大 1 回
- それ以外のログは出さない

## 7. テスト

### 7.1 `tests/scripts/pytest.ini` の変更

`tests/scripts/` から `scripts/pose_store.py` を import できるよう、`tests/scripts/pytest.ini` の末尾に次の 1 行を追加する（rootdir `tests/scripts` からの相対パス）。既存の 3 行は変更しない。

```ini
pythonpath = ../../scripts
```

### 7.2 テストケース（`tests/scripts/test_pose_store.py`）

各テストは pytest の `tmp_path` に出力する。共通の補助関数 `make_frame(i: int) -> dict` は、
`{"version": 1.3, "people": [{"person_id": [-1], "pose_keypoints_2d": [float(i), float(i) + 0.5, 0.9], "bbox": [1.0, 2.0, 3.0, 4.0]}]}` を返す（`i` が 3 の倍数のときは `"people": []`）。
経過時間は `i / 30.0`、動画名は `"cam01"`、公称 fps は `30.0` とする。

| ID | 要求 | 内容 | 期待結果 |
|---|---|---|---|
| T1 | FR-001-1,2 | 2,500 フレーム（0〜2499）をブロック行数 1,000 で書く | `tmp_path` 内のファイルが `cam01.jsonl.gz` と `cam01.idx.jsonl` の 2 つだけ。索引のブロック記録が 3 行で、`count` が 1000・1000・500、`first_frame`/`last_frame` が (0,999)・(1000,1999)・(2000,2499) |
| T2 | FR-001-3 | ブロック行数を省略して 1,500 フレーム書く | ヘッダの `block_lines` が 1000、ブロック記録が 2 行 |
| T3 | FR-002-1 | T1 と同じ条件で書いて `iter_frames()` | 2,500 件で、各要素が `{**make_frame(i), "frame_idx": i, "elapsed_sec": i / 30.0}` と `==` |
| T4 | FR-002-2 | T1 と同じ条件で `iter_frames(998, 1001)` と `iter_frames(2400, None)` | フレーム番号がそれぞれ [998, 999, 1000, 1001] と 2400〜2499 |
| T5 | FR-003-1 | T1 と同じ条件で `iter_frames_reverse()` | T3 の結果を逆順にしたリストと `==` |
| T6 | FR-003-2 | T1 と同じ条件で `iter_frames_reverse(998, 1001)` | フレーム番号が [1001, 1000, 999, 998] |
| T7 | FR-004-1 | T1 と同じ条件で `get` を 0・999・1000・1234・2499 で呼ぶ | それぞれ T3 の期待値と `==` |
| T8 | FR-004-2 | フレーム番号 0, 1, 5, 6 だけをブロック行数 2 で書き、`get` を 2・4・7・100 で呼ぶ | すべて `None`。`get(5)` は期待値と `==` |
| T9 | FR-005-1,2 | T1 の `header`。別にフレーム 0 件で閉じたファイルの `header` と `len` | T1 は `{"format": "pose-store-jsonl", "format_version": 1, "video": "cam01", "fps": 30.0, "block_lines": 1000}` と `==`。0 件のファイルは同じヘッダ（`block_lines` は与えた値）で `len == 0`、`list(iter_frames()) == []` |
| T10 | FR-006-1 | ブロック行数 1,000 で 1,500 フレームを `write` した直後（`close` 前）に 2 ファイルを `shutil.copyfile` で別名に写し、写しを読む。元の書き出し器はその後 `close` する | 写しの `len == 1000`、`iter_frames()` が T3 の先頭 1,000 件と `==` |
| T11 | FR-006-2 | T1 と同じ条件で書いて閉じた後、本体ファイルの末尾 100 バイトを削り、索引ファイルの最終行の末尾 10 バイトを削る | `len == 2000`、`iter_frames()` が T3 の先頭 2,000 件と `==`。`caplog` で `pose_store` の WARNING に `truncated or corrupt block` を含むレコードが 1 件 |
| T12 | FR-007-1 | T1 と同じ条件で書いて閉じた後、`gzip.open(本体, "rt")` で全行を読む | 行数 2,501。1 行目を `json.loads` したものが T9 のヘッダと `==`、2 行目以降が T3 の期待値の順と `==` |
| T13 | FR-006-3 | T1 と同じ条件で書いて閉じた後、索引ファイルを削除して読む | `header`・`iter_frames()`・`iter_frames_reverse()`・`get(1234)`・`len` が T3・T5・T7・T9 の期待値と一致。WARNING に `index not found` を含むレコードが 1 件 |
| T14 | FR-008-1 | フレーム 5 の後にフレーム 5、フレーム 5 の後にフレーム 3 を `write` | どちらも `ValueError` |
| T15 | FR-008-2 | 同じベースパスに 2 回書き出し器を作る（2 回目は `overwrite` 省略）。続けて `overwrite=True` で作る | 2 回目は `FileExistsError`。`overwrite=True` は例外なし |
| T16 | FR-008-3 | `block_lines=0` で書き出し器を作る | `ValueError` |
| T17 | FR-008-4 | `write(5, 1.0, {"version": 1.3, "people": [], "frame_idx": 4})` と `write(5, 1.0, {"version": 1.3, "people": [], "elapsed_sec": 2.0})` | どちらも `ValueError` |
| T18 | 3.1 | `write(0, None, make_frame(0))` で書いて読む | 読んだレコードの `elapsed_sec` が `None` |
| T19 | 3.1 | T3 で読んだフレームレコードを、別のベースパスの書き出し器に `write(rec["frame_idx"], rec["elapsed_sec"], rec)` で書き戻して読む | 読んだ結果が T3 の期待値と `==`（キーの重複・不一致の例外が出ない） |
| T20 | 4.1（I/O エラー） | ブロック行数 1,000 で書き出し器を作り、`monkeypatch.setattr(writer, "_append_index_record", ...)` で `OSError("simulated")` を送出する関数に差し替え、0〜999 の 1,000 フレームを `write` する | 1,000 件目の `write` が `OSError` を送出する。続けて `close()` を呼んでも例外が出ない。`write(1000, ...)` は `ValueError`。その後の読み出し器で `len == 1000`、`iter_frames()` が T3 の先頭 1,000 件と `==`（重複なし）。WARNING に `index is incomplete` を含むレコードが 1 件 |
| T21 | 4.2（メモリ） | `pose_store._decompress_member` を、「`gc.collect()` を実行し、それまでに `_load_block` が返した `_BlockRecords` の弱参照がすべて解放済み（`ref() is None`）であることを assert してから元の関数を呼ぶ」関数に差し替え、`PoseStoreReader._load_block` を「元のメソッドの戻り値の弱参照をリストに記録して返す」関数に差し替える（いずれも `monkeypatch`）。T1 と同じ条件で書いたファイルを読み出し器で開き、`iter_frames()` と `iter_frames_reverse()` を、yield された各レコードのフレーム番号だけを記録しながら最後まで回す | assert が失敗しない（次ブロックの展開時に前ブロックが解放されている）。記録したフレーム番号が T3・T5 の順と一致する |
| T22 | 4.2（メモリ・読み出しの混在） | T21 と同じ 2 つの差し替えを行うが、`_decompress_member` の差し替え関数は「`gc.collect()` の後、生きている `_BlockRecords` の弱参照が 1 個以下であることを assert する」ものにする。T1 と同じ条件で書いたファイルを開き、`it = reader.iter_frames()` として `next(it)` を 1 回呼び、`reader.get(1000)` と `reader.get(2000)` を呼んだ後、`it` を最後まで回してフレーム番号を記録する | assert が失敗しない。`get(1000)`・`get(2000)` が T3 の期待値と `==`。`it` から記録したフレーム番号が 0〜2499 の昇順（`next(it)` の 1 件を含む） |
| T23 | FR-006（索引ヘッダ不正） | T1 と同じ条件で書いて閉じた後、索引ファイルの 1 行目を `not json` に書き換え（2 行目以降はそのまま）、読み出し器で開く | `len == 2500`、`iter_frames()` が T3 の期待値と `==`。`caplog` の `pose_store` の WARNING がちょうど 1 件で、`index header is invalid` を含む |

### 7.3 実行と結果の保存

リポジトリのルートで `uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1` を実行し、終了コードが 0、集計行が `24 passed`（M1-1 の `test_smoke` 1 件 + 本書の 23 件）で `failed`・`error`・`skipped` を含まないことを確認する。

## 8. 設計判断の記録（ADR）

| ID | 採用 | 却下案と理由 |
|---|---|---|
| ADR-1 | ヘッダを独立したメンバーにする | ヘッダを最初のブロックの 1 行目に入れる案: ブロックの行数とフレーム数が一致しなくなり、索引の `count` と走査の扱いが分岐する |
| ADR-2 | 索引をブロックごとに追記する JSONL にする | `close` 時に索引をまとめて書く案: 途中停止すると索引が残らず、毎回本体の全走査が必要になる |
| ADR-3 | 本体を書いてから索引を書く | 逆順: 途中停止時に索引が本体に存在しないブロックを指しうる |
| ADR-4 | `zlib.decompressobj(wbits=31)` でメンバー単位に展開する | `gzip.GzipFile` で位置を指定して読む案: メンバーの境界（消費バイト数）を取得できず、索引の再構築ができない |
| ADR-5 | 圧縮レベル 6、`mtime=0` | 既定の 9: 書き込みが遅い。レベルの最適化は本案件の範囲外（M2 はブロック行数のみを測る） |
| ADR-6 | 区切りの空白を省いて直列化する | 現行と同じ既定の区切り: 内容（`json.loads` の結果）は同じで、サイズだけが増える |
| ADR-8 | I/O エラーの後は書き出し器を閉じた状態にし、バッファを捨てる | エラーの後も書き込みを続けられる案: 本体と索引の位置がずれ、同じブロックが本体に 2 回書かれうる |
| ADR-7 | 索引で位置がわかっているブロックの展開失敗は例外、走査中の失敗は警告して打ち切る | すべて警告で読み飛ばす案: 途中のブロックの破損を見落とし、欠けたデータを正常として後段に渡す |

## 9. 変更履歴

| 日付 | 内容 |
|---|---|
| 2026-12-07 | 初版（人レビュー承認） |
| 2026-12-07 | 実装時に実装者の判断を要した 3 点を明記した（実装報告による設計の欠陥の補修）: (1) ヘッダの 1 行目が JSON として読めない場合も `cannot read header` とする（4.2）。(2) 走査中に展開はできたが JSON として読めない行・`frame_idx` のない行・0 行のメンバーは、展開できないメンバーと同じ扱いにする（4.3）。(3) 索引ヘッダが不正な場合の警告を「index header is invalid」の 1 件だけにし、「index is incomplete」を重ねて出さない（4.3）。テスト T23 を追加し、全件数を 24 にした |
