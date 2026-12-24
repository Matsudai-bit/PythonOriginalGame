"""実際のPyxel 3.x描画APIを使ったヘッドレスのシーン統合検証。

実行: uv run python tests/smoke_pyxel.py
GUIウィンドウやHTTPサーバーを必要としない。
"""

from concurrent.futures import Future
from pathlib import Path
from tempfile import TemporaryDirectory
import os
from unittest.mock import patch

import pyxel

from pythonoriginalgame.app import App
from pythonoriginalgame.core.input_manager import InputFrame
from pythonoriginalgame.core.settings.settings_repository import SettingsRepository
from pythonoriginalgame.data.stage_repository import StageRepository
from pythonoriginalgame.core.audio.audio_catalog import BGM_DEFINITIONS, SE_DEFINITIONS
from pythonoriginalgame.core.resources.sprite_catalog import SPRITES
from pythonoriginalgame.network.score_service import ScoreFetchResult, ScoreSubmitResult


def completed(value):
    """すでに完了した、テスト用の Future を作成する。"""
    future = Future()
    future.set_result(value)
    return future


def main() -> None:
    """実際の描画APIでタイトル→選択→プレイ→リザルト→タイトルを描画する。"""
    temporary = TemporaryDirectory()
    app = App(SettingsRepository(Path(temporary.name) / 'settings.json'),
              StageRepository(Path(__file__).parent / 'fixtures/stages', Path(temporary.name) / 'draft'))
    original_init = pyxel.init

    def init_headless(*args, **kwargs):
        original_init(*args, **kwargs, headless=True)

    def simulate_loop(update, draw):
        """Pyxelループの代わりに各フレームを決定的に進める。"""
        def frame(input_frame=InputFrame()):
            with patch.object(app._input_manager, "capture", return_value=input_frame):
                update()
            draw()

        def snapshot(name):
            directory = os.environ.get("NOKI_SCREENSHOTS")
            if directory:
                # 実際の描画バッファを画像へ出力する。通常テストでは保存しない。
                pyxel.screenshot(str(Path(directory) / f"{name}.png"), scale=3)

        draw()  # タイトル
        snapshot("title")
        assert app._resources.loaded
        assert app._resources.font is not None
        for definition in SPRITES.values():
            assert 0 <= definition.u and definition.u + definition.width <= pyxel.images[definition.bank].width
            assert 0 <= definition.v and definition.v + definition.height <= pyxel.images[definition.bank].height
        for definition in BGM_DEFINITIONS.values():
            sequences = pyxel.musics[definition.music_index].seqs
            assert len(sequences) >= 3 and all(list(sequences[ch]) for ch in range(3))
        for definition in SE_DEFINITIONS.values():
            assert len(pyxel.sounds[definition.sound_index].notes) > 0

        frame(InputFrame(down_pressed=True))
        frame(InputFrame(action_pressed=True))  # 設定
        assert app._scene_manager._current.__class__.__name__ == "SettingsScene"
        snapshot("settings")
        frame(InputFrame(right_pressed=True))
        assert app._settings.settings.display.screen_scale == 4
        assert app._settings.restart_required
        frame(InputFrame(back_pressed=True))  # タイトル
        frame(InputFrame(action_pressed=True))  # セレクト
        frame()  # ランキング描画
        snapshot("select")
        frame(InputFrame(right_pressed=True))  # 未完成のStage 2
        frame(InputFrame(action_pressed=True))  # 開始されない
        frame(InputFrame(left_pressed=True))
        frame(InputFrame(action_pressed=True))  # ゲーム画面
        frame(InputFrame(action_pressed=True))  # 発射
        for _ in range(30):
            frame()
        game = app._scene_manager._current
        assert game.__class__.__name__ == "GameScene"
        snapshot("game")
        frame(InputFrame(back_pressed=True))
        distance = game._session.flight.distance
        snapshot("pause")
        for _ in range(60):
            frame()
        assert game._session.flight.distance == distance
        frame(InputFrame(down_pressed=True))
        frame(InputFrame(action_pressed=True))
        assert game._pause_settings is not None
        frame(InputFrame(down_pressed=True))
        frame(InputFrame(down_pressed=True))
        frame(InputFrame(left_pressed=True))  # master音量変更
        frame(InputFrame(back_pressed=True))
        assert game._pause is not None and game._pause_settings is None
        assert app._settings.settings.audio.master_volume == 70
        assert abs(pyxel.channels[3].gain - 0.125 * 0.7) < 1e-6
        assert game._session.flight.distance == distance
        frame(InputFrame(back_pressed=True))  # 再開
        assert game._pause is None
        frame()
        assert game._session.flight.distance > distance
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
        assert not app._scene_manager._current._result.cleared
        snapshot("result")
        frame(InputFrame(back_pressed=True))
        assert app._scene_manager._current.__class__.__name__ == "TitleScene"

        # 2周目は判定範囲内でSpaceを入力し、クリア側の描画も検証する。
        frame(InputFrame(action_pressed=True))
        frame(InputFrame(action_pressed=True))
        frame(InputFrame(action_pressed=True))
        for _ in range(1000):
            current = app._scene_manager._current
            if current.__class__.__name__ == "ResultScene":
                assert current._result.cleared
                assert current._result.destroyed_count == 4
                frame()
                snapshot("clear")
                break
            timing = current._session.timing
            valid = timing.active and abs(timing.radius - timing.parameters.target_radius) <= timing.parameters.tolerance
            frame(InputFrame(action_pressed=valid))
        else:
            raise AssertionError("Clear ResultScene was not reached")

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
    temporary.cleanup()
    print("Pyxel headless scene / resources / settings / pause smoke test passed")


if __name__ == "__main__":
    main()
