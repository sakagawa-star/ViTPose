# feat-063 M1-1 機能設計書: pytest の導入と初回疎通

## 1. 対応要求マッピング

| 要求 ID | 設計セクション |
|---|---|
| FR-001 | 4.1 pytest の導入 |
| FR-002 | 4.2 案件テスト用の pytest 設定 |
| FR-003 | 4.3 疎通テスト |
| FR-004 | 4.4 テスト結果の保存 |
| FR-005 | 4.5 技術スタックの記録 |

## 2. システム構成

### 2.1 作成・変更するファイル

| パス | 種別 | 担当 |
|---|---|---|
| `tests/scripts/pytest.ini` | 新規 | 案件テスト用の pytest 設定（4.2） |
| `tests/scripts/test_smoke.py` | 新規 | 疎通テスト（4.3） |
| `tests/results/feat-063_test_result.txt` | 新規 | テスト結果（4.4） |
| `docs/TECH_STACK.md` | 変更 | ライブラリ一覧に pytest の行を追加（4.5） |

上記以外のファイルは変更しない。特に、ルートの `pytest.ini`・`setup.cfg`・`pyproject.toml`・`tests/__init__.py` は変更しない。
`tests/scripts/__init__.py` は作らない。

### 2.2 ディレクトリ構成（作業後）

```
ViTPose/
├── pytest.ini              # MMPose 本体の設定（変更しない）
├── setup.cfg               # MMPose 本体の設定（変更しない）
└── tests/
    ├── __init__.py         # MMPose 本体（変更しない）
    ├── test_*/ ...         # MMPose 本体のテスト（変更しない）
    ├── scripts/            # 新規
    │   ├── pytest.ini      # 新規
    │   └── test_smoke.py   # 新規
    └── results/            # 新規
        └── feat-063_test_result.txt  # 新規
```

## 3. 技術スタック

- Python 3.10.16（uv 仮想環境）
- pytest 9.2.0（PyPI 公開日 2026-10-27、`requires_python >=3.10`）
- パッケージ管理: uv 0.9.30。本リポジトリは `uv pip install` で環境を構築しており、`pyproject.toml` に依存を宣言しない（`docs/TECH_STACK.md`）

## 4. 各機能の詳細設計

### 4.1 pytest の導入（FR-001）

**前提**: 実行前に利用者の承認を得ていること（要求 C-4）。承認がなければ実行しない。

手順（リポジトリのルートで実行する）:

1. `uv pip install pytest==9.2.0` を実行する
2. `uv run python -c "import pytest; print(pytest.__version__)"` を実行し、出力が `9.2.0` であることを確認する

エラーハンドリング:

| エラー | 検出方法 | 処理 |
|---|---|---|
| 導入コマンドが失敗する（ネットワーク・依存解決） | 終了コードが 0 以外 | 再試行せず中断し、エラー出力をそのまま報告する |
| 導入時に既存ライブラリのバージョンが変わる | 導入コマンドの出力に `- ` で始まる行（アンインストール）がある | 中断し、変わったライブラリと前後のバージョンを報告する（`docs/TECH_STACK.md` の固定バージョンに影響するため） |
| バージョンが `9.2.0` でない | 手順 2 の出力 | 中断し、出力を報告する |

### 4.2 案件テスト用の pytest 設定（FR-002）

**背景**: ルートの `pytest.ini` は `addopts = --xdoctest --xdoctest-style=auto` を指定している。xdoctest プラグインは導入しない（要求 C-1）ため、
ルートの設定が読まれると実行コマンドは `unrecognized arguments: --xdoctest` で失敗する。

**方式**: `tests/scripts/pytest.ini` を置く。pytest は、引数に与えたパス（`tests/scripts`）から上位へ向かって設定ファイルを探し、最初に見つけた `pytest.ini` を使う。
`tests/scripts/pytest.ini` があればそれが使われ、rootdir は `tests/scripts` になり、ルートの `pytest.ini` と `setup.cfg` は読まれない。

`tests/scripts/pytest.ini` の内容（この 3 行とする。追加・変更しない）:

```ini
[pytest]
addopts =
testpaths = .
```

- `addopts =`: 空にし、ルートの設定に由来するオプションが入らないことを明示する
- `testpaths = .`: 引数なしで pytest を実行した場合の収集対象を `tests/scripts` 配下に限る（実行コマンドは引数 `tests/scripts` を与えるため、収集対象はその引数で `tests/scripts` 配下に限られる）

ADR-1（採用: `tests/scripts/pytest.ini` を置く）:

| 案 | 判断 | 理由 |
|---|---|---|
| `tests/scripts/pytest.ini` を置く | 採用 | MMPose 本体の設定を変えず（C-2）、実行コマンドも変えない（C-3） |
| ルートの `pytest.ini` から `--xdoctest` を削除する | 却下 | MMPose 本体の設定の変更になる（C-2） |
| xdoctest プラグインも導入する | 却下 | 案件テストに不要なライブラリが増え、案件テストの収集にも MMPose 本体の設定が効き続ける（C-1） |
| 実行コマンドに `-c` や `-o addopts=` を付ける | 却下 | 実行コマンドが変わる（C-3） |

### 4.3 疎通テスト（FR-003）

`tests/scripts/test_smoke.py` に、次の 1 件のテストだけを置く。

- テスト関数名: `test_smoke`
- 内容: 標準ライブラリの `sys` を import し、`sys.version_info[:2] == (3, 10)` を assert する（uv 仮想環境の Python 3.10 で実行されていることの確認）
- モジュール docstring: 「feat-063 M1-1: 案件テストの実行環境の疎通テスト」

コード例（意図の伝達用。そのまま写すことを要求しない）:

```python
"""feat-063 M1-1: 案件テストの実行環境の疎通テスト"""
import sys


def test_smoke() -> None:
    assert sys.version_info[:2] == (3, 10)
```

### 4.4 テスト結果の保存（FR-004）

1. `tests/results/` を作る（`mkdir -p tests/results`）
2. リポジトリのルートで、`uv run pytest tests/scripts -v > tests/results/feat-063_test_result.txt 2>&1` を実行する。直後に終了コードを記録する
3. 次を確認する:
   - 終了コードが 0
   - ファイルの最終行の集計が `1 passed` を含み、`failed`・`error`・`skipped` を含まない
   - ファイルに `unrecognized arguments` を含まない
   - 収集されたテストが `test_smoke.py::test_smoke` の 1 件だけである
   - ファイル冒頭の `rootdir:` 行が `tests/scripts` で終わり、`configfile:` 行が `pytest.ini` である

エラーハンドリング: いずれかの確認が満たされない場合は、回避策を入れずに中断し、`tests/results/feat-063_test_result.txt` の内容を添えて報告する。

### 4.5 技術スタックの記録（FR-005）

`docs/TECH_STACK.md` の「ライブラリ一覧」の表の最終行（`munkres` の行）の直後に、次の 1 行を追加する。表のほかの行と「最終更新」行は変更しない。

```
| pytest | 9.2.0 | 案件の自動テスト（`tests/scripts/`） | `CLAUDE.md`「テスト」で実行コマンドを `uv run pytest tests/scripts -v` と定めているため。9.2.0 は導入時点（2026-12-07）の最新安定版で Python 3.10 に対応する（feat-063） |
```

## 5. 境界条件

- `tests/scripts/` にテストが 1 件もない状態は本マイルストーンの完了後には生じない（疎通テストが常に 1 件ある）
- pytest がすでに 9.2.0 で入っている場合: 4.1 の手順 1 は「already satisfied」となり、そのまま手順 2 に進む

## 6. ログ・デバッグ設計

新たなログ出力はない。pytest の `-v` 出力をテスト結果ファイルに保存する（4.4）。

## 7. テスト

本マイルストーンのテストは 4.3 の疎通テストそのものであり、4.4 の確認項目が受け入れ基準（FR-002〜FR-004）の判定を兼ねる。
FR-001 は 4.1 の手順 2、FR-005 は `docs/TECH_STACK.md` の追加行の目視で判定する。
