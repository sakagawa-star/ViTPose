"""feat-063 M1-1: 案件テストの実行環境の疎通テスト"""
import sys


def test_smoke() -> None:
    assert sys.version_info[:2] == (3, 10)
