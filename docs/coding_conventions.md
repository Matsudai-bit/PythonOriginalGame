# Python コーディング規約

既存の Unity/C# 用規約を Python 3.14 / Pyxel 用に置き換えたもの。保守性、役割分担、処理単位の日本語コメントを維持する。記法は Python の慣習に合わせる。

## 環境

- Python 3.14、uv、Pyxel
- UTF-8（BOMなし）、インデント4スペース
- `.python-version` と `uv.lock` を Git で管理する。仮想環境は管理しない。

## 命名

| 対象 | 書き方 | 例 |
|---|---|---|
| 変数、引数 | snake_case | `move_speed` |
| 非公開メンバー | 先頭に _ | `self._move_speed` |
| 公開メソッド | 動詞を意識した snake_case | `get_speed()` |
| 非公開メソッド | 先頭に _ | `_update_speed()` |
| クラス | PascalCase | `FlightController` |
| 定数、列挙値 | CONSTANT_CASE | `MAX_SPEED`、`FLYING` |
| ファイル、パッケージ | snake_case / lower_case | `flight_controller.py` |

Unityの `m_` 接頭辞はPythonの慣習である `self._` に変更する。アンダースコアは非公開の意図を示す慣習であり、C# private と同じアクセス制限ではない。

ファイルと主要クラスの役割は対応する名前にする。小さい関連列挙・データクラスは理解しやすさのために同じファイルにまとめてもよい。

## 設計

- 単一責務を意識し、必要な範囲で分割する。
- 変数の読み取りには必要に応じて `@property` を用いる。
- ゲーム状態を変更する専用メソッドを用意する。公開フィールドを無条件に書き換えない。
- 設定値は `config.py` または `@dataclass(frozen=True)` の設定クラスで管理し、調整しやすくする。
- データクラス・Enumは状態や設定を明示するために使う。
- `update()` は毎フレーム必要な処理に限定。初期化は `__init__()`、シーン開始は `on_enter()` へ。
- `draw()` でゲームの状態を更新したり、DB・HTTPアクセスをしない。
- `None` になり得る値は、アクセス前に分岐する。
- 一般的な読みやすさを重視する。理解が難しいワンライナーや過剰なメタプログラミングを避ける。
- 型ヒントは関数の引数・戻り値、重要なメンバー変数を中心に付ける。Pythonの型ヒント自体には自動の実行時検証がない。

## コメント

C# の `/// <summary>` / `param` / `returns` は Python の docstring に置き換える。公開クラス・メソッド・プロパティにその役割を書き、複雑な非公開処理にも記載する。

```python
class ScoreManager:
    """飛行距離から延長日数を計算する。"""

    def __init__(self, distance_per_day: float) -> None:
        # 1日分として扱う距離。0より大きい値を指定する。
        self._distance_per_day = distance_per_day

    def calculate(self, distance: float) -> int:
        """
        延長日数を整数で計算する。

        Args:
            distance: 飛行した距離。

        Returns:
            小数点以下を切り捨てた延長日数。
        """
        return int(distance / self._distance_per_day)
```

- 処理の塊ごとに「何をする」「なぜ必要か」を短く説明する。
- 引数、戻り値は必要に応じて Args / Returns を付ける。boolは True / False の意味を示す。
- 重要な変数・計算式・単位・Pyxel固有関数はコメントする。
- 単純な代入や変数名から明らかな処理に、不必要な長文を繰り返さない。

## テストと出力

新しいゲーム仕様は、可能な限りPyxel非依存のクラスでテストしてから画面につなぐ。READMEには起動・設定・注意点を、docsには仕組みと拡張手順を残す。
