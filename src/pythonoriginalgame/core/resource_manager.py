"""画像バンク・音声バンクと日本語フォントを起動時にロードする。"""

from pathlib import Path

import pyxel

from ..config import PROJECT_ROOT, SCREEN_WIDTH
from .resources.sprite_catalog import SPRITES, SpriteId


class ResourceManager:
    """IDから素材を描画し、個々のシーンにUV座標を持たせない。"""

    def __init__(self) -> None:
        self._loaded = False
        self._font: pyxel.Font | None = None

    @property
    def loaded(self) -> bool:
        """True: pyxres 読み込み済み。False: 代替図形を使用する。"""
        return self._loaded

    @property
    def font(self) -> pyxel.Font | None:
        """日本語フォント。利用できない場合は None。"""
        return self._font

    def load(self, path: Path) -> None:
        """Pyxel初期化後にリソースを1度だけ読み込む。"""
        if path.is_file():
            # pyxres は Image / Tilemap / Sound / Music をまとめたデータ。
            pyxel.load(str(path))
            self._loaded = True

        # 独自のBDFを優先し、未配置ならPyxel同梱の日本語フォントを使用。
        custom = PROJECT_ROOT / "assets" / "fonts" / "ui.bdf"
        bundled = Path(pyxel.__file__).parent / "examples" / "assets" / "umplus_j10r.bdf"
        font_path = custom if custom.is_file() else bundled
        if font_path.is_file():
            self._font = pyxel.Font(str(font_path))

    def draw_sprite(
        self, sprite_id: SpriteId, x: float, y: float, *, flip_x: bool = False,
        scale: float = 1.0, rotate: float = 0.0,
    ) -> None:
        """素材IDを指定し、左上座標(x,y)へ画像を転送する。

        Args:
            sprite_id: SPRITESに登録された素材ID。
            x, y: 画面上の左上座標（論理解像度のピクセル）。
            flip_x: Trueなら左右反転。
            scale: 拡大率。判定座標には影響しない。
            rotate: 回転角度（度）。
        """
        sprite = SPRITES[sprite_id]
        if not self._loaded:
            # ファイル削除時も学習用のゲームロジックを確認できる。
            pyxel.rectb(x, y, sprite.width * scale, sprite.height * scale, 6)
            return
        width = -sprite.width if flip_x else sprite.width
        pyxel.blt(x, y, sprite.bank, sprite.u, sprite.v, width, sprite.height,
                  sprite.colkey, rotate=rotate, scale=scale)

    def draw_tiled(self, sprite_id: SpriteId, offset: float, y: float) -> None:
        """横方向に画像を繰り返し、背景を切れ目なくスクロールする。"""
        if not self._loaded:
            return
        width = SPRITES[sprite_id].width
        start = -(int(offset) % width)
        for x in range(start, SCREEN_WIDTH, width):
            self.draw_sprite(sprite_id, x, y)

    def text(self, x: int, y: int, japanese: str, color: int = 7, *, fallback: str) -> None:
        """日本語フォントを使う。未配置時はASCII文言を表示する。"""
        if self._font is None:
            pyxel.text(x, y, fallback, color)
        else:
            pyxel.text(x, y, japanese, color, self._font)

    def center_text(self, y: int, japanese: str, color: int = 7, *, fallback: str) -> None:
        """フォントの実際の文字幅を測って中央揃えする。"""
        if self._font is None:
            pyxel.text((SCREEN_WIDTH - len(fallback) * pyxel.FONT_WIDTH) // 2, y, fallback, color)
        else:
            x = (SCREEN_WIDTH - self._font.text_width(japanese)) // 2
            pyxel.text(x, y, japanese, color, self._font)
