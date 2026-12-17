# 画像リファレンス（テクスチャ・スプライト）

## 1. Pyxelのテクスチャとは

PyxelではUnityのTexture2Dに相当するデータをImageとして扱う。Image Bankの中に複数の絵を並べ、表示したい矩形範囲を指定する（スプライトアトラスのような仕組み）。

| 用語 | 説明 |
|---|---|
| Image Bank | 256×256pxの画像領域。既定の0〜2の3枚を利用する |
| Sprite | Image Bankの中の1つの絵。本作では矩形領域をSpriteDefinitionに登録する |
| U,V | Image Bank上の取り出し開始ピクセル座標 |
| X,Y | 画面に描画する先の論理ピクセル座標 |
| Color palette | 色番号と実際のRGBの対応 |
| Color key | 描画時に透過扱いとする色番号 |
| Tilemap | 8×8pxのタイルで構成したマップ。本作では使用せず横ループImageを使用 |

本作の画面は256×144px。画面倍率3倍の場合、ウィンドウのゲーム画像は768×432pxだが、描画座標・スプライトサイズは256×144pxの論理座標で扱う。

## 2. 素材ファイルと読み込み順

素材ファイルは `assets/game.pyxres`。画像・音声などをまとめたPyxel専用の編集可能なリソース形式。

```python
# App.run() の要約
pyxel.init(SCREEN_WIDTH, SCREEN_HEIGHT, ...)
self._resources.load(RESOURCE_FILE)
self._audio.initialize(resources_loaded=self._resources.loaded)
self._settings.apply()
```

`config.py` の `PROJECT_ROOT` を基準に素材パスを解決するため、起動時のカレントディレクトリに依存しにくい。

ResourceManagerの内部で `pyxel.load(str(path))` を使用している。起動時に一括ロードし、描画では毎フレームロードしない。ロード結果は `loaded` で判定できる。素材が存在しない場合は代替の矩形表示とコード定義の音源にフォールバックする。

## 3. Pyxel Editorで画像を編集する

```powershell
uv run --locked pyxel edit assets/game.pyxres
```

1. Image Editorを開く。
2. 編集する画像バンク番号を選択する。
3. 位置とサイズを下の一覧表で確認する。
4. ピクセルを編集する。透明にしたい領域は基本的に色番号0で塗る。
5. 保存する。ゲームを終了・再起動すると変更を反映する。

UV座標・大きさを変えずに絵だけ描き替える場合、Pythonソースの変更は不要。領域を移動または拡張したときは `sprite_catalog.py` も編集する。

### Image Bank 0：キャラクター、障害物、UI

| SpriteId | U | V | W | H | 用途 |
|---|---:|---:|---:|---:|---|
| DEADLINE | 0 | 0 | 36 | 22 | 納期・通常 |
| DEADLINE_FLARE | 36 | 0 | 36 | 22 | 飛行差分 |
| REVIEW | 0 | 24 | 24 | 30 | 上司確認 |
| MEETING | 24 | 24 | 24 | 30 | 定例会議 |
| SPECIFICATION | 48 | 24 | 24 | 30 | 仕様期限 |
| FEEDBACK | 72 | 24 | 24 | 30 | 修正指示 |
| STAGE_1 | 0 | 56 | 24 | 20 | Stage 1 |
| STAGE_2 | 24 | 56 | 24 | 20 | Stage 2 |
| STAGE_3 | 48 | 56 | 24 | 20 | Stage 3 |
| KEY_SPACE | 0 | 80 | 30 | 12 | Space |
| KEY_ARROW | 32 | 80 | 16 | 12 | 矢印 |
| KEY_ESC | 50 | 80 | 20 | 12 | Esc |
| AUDIO | 72 | 80 | 12 | 12 | 音声 |
| SETTINGS | 86 | 80 | 12 | 12 | 歯車 |
| CHECK | 100 | 80 | 12 | 12 | 成功 |
| MISS | 114 | 80 | 12 | 12 | 失敗 |
| BUTTON | 0 | 96 | 100 | 16 | 通常ボタン |
| BUTTON_SELECTED | 100 | 96 | 100 | 16 | 選択中ボタン |
| PARTICLE | 0 | 114 | 6 | 6 | 星・成功 |
| TRAIL | 8 | 114 | 16 | 8 | 残像 |
| LOGO | 0 | 128 | 144 | 26 | タイトル |

BUTTON系は透明色なし（None）。他は色0を透明扱いにする。

### Image Bank 1：横ループする背景

| SpriteId | U | V | W | H |
|---|---:|---:|---:|---:|
| CLOUDS | 0 | 0 | 256 | 32 |
| DISTANT_CITY | 0 | 32 | 256 | 48 |
| NEAR_CITY | 0 | 80 | 256 | 48 |

各背景は色0で透過する。左端と右端をつながるように編集する。

### Image Bank 2：オフィス背景

| SpriteId | U | V | W | H |
|---|---:|---:|---:|---:|
| OFFICE | 0 | 0 | 256 | 144 |

画面全体を覆うため透明色なし。タイトル、セレクト、設定、結果に使用。

## 4. 画像を描画する

### ResourceManagerを使う（本作で推奨）

シーンの `draw()` で呼び出す。

```python
from ..core.resources.sprite_catalog import SpriteId

# draw_sprite(素材ID, 画面上のX, 画面上のY)
self._resources.draw_sprite(SpriteId.DEADLINE, 20, 50)

# 左右反転、倍率、回転
self._resources.draw_sprite(SpriteId.DEADLINE, 70, 50, flip_x=True)
self._resources.draw_sprite(SpriteId.DEADLINE, 120, 50, scale=2.0, rotate=15)
```

指定画像の左上をX,Yに配置する。回転・拡大はPyxelのbltで矩形中心を基準として変形する。Spriteの画像領域とゲーム判定は独立している。画像を大きくしても当たり判定は自動では変化しない。

### Pyxel APIを直接使う

```python
pyxel.blt(
    20, 50,  # 描画先 (x, y)
    0,       # Image Bank 0
    0, 0,    # 取り出し開始 (u, v)
    36, 22,  # (width, height)
    0,       # 透明にする色
)
```

`pyxel.blt(x, y, img, u, v, w, h, colkey=None, rotate=0.0, scale=1.0)`。負の幅は左右反転、負の高さは上下反転。例えば `pyxel.blt(50,50,0,0,0,-36,22,0)`。

### 画面の描画順

`pyxel.cls` で毎フレームクリアし、背景→障害物→納期→粒子→判定円→HUD→ポーズ画面の順に描く。あとから描画したものが前面になる。Z値やSorting Layerを設定するのではなく、描画関数の呼び出し順で前後を制御する。

## 5. PNGファイルなどを読み込む

### A. 既存バンク内へ画像を読み込む

外部画像を使う場合は、例えば16×16の `assets/images/star.png` を自分で作って配置する（同梱素材ではない）。

```python
from pythonoriginalgame.config import PROJECT_ROOT

# Pyxel初期化と game.pyxres の読み込み後に一度だけ行う。
path = PROJECT_ROOT / "assets" / "images" / "star.png"
pyxel.images[0].load(144, 160, str(path), include_colors=False)

# draw() 内で画像を描画する。
pyxel.blt(20, 30, 0, 144, 160, 16, 16, 0)
```

- `include_colors=False`: 現在のパレットに近い色に変換する。
- `include_colors=True`: Pyxelのパレット自体を変更する（既存素材・UIの色も変化するので本作では原則使わない）。
- 読み込む先が既存素材と重なると上書きする。バンク境界にも注意。
- 透明色は描画時にcolkeyで設定する。一般的なRGBAテクスチャのように半透明アルファをそのまま利用する方式ではない。読み込み後の色番号を確認する。

### B. 独立したImageとして読み込む

Image Bankに空きがないときなどは、Pyxel 3.0.8の `Image.from_image` を使ってImageインスタンスを保持できる。

```python
# on_enter() や初期化で一度だけ読み込み、インスタンスを保持
self._star = pyxel.Image.from_image(str(path), include_colors=False)

# draw() で描画。バンク番号の代わりにImageを渡す
pyxel.blt(20, 30, self._star, 0, 0, self._star.width, self._star.height, 0)
```

毎フレームfrom_imageを呼ばない。使用する画像がない場合の処理とファイルパスは自分で追加する。

### C. Pythonコードで直接ドット絵を生成する

```python
# 画像バンク0の空き領域へ4×4pxの例を設定。
# 各文字は色番号（16進表記、a=10）。0は透明色として使う。
pyxel.images[0].set(164, 160, [
    "0a00",
    "aaaa",
    "0aa0",
    "0000",
])
```

初期素材は `tools/build_resources.py` でImageにrect、line、textなどを使って生成している。生成コマンドは全素材を上書きするため、Editorで編集したpyxresを残すなら実行しない。

## 6. 新しいSpriteIdを追加する

1. Image Editorで空き領域に16×16の画像を作る（例：Bank 0、u=144、v=160）。
2. `core/resources/sprite_catalog.py` のSpriteIdに追加。

```python
class SpriteId(Enum):
    # ...既存のID...
    STAR = auto()
```

3. 同ファイルのSPRITES辞書に定義を追加。

```python
    SpriteId.STAR: SpriteDefinition(0, 144, 160, 16, 16, 0),
```

4. シーンで使用。

```python
self._resources.draw_sprite(SpriteId.STAR, 100, 40)
```

IDとUVを集約しているので、複数のシーンで同じ絵を使っていても配置変更は辞書の1箇所のみ。元画像をコードから生成する場合は、生成ツールにも新規素材の描画処理を追加する。

## 7. アニメーションと背景

UnityのAnimatorのような専用アセットは使わず、時間や状態でSpriteIdを切り替える。

```python
frame = (self._animation_frame // 5) % 2
sprite = SpriteId.DEADLINE_FLARE if frame else SpriteId.DEADLINE
self._resources.draw_sprite(sprite, x, y)
```

5フレームごとに切り替え、2コマでループする。GameSceneはポーズでアニメーションフレームを止める。背景は `draw_tiled` で左右を繰り返す。

```python
distance = self._session.flight.distance
self._resources.draw_tiled(SpriteId.CLOUDS, distance * 0.17, 35)
self._resources.draw_tiled(SpriteId.DISTANT_CITY, distance * 0.45, 77)
self._resources.draw_tiled(SpriteId.NEAR_CITY, distance * 0.85, 90)
```

遠いものほどゆっくり移動する。offsetを画像幅で割った余り（%）から描画開始Xを求めるため、端まで行っても継ぎ目なくループする。

タイルマップを追加したい場合はPyxel EditorのTilemapに8×8タイルを配置して `pyxel.bltm(x, y, tilemap_index, u, v, width, height, colkey)` で描画する。u,v,width,heightはピクセル単位。本作では未使用。

## 8. 日本語テキストと色

Pyxelの組み込みの小さいフォントは英数字向き。ResourceManagerは `assets/fonts/ui.bdf` があれば優先し、なければPyxelパッケージ同梱の `umplus_j10r.bdf` を読む。日本語が表示できない環境では英文のfallbackを使う。

```python
self._resources.text(10, 20, "納期延長成功！", 10, fallback="STAGE CLEAR")
self._resources.center_text(10, "設定", 10, fallback="SETTINGS")
```

色は通常の16色のパレット番号を指定する。透明色0はSpriteDefinitionのcolkeyで管理しており、例えばボタン背景のように黒も描きたい素材はNoneにする。UIの色番号と色の意味を変える場合は全画面への影響を確認する。

## 9. よくある問題

| 症状 | 確認事項 |
|---|---|
| 絵が表示されない | ResourceManager.loadの実行、素材ファイルの存在、bank番号・UV・描画順 |
| 別の絵が表示される | sprite_catalogのUV・幅・高さ |
| 背景色まで表示される | colkey・透明にしたい画素の色番号 |
| PNGが違う色になる | Pyxelのパレットへの変換、include_colors |
| 編集が反映されない | Editorで保存したか、ゲーム再起動したか、生成ツールで上書きしていないか |
| 大きさを変えたら画面が崩れる | 論理解像度とウィンドウ倍率を混同していないか |

素材データ・コード・配置一覧は互いに対応している。Editor保存後はgame.pyxresもGitにコミットする。
