# feat-063 M1-1 要求仕様書: pytest の導入と初回疎通

## 1. 概要

- **何を作るのか**: 本リポジトリの案件用の自動テストを `uv run pytest tests/scripts -v` で実行できる環境を用意し、最小のテスト 1 件で疎通を確認する
- **なぜ作るのか**: feat-063 の M1（共通読み書きモジュール）以降は自動テストで検証する。現在の環境には pytest が入っておらず、`tests/scripts/` と `tests/results/` も存在しない（`roadmap.md` 前提 A12）
- **誰が使うのか**: 本リポジトリで案件を実装・検証する開発者（Claude Code と実装担当のサブエージェントを含む）
- **どこで使うのか**: 本リポジトリの uv 仮想環境（Python 3.10.16、`docs/TECH_STACK.md`）

## 2. 用語定義

本書・`design.md`・テストコードで同じ用語を使う。

| 用語 | 定義 |
|---|---|
| 案件テスト | `tests/scripts/` に置く、本リポジトリの案件の自動テスト（`CLAUDE.md`「テスト」）。`tests/` 直下の MMPose 本体のテストは含まない |
| 実行コマンド | リポジトリのルートで実行する `uv run pytest tests/scripts -v`（`CLAUDE.md`「テスト」で定めたコマンド。変更しない） |
| 疎通テスト | 実行環境の動作確認だけを目的とする最小のテスト（`tests/scripts/test_smoke.py`） |
| MMPose 本体の pytest 設定 | リポジトリのルートにある `pytest.ini` と `setup.cfg` の `[tool:pytest]` 節 |

## 3. 機能要求

| ID | 機能名 | 概要 | 入力 | 出力 | 受け入れ基準 | 優先度 |
|---|---|---|---|---|---|---|
| FR-001 | pytest の導入 | uv 仮想環境に pytest 9.2.0 を導入する | なし | uv 仮想環境に pytest 9.2.0 が入った状態 | (1) `uv run python -c "import pytest; print(pytest.__version__)"` の出力が `9.2.0` である | Must |
| FR-002 | 案件テストの実行設定 | 実行コマンドが、MMPose 本体の pytest 設定の影響を受けずに `tests/scripts/` の案件テストだけを収集・実行するようにする | 実行コマンド | pytest の実行結果 | (1) 実行コマンドの出力に `unrecognized arguments` を含まない (2) 実行コマンドが収集するテストは `tests/scripts/` 配下のファイルに限られる（出力の収集結果に `tests/scripts/` 以外のパスがない） | Must |
| FR-003 | 疎通テスト | 実行環境の動作確認のための最小のテストを 1 件置く | 実行コマンド | 疎通テストの結果 | (1) 実行コマンドの終了コードが 0 である (2) 出力の最終行の集計が `1 passed` で、`failed`・`error`・`skipped` を含まない | Must |
| FR-004 | テスト結果の保存 | 実行コマンドの出力をテスト結果ファイルに保存する | 実行コマンドの標準出力と標準エラー出力 | `tests/results/feat-063_test_result.txt` | (1) ファイルが存在する (2) 内容が実行コマンドの出力そのもの（加工なし）で、FR-003 の (2) の集計行を含む | Must |
| FR-005 | 技術スタックの記録 | 導入した pytest を `docs/TECH_STACK.md` のライブラリ一覧に記録する | なし | `docs/TECH_STACK.md` の更新 | (1) ライブラリ一覧の表に pytest の行があり、バージョン `9.2.0`・用途・選定理由が記入されている | Must |

MVP の範囲: FR-001〜FR-005 のすべて。

## 4. 非機能要求

- **パフォーマンス**: 規定しない（疎通テスト 1 件のみ）
- **対応環境**: 本リポジトリの uv 仮想環境（Ubuntu 24.04.3 LTS、Python 3.10.16）。GPU は使わない
- **信頼性**: MMPose 本体のテスト（`tests/` 直下）の実行方法を変えない（3 節の制約 C-2）

## 5. 制約条件

| ID | 制約 |
|---|---|
| C-1 | 導入するライブラリは pytest 9.2.0 だけとする（pytest が依存として引き込むライブラリを除く）。pytest プラグイン（xdoctest を含む）は導入しない |
| C-2 | MMPose 本体の pytest 設定（ルートの `pytest.ini`、`setup.cfg`）を変更しない |
| C-3 | 実行コマンドは `uv run pytest tests/scripts -v` のまま変えない（追加の引数を前提にしない） |
| C-4 | パッケージの導入は環境の変更にあたるため、実行前に利用者の承認を得る（`CLAUDE.md`「開発方針」） |
| C-5 | Python は uv 経由で実行する（`python` / `pip` を直接実行しない） |

## 6. 範囲外

- 新形式の読み書きモジュールとそのテスト（M1 で扱う）
- MMPose 本体のテスト（`tests/` 直下）の実行・修正
- `pyproject.toml` への依存の宣言（本リポジトリは `pyproject.toml` に依存を宣言せず、`uv pip install` で環境を構築している。`docs/TECH_STACK.md`「環境構築手順」）
