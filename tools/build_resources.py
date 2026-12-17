"""オリジナルの素材データを再生成する。

実行: uv run --locked python tools/build_resources.py
注意: assets/game.pyxres を上書きする。Editorで編集した素材は事前にバックアップする。
画像・音源の元データを追跡し、同じファイルを再現できるようにしている。
"""

from pathlib import Path
import random

import pyxel

from pythonoriginalgame.core.audio.audio_content import build_audio_banks
from pythonoriginalgame.core.resources.sprite_catalog import SPRITES, SpriteId

OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "game.pyxres"

# 5x7のオリジナルドットロゴ用の字形（1=描画、0=空白）。
LETTERS = {
    "N": ("10001","11001","10101","10011","10001","10001","10001"),
    "O": ("01110","10001","10001","10001","10001","10001","01110"),
    "K": ("10001","10010","10100","11000","10100","10010","10001"),
    "I": ("11111","00100","00100","00100","00100","00100","11111"),
    "E": ("11111","10000","10000","11110","10000","10000","11111"),
    "X": ("10001","10001","01010","00100","01010","10001","10001"),
    "T": ("11111","00100","00100","00100","00100","00100","00100"),
    "D": ("11110","10001","10001","10001","10001","10001","11110"),
    "R": ("11110","10001","10001","11110","10100","10010","10001"),
}


def draw_logo(image: pyxel.Image) -> None:
    """2倍ピクセルのタイトルロゴを描く。"""
    definition = SPRITES[SpriteId.LOGO]
    text = "NOKI EXTENDER"
    for i, char in enumerate(text):
        if char == " ":
            continue
        # 文字を1pxずつずらした影付きにする。
        for y, row in enumerate(LETTERS[char]):
            for x, pixel in enumerate(row):
                if pixel == "1":
                    a = definition.u + i * 11 + x * 2
                    b = definition.v + 3 + y * 2
                    image.rect(a + 1, b + 2, 2, 2, 4)
                    image.rect(a, b, 2, 2, 10 if i < 4 else 7)
    image.rect(definition.u + 1, definition.v + 20, 141, 2, 9)


def paint_sprites(font: pyxel.Font | None) -> None:
    """画像バンク0にキャラ・障害物・UI素材を描く。"""
    image = pyxel.images[0]
    image.cls(0)

    # 納期: 翼付きの締切書類。表情、押印、1フレームの炎の差分。
    for frame in range(2):
        x = frame * 36
        image.tri(x + 1, 7, x + 10, 7, x + 10, 15, 7)
        image.tri(x + 3, 9, x + 9, 11, x + 3, 17, 6)
        image.rect(x + 9, 2, 23, 17, 1)
        image.rect(x + 10, 2, 21, 16, 7)
        image.rect(x + 10, 3, 21, 3, 10)
        image.line(x + 13, 16, x + 27, 16, 13)
        if font:
            image.text(x + 10, 6, "納期", 8, font)
        else:
            image.text(x + 12, 8, "NOKI", 8)
        image.rect(x + 27, 3, 4, 4, 9)
        image.pset(x + 28, 4, 7)
        image.tri(x + 31, 6, x + 35, 10, x + 31, 14, 9 if frame else 10)
        if frame:
            image.line(x + 1, 4, x + 8, 4, 9)
            image.line(x + 2, 19, x + 9, 19, 10)

    # 障害物は見た目で種類を区別。枠、影、上部見出し、固有のピクトグラム。
    for index, color in enumerate((8, 12, 11, 14)):
        x, y = index * 24, 24
        image.rect(x + 3, y + 3, 20, 26, 1)
        image.rect(x + 1, y + 1, 20, 26, 7)
        image.rect(x + 1, y + 1, 20, 7, color)
        image.rect(x + 3, y + 9, 16, 16, 6)
        image.rect(x + 4, y + 10, 14, 14, 7)
        # 紙の下の記号線
        image.line(x + 4, y + 23, x + 17, y + 23, 13)
        if index == 0:  # 上司確認: 赤印・書類
            image.circb(x + 11, y + 16, 6, 8)
            image.line(x + 7, y + 16, x + 10, y + 19, 8)
            image.line(x + 10, y + 19, x + 15, y + 12, 8)
        elif index == 1:  # 定例会議: カレンダー
            image.rect(x + 5, y + 11, 12, 11, 5)
            image.rect(x + 6, y + 14, 10, 7, 7)
            for row in range(2):
                for col in range(3):
                    image.pset(x + 8 + col * 3, y + 16 + row * 3, 12)
        elif index == 2:  # 仕様書: チェックリスト
            for row in range(3):
                image.rect(x + 5, y + 11 + row * 4, 2, 2, 3)
                image.line(x + 9, y + 12 + row * 4, x + 17, y + 12 + row * 4, 5)
        else:  # FB: 吹き出し
            image.rect(x + 5, y + 11, 12, 9, 14)
            image.tri(x + 7, y + 19, x + 10, y + 19, x + 7, y + 22, 14)
            for dot in range(3):
                image.pset(x + 7 + 3 * dot, y + 15, 7)

    # 3ステージを象徴するPC・会議資料・時計。
    for index in range(3):
        x, y = index * 24, 56
        image.rect(x + 2, y + 2, 20, 16, 1)
        image.rectb(x + 2, y + 2, 20, 16, 12 if index == 0 else 13)
        if index == 0:
            image.rect(x + 5, y + 5, 14, 9, 5)
            image.rect(x + 6, y + 6, 12, 7, 3)
            image.line(x + 7, y + 8, x + 15, y + 8, 11)
            image.rect(x + 10, y + 15, 5, 2, 6)
        elif index == 1:
            image.rect(x + 7, y + 5, 11, 11, 7)
            image.line(x + 9, y + 8, x + 15, y + 8, 5)
            image.line(x + 9, y + 11, x + 15, y + 11, 5)
        else:
            image.circ(x + 12, y + 10, 6, 10)
            image.line(x + 12, y + 10, x + 12, y + 6, 1)
            image.line(x + 12, y + 10, x + 16, y + 12, 1)

    # キーキャップ（Space/矢印/Esc）
    for x, w, caption in ((0, 30, "SPACE"), (32, 16, "<>"), (50, 20, "ESC")):
        image.rect(x, 81, w, 11, 5)
        image.rect(x + 1, 80, w - 2, 10, 7)
        image.text(x + (w - len(caption) * 4) // 2, 82, caption, 1)
    # スピーカーと歯車
    image.rect(73, 84, 3, 4, 7)
    image.tri(76, 84, 80, 81, 80, 90, 7)
    image.line(82, 83, 84, 85, 10)
    image.line(84, 85, 82, 88, 10)
    image.circ(91, 86, 4, 6)
    for dx, dy in ((0,-5),(0,5),(-5,0),(5,0)):
        image.rect(90 + dx, 85 + dy, 3, 3, 6)
    image.circ(91, 86, 2, 1)
    # 成功・失敗アイコン
    image.circ(105, 86, 5, 3)
    image.line(102, 86, 104, 88, 11)
    image.line(104, 88, 109, 83, 11)
    image.circ(119, 86, 5, 8)
    image.line(116, 83, 122, 89, 7)
    image.line(122, 83, 116, 89, 7)
    # 通常・選択ボタン。中央に動的なテキストを描くため、文字なし。
    for x, fill, border in ((0, 1, 5), (100, 5, 10)):
        image.rect(x, 96, 100, 16, 1)
        image.rect(x + 1, 97, 98, 13, fill)
        image.rectb(x + 1, 97, 98, 13, border)
        image.line(x + 4, 110, x + 95, 110, 0)
    image.tri(0, 117, 3, 114, 5, 119, 7)
    image.line(8, 117, 23, 117, 10)
    image.line(10, 119, 20, 119, 9)
    image.pset(9, 115, 7)
    draw_logo(image)


def paint_backgrounds() -> None:
    """横ループ可能な3レイヤの街並みと、オフィス背景を作る。"""
    image = pyxel.images[1]
    image.cls(0)
    # 遠景の雲（色0は透過）
    for x, y in ((12, 9), (72, 18), (128, 4), (200, 17)):
        image.rect(x, y + 5, 32, 7, 6)
        for dx, dy, r in ((5, 3, 6), (15, 2, 8), (24, 5, 5)):
            image.circ(x + dx, y + dy, r, 7)
        image.line(x + 3, y + 12, x + 30, y + 12, 6)
    # 各レイヤを繰り返したときに明らかな境界ができないよう最下部を連続させる。
    rng = random.Random(341)
    for base_y, color, step, window, min_h, max_h in (
        (32, 6, 17, 7, 12, 35), (80, 5, 26, 12, 16, 44),
    ):
        bottom = base_y + 47
        for x in range(0, 256, step):
            height = rng.randint(min_h, max_h)
            w = min(step - 2, 256 - x)
            top = bottom - height
            image.rect(x, top, w, height + 1, color)
            image.line(x, top, x + w - 1, top, 13)
            for wy in range(top + 5, bottom - 4, 7):
                for wx in range(x + 3, x + w - 2, 6):
                    image.rect(wx, wy, 2, 3, window)
        image.rect(0, bottom - 2, 256, 3, color)

    # タイトル: 夕方の開発オフィス。窓とデスクを別色で描き分ける。
    room = pyxel.images[2]
    room.cls(1)
    room.rect(0, 0, 256, 81, 5)
    room.rect(8, 8, 240, 65, 1)
    room.rect(11, 11, 234, 59, 12)
    room.rect(11, 42, 234, 28, 6)
    room.circ(203, 31, 13, 10)
    for x in range(14, 243, 15):
        h = rng.randrange(12, 34)
        room.rect(x, 69 - h, 12, h, 5)
        for y in range(72 - h, 65, 6):
            room.rect(x + 3, y, 2, 2, 7)
            room.rect(x + 7, y, 2, 2, 7)
    for x in (8, 85, 161, 245):
        room.rect(x, 8, 4, 65, 1)
    room.rect(0, 77, 256, 7, 13)
    room.rect(0, 84, 256, 60, 1)
    # 床の遠近線。
    for x in range(-64, 320, 32):
        room.line(128 + (x - 128) // 3, 84, x, 143, 5)
    for y in (100, 119, 142):
        room.line(0, y, 255, y, 5)
    # 両端のPC + デスク。中央はタイトルメニュー用の余白。
    for x in (5, 196):
        room.rect(x, 100, 55, 6, 4)
        room.rect(x + 3, 106, 3, 29, 4)
        room.rect(x + 49, 106, 3, 29, 4)
        room.rect(x + 13, 80, 31, 19, 0)
        room.rect(x + 15, 82, 27, 15, 3)
        for row in range(3):
            room.line(x + 17, 85 + row * 3, x + 32 + row * 2, 85 + row * 3, 11)
        room.rect(x + 26, 98, 6, 2, 6)
        room.rect(x + 6, 98, 14, 2, 6)


def main() -> None:
    """Pyxelを初期化し、編集可能な単一リソースへ保存する。"""
    pyxel.init(256, 144, headless=True)
    font_path = Path(pyxel.__file__).parent / "examples" / "assets" / "umplus_j10r.bdf"
    font = pyxel.Font(str(font_path)) if font_path.is_file() else None
    paint_sprites(font)
    paint_backgrounds()
    build_audio_banks()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pyxel.save(str(OUTPUT))
    print(f"Created: {OUTPUT}")
    print("Sound lengths:", [[len(pyxel.sounds[i * 3 + ch].notes) for ch in range(3)] for i in range(8)])


if __name__ == "__main__":
    main()
