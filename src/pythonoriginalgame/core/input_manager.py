"""Pyxel のキー入力を、ゲーム側で扱いやすい入力情報へ変換する。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class InputFrame:
    """1フレーム分の入力。描画ライブラリと独立してテストできる。"""

    action_pressed: bool = False  # Space を押した瞬間
    action_held: bool = False  # Space を押している間
    action_released: bool = False  # Space を離した瞬間
    left_pressed: bool = False
    right_pressed: bool = False
    back_pressed: bool = False
    quit_pressed: bool = False
    debug_pressed: bool = False
    up_pressed: bool = False
    down_pressed: bool = False


class InputManager:
    """入力を毎フレーム1回だけ取得する。"""

    def capture(self) -> InputFrame:
        """キーの押下・保持・解放状態を取得する。

        Returns:
            このフレームの入力情報。
        """
        import pyxel

        # btnp は押した瞬間、btn は押し続け、btnr は離した瞬間。
        return InputFrame(
            action_pressed=pyxel.btnp(pyxel.KEY_SPACE),
            action_held=pyxel.btn(pyxel.KEY_SPACE),
            action_released=pyxel.btnr(pyxel.KEY_SPACE),
            left_pressed=pyxel.btnp(pyxel.KEY_LEFT) or pyxel.btnp(pyxel.KEY_A),
            right_pressed=pyxel.btnp(pyxel.KEY_RIGHT) or pyxel.btnp(pyxel.KEY_D),
            back_pressed=pyxel.btnp(pyxel.KEY_ESCAPE),
            quit_pressed=pyxel.btnp(pyxel.KEY_Q),
            debug_pressed=pyxel.btnp(pyxel.KEY_F3),
            up_pressed=pyxel.btnp(pyxel.KEY_UP) or pyxel.btnp(pyxel.KEY_W),
            down_pressed=pyxel.btnp(pyxel.KEY_DOWN) or pyxel.btnp(pyxel.KEY_S),
        )
