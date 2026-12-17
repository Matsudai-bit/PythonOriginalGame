"""実際のPyxel 3.x描画APIを使ったヘッドレスのシーン統合検証。

実行: uv run python tests/smoke_pyxel.py
GUIウィンドウやHTTPサーバーを必要としない。
"""

from concurrent.futures import Future
from unittest.mock import patch

import pyxel

from pythonoriginalgame.app import App
from pythonoriginalgame.core.input_manager import InputFrame
from pythonoriginalgame.network.score_service import ScoreFetchResult, ScoreSubmitResult


def completed(value):
    """すでに完了した、テスト用の Future を作成する。"""
    future = Future()
    future.set_result(value)
    return future


def main() -> None:
    """実際の描画APIでタイトル→選択→プレイ→リザルト→タイトルを描画する。"""
    app = App()
    original_init = pyxel.init

    def init_headless(*args, **kwargs):
        original_init(*args, **kwargs, headless=True)

    def simulate_loop(update, draw):
        """Pyxelループの代わりに各フレームを決定的に進める。"""
        def frame(input_frame=InputFrame()):
            with patch.object(app._input_manager, "capture", return_value=input_frame):
                update()
            draw()

        draw()  # タイトル
        frame(InputFrame(action_pressed=True))  # セレクト
        frame()  # ランキング描画
        frame(InputFrame(right_pressed=True))  # 未完成のStage 2
        frame(InputFrame(action_pressed=True))  # 開始されない
        frame(InputFrame(left_pressed=True))
        frame(InputFrame(action_pressed=True))  # ゲーム画面
        frame(InputFrame(action_pressed=True))  # 発射
        frame(InputFrame(debug_pressed=True))  # F3 のデバッグ表示

        # 何も入力しないとゲームオーバー。実際の描画を毎回通す。
        for _ in range(1000):
            frame()
            if app._scene_manager._current.__class__.__name__ == "ResultScene":
                break
        else:
            raise AssertionError("ResultScene was not reached")

        assert app._scene_manager._current.__class__.__name__ == "ResultScene"
        frame()  # スコア表示
        frame(InputFrame(back_pressed=True))
        assert app._scene_manager._current.__class__.__name__ == "TitleScene"

    # サーバー通信・ゲームループの制御のみをテスト用に置き換える。
    # pyxel.init / draw系関数は実際のネイティブライブラリを実行する。
    with (
        patch("pyxel.init", side_effect=init_headless),
        patch("pyxel.run", side_effect=simulate_loop),
        patch.object(app._score_service, "fetch", return_value=completed(ScoreFetchResult(scores=(36, 12)))),
        patch.object(app._score_service, "submit_result", return_value=completed(
            ScoreSubmitResult(saved=True, ranking=ScoreFetchResult(scores=(36, 12)))
        )),
    ):
        app.run()
    print("Pyxel headless scene smoke test passed")


if __name__ == "__main__":
    main()
