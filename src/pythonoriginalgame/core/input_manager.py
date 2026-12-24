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
    # エディタ用。ゲーム側の既存InputFrame生成はそのまま動く。
    mouse_x: int = 0
    mouse_y: int = 0
    mouse_pressed: bool = False
    mouse_held: bool = False
    mouse_released: bool = False
    middle_pressed: bool = False
    middle_held: bool = False
    middle_released: bool = False
    mouse_wheel: int = 0
    ctrl: bool = False
    shift: bool = False
    text: str = ""
    enter_pressed: bool = False
    backspace_pressed: bool = False
    delete_pressed: bool = False
    editor_save: bool = False
    editor_undo: bool = False
    editor_redo: bool = False
    editor_duplicate: bool = False
    editor_test: bool = False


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
            mouse_x=pyxel.mouse_x,
            mouse_y=pyxel.mouse_y,
            mouse_pressed=pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT),
            mouse_held=pyxel.btn(pyxel.MOUSE_BUTTON_LEFT),
            mouse_released=pyxel.btnr(pyxel.MOUSE_BUTTON_LEFT),
            middle_pressed=pyxel.btnp(pyxel.MOUSE_BUTTON_MIDDLE),
            middle_held=pyxel.btn(pyxel.MOUSE_BUTTON_MIDDLE),
            middle_released=pyxel.btnr(pyxel.MOUSE_BUTTON_MIDDLE),
            mouse_wheel=pyxel.mouse_wheel,
            ctrl=pyxel.btn(pyxel.KEY_CTRL),
            shift=pyxel.btn(pyxel.KEY_SHIFT),
            text=pyxel.input_text,
            enter_pressed=pyxel.btnp(pyxel.KEY_RETURN),
            backspace_pressed=pyxel.btnp(pyxel.KEY_BACKSPACE, 20, 3),
            delete_pressed=pyxel.btnp(pyxel.KEY_DELETE),
            editor_save=pyxel.btn(pyxel.KEY_CTRL) and pyxel.btnp(pyxel.KEY_S),
            editor_undo=pyxel.btn(pyxel.KEY_CTRL) and pyxel.btnp(pyxel.KEY_Z),
            editor_redo=pyxel.btn(pyxel.KEY_CTRL) and pyxel.btnp(pyxel.KEY_Y),
            editor_duplicate=pyxel.btn(pyxel.KEY_CTRL) and pyxel.btnp(pyxel.KEY_D),
            editor_test=pyxel.btnp(pyxel.KEY_F5),
        )
