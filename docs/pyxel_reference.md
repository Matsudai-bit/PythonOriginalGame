# 使用技術リファレンス

Pyxel が管理するループ・入力・画像バンクを理解できれば、ゲーム処理は Unity や C++ の開発経験と共通する部分が多い。以下はこの基盤で実際に使用した機能と今後使う機能を分けて記述する。

## 1. Pyxel 起動と更新

```python
pyxel.init(256, 144, title="NokiExtender", fps=60, quit_key=pyxel.KEY_NONE)
pyxel.run(self.update, self.draw)
```

- `init` はゲームの論理解像度、ウィンドウ名、FPSを設定する。
- `run(update, draw)` に関数の参照を渡すと、Pyxelが更新と描画を呼ぶ。括弧を付けた `self.update()` はその場で実行してしまうため渡さない。
- C++での `while (running)` や Unityの `Update()` に相当するループを自前で作る必要がない。
- 本作は固定60FPSを想定し、1フレームを `1 / FPS` 秒とする。処理落ち時の実時間補正は行わない。授業課題向けの決定的な簡易実装。
- `quit_key=KEY_NONE` でPyxel標準の終了キーを無効にし、App側でQを扱う。エディタの未保存確認や文字入力を妨げない。Escは戻り操作。

## 2. 入力

| 関数 | 内容 | Unity Input System との概念上の対応 |
|---|---|---|
| `pyxel.btnp(KEY_SPACE)` | 押した瞬間のみTrue | WasPressedThisFrame |
| `pyxel.btn(KEY_SPACE)` | 押している間True | IsPressed |
| `pyxel.btnr(KEY_SPACE)` | 離した瞬間のみTrue | WasReleasedThisFrame |

InputManager が毎フレーム一度だけ入力を取得し、InputFrame という読み取り専用データへ変換する。これにより、ゲーム側は Pyxel を起動しなくても入力を模擬してテストできる。

## 3. 描画

Pyxelの画面左上が (0, 0)、右がX正、下がY正。座標は論理ピクセル単位。Unityのワールド座標系と区別する。

| 関数 | 使用目的 |
|---|---|
| `pyxel.cls(color)` | 背景のクリア（毎フレーム） |
| `pyxel.rect(x, y, w, h, col)` | HUD、背景、パーティクル |
| `pyxel.rectb(x, y, w, h, col)` | 枠線 |
| `pyxel.line(x1, y1, x2, y2, col)` | 背景グリッド |
| `pyxel.circb(x, y, r, col)` | タイミング入力の円（輪郭） |
| `pyxel.text(x, y, text, col)` | 組み込みフォントのUIテキスト |
| `pyxel.load(filename)` | Pyxel Editor で作ったリソースの読み込み |
| `pyxel.blt(x, y, img, u, v, w, h, colkey)` | 画像バンク内の矩形を画面に転送 |

colorはRGB値ではなく、Pyxelのカラーパレットの番号。描画で使用する基本色の番号は場面ごとに書き、速度などゲームに影響する数値とは分けている。

### 座標変換と背景スクロール

```python
screen_x = PLAYER_SCREEN_X + obstacle_distance - flight_distance
```

障害物距離と飛行距離はワールド空間の値であり、画面のピクセルそのものではない。この基盤では1距離単位を1pxとして画面へ写している。プレイヤーの画面上のX座標を固定し、相対位置を変えると、飛んでいるように見える。

背景の画像は `start = -(int(offset) % width)` で描画開始位置を求め、横に繰り返す。% は余りを求める演算子。背景の移動を小さくすると視差効果を表現できる。

### 素材・音声・画面制御の機能

- `pyxel.bltm`：Pyxel Editor のタイルマップを表示する（第10回）。本作では未使用。
- `pyxel.frame_count`：アニメーションのコマ番号や、見た目だけの点滅などに使用できる。本作ではポーズ中に止めるため独自のフレーム変数を使用。
- `pyxel.play`：音源再生。AudioManager内でSoundの列をチャンネル単位に再生する。playmはMusic全体の直接再生APIだが、本作ではSEとの分離のためplayを使用。
- `pyxel.text(..., font=...)`：日本語表示に使うフォントを指定する。BDF フォントを用意し、実際に対象文字を含むか確認する。同梱BDFをResourceManagerで読み込み、日本語ラベルを表示する。

- `pyxel.fullscreen`：フルスクリーン切替。倍率は `pyxel.init(display_scale=...)` で次回起動時に反映。
- `pyxel.channels[ch].gain`：音量をチャンネル単位で設定する。

詳細：[画像の取り扱い](resource_reference.md) / [サウンドの取り扱い](audio_reference.md) / [設定画面](settings_reference.md)。

## 4. Python固有の書き方

### self と __init__

`__init__` はインスタンスの初期化メソッド。C#コンストラクタに近い。自分自身を表す引数 `self` はインスタンスメソッドの先頭に書く（呼び出し時の指定は不要）。

### @dataclass(frozen=True)

C#の設定用structや読み取り専用データ型に近い。型ヒント付きフィールドから初期化処理を自動生成する。frozen=True は生成後の通常の代入を禁止する。StageData / GameResult は設定・結果を誤って書き換えないためのデータクラス。

### Enum と auto()

文字列を直接比較する代わりに、状態の候補を列挙する。例えば `GameState.FLYING` を使うことで誤字による状態比較の失敗を防ぐ。auto() は内部値を自動付与する。

### ABC / @abstractmethod

C# の abstract class / abstract method に近い。未実装の抽象メソッドを持つクラスはインスタンス化できない。Scene と TimingPattern で共通の処理契約を定義している。

### @property と Type Hints

プロパティはメソッドをフィールドのように参照できる。getterだけを定義すれば、外部からそのプロパティへの通常の代入ができない。
`StageData | None` は、値が存在しない可能性のある型。使用前に None を確認する。

### Callable / コンポジション

`Callable[[StageData], None]` は「StageData を1つ受け取り戻り値なしの関数」を表す。C#の Action に近い。Appが各シーンへ遷移用関数を渡すことで、画面間の直接依存を避けている。GameSession も必要なクラスをメンバーとして組み合わせ、Stateや速度などを独立管理する。

### Future と ThreadPoolExecutor

HTTPの完了までメインスレッドで待つと、Pyxelの入力や描画が止まる。ScoreService は `executor.submit()` で別のスレッドに処理を渡し、Future（将来の結果）を返す。シーンは `done()` を確認してから `result()` を呼ぶ。ワーカーからPyxelの描画関数を呼び出さない。

## 5. バックエンド技術

### FastAPI / Pydantic

`@api.get(...)` と `@api.post(...)` はHTTPメソッドとURLを関数へ紐付けるデコレータ。Pydanticの `BaseModel` と `Field` でJSONの必須項目・型・値範囲を検証する。`response_model` は返却形式を定義する。`lifespan` ではサーバー起動時にテーブルを作る。

### SQLite

1ファイルにデータを保存できるDB。接続はリクエストごとに作り、`with connection:` で成功時commit、失敗時rollbackする。Connection のコンテキストマネージャは接続を閉じないので `contextlib.closing` と組み合わせている。SQLの `?` はパラメータのプレースホルダーであり、入力値をSQL文字列に連結しない。

### urllib.request

Pythonの標準ライブラリでHTTP通信を実施する。`Request` を生成し `urlopen` で送受信。`json.dumps` で辞書をJSONへ変換し、`json.loads` で応答ボディから辞書を復元する。timeoutを設定して、サーバー未起動から復帰できるようにする。

## 6. uv とモジュール実行

`pyproject.toml` はパッケージ名・依存関係・実行エントリを記述し、`uv.lock` は解決済みバージョンを管理する。uv sync --locked で再現可能にする。`src/pythonoriginalgame/__init__.py` はパッケージを表し、`__main__.py` が `python -m pythonoriginalgame` 実行時の起点になる。

相対 import（例 `from ..config import FPS`）は現在のパッケージから1階層上のモジュールを参照する。各ファイルを直接起動せず、READMEのコマンドで実行する。
