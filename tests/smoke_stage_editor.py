"""実Pyxel描画でステージエディタの主要操作・テスト復帰を確認する。

実行: uv run --locked python tests/smoke_stage_editor.py
本番のassets/stagesは書き換えない。一時ディレクトリを注入する。
"""

from concurrent.futures import Future
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pyxel

from pythonoriginalgame.app import App
from pythonoriginalgame.core.input_manager import InputFrame
from pythonoriginalgame.core.settings.settings_repository import SettingsRepository
from pythonoriginalgame.data.obstacle_data import InputPattern
from pythonoriginalgame.editor.test_play import AutoInputDriver
from pythonoriginalgame.data.stage_repository import StageRepository
from pythonoriginalgame.network.score_service import ScoreFetchResult
from pythonoriginalgame.scenes.stage_editor_scene import StageEditorScene


def main() -> None:
    """GUIを描画しつつ、タイトル→編集→テスト→公開→本編一覧を検証する。"""
    with TemporaryDirectory() as directory:
        root = Path(directory)
        shutil.copytree(Path(__file__).parent / "fixtures/stages", root / "public")
        # Stage 2だけ最新版の入力練習用データを一時ディレクトリへ複製。
        shutil.copy(Path(__file__).resolve().parents[1] / "assets/stages/stage_02.json", root / "public/stage_02.json")
        repo = StageRepository(root / "public", root / "draft")
        app = App(SettingsRepository(root / "settings.json"), repo)
        original_init = pyxel.init

        def init_headless(*args, **kwargs):
            """GUIデバイスの代わりに実ヘッドレス描画を使う。"""
            original_init(*args, **kwargs, headless=True)

        def simulate_loop(update, draw):
            """フレーム単位のマウス・キー入力でシーンを操作する。"""
            def frame(input_frame=InputFrame()):
                """1フレームの操作と描画。"""
                with patch.object(app._input_manager, "capture", return_value=input_frame):
                    update()
                draw()

            def click(x, y):
                """マウスボタン押下・解放を2フレームで模擬する。"""
                frame(InputFrame(mouse_x=x, mouse_y=y, mouse_pressed=True, mouse_held=True))
                frame(InputFrame(mouse_x=x, mouse_y=y, mouse_released=True))

            def save_image(name):
                """任意のパスへ実際の描画結果を保存する。"""
                folder = os.environ.get("NOKI_EDITOR_SCREENSHOTS")
                if folder:
                    pyxel.screenshot(str(Path(folder) / (name + ".png")), scale=2)

            frame(InputFrame(down_pressed=True))
            frame(InputFrame(down_pressed=True))
            frame(InputFrame(action_pressed=True))
            editor = app._scene_manager._current
            assert isinstance(editor, StageEditorScene)
            assert (pyxel.width, pyxel.height) == (512, 288)
            doc = editor.document
            assert doc is not None and len(doc.stage.obstacles) == 4
            save_image("editor_stage")

            # マーカーをドラッグして移動。10刻みにスナップする。
            first = doc.stage.obstacles[0]
            x = editor._screen_x(first.distance)
            frame(InputFrame(mouse_x=x, mouse_y=200, mouse_pressed=True, mouse_held=True))
            frame(InputFrame(mouse_x=x + 8, mouse_y=200, mouse_held=True))
            frame(InputFrame(mouse_x=x + 8, mouse_y=200, mouse_released=True))
            assert doc.selected[0].distance == 150
            click(190, 13)  # Undo
            assert doc.stage.obstacles[0].distance == 130
            click(230, 13)  # Redo
            assert doc.stage.obstacles[0].distance == 150

            # InspectorのBoost欄: 直接入力とEnterで編集。
            click(462, 116)
            frame(InputFrame(text="80"))
            frame(InputFrame(enter_pressed=True))
            assert doc.selected[0].boost_speed == 80
            save_image("editor_gimmick")

            # GUIで入力方式を変更。HOLD・RAPIDの切替とUndoを確認する。
            click(428, 81)
            assert doc.selected[0].input_pattern is InputPattern.HOLD
            click(477, 81)
            assert doc.selected[0].input_pattern is InputPattern.RAPID_PRESS
            click(382, 81)
            assert doc.selected[0].input_pattern is InputPattern.SINGLE_PRESS

            # タイムライン拡大後、つまみを掴んだ位置を維持してドラッグ。
            click(201, 175)
            left, width, _ = editor._scroll_thumb()
            grab = int(left + width / 3)
            initial = editor._offset
            frame(InputFrame(mouse_x=grab, mouse_y=268, mouse_pressed=True, mouse_held=True))
            assert abs(editor._offset - initial) < 0.01
            frame(InputFrame(mouse_x=grab + 25, mouse_y=268, mouse_held=True))
            frame(InputFrame(mouse_x=grab + 25, mouse_y=268, mouse_released=True))
            assert editor._offset > initial
            # 中ボタンドラッグで左へ戻す。
            old_offset = editor._offset
            frame(InputFrame(mouse_x=150, mouse_y=205, middle_pressed=True, middle_held=True))
            frame(InputFrame(mouse_x=190, mouse_y=205, middle_held=True))
            frame(InputFrame(mouse_x=190, mouse_y=205, middle_released=True))
            assert editor._offset < old_offset
            # 黄色のプレイヘッドを目盛上でドラッグする。
            frame(InputFrame(mouse_x=100, mouse_y=186, mouse_pressed=True, mouse_held=True))
            cursor = editor._cursor
            frame(InputFrame(mouse_x=150, mouse_y=186, mouse_held=True))
            frame(InputFrame(mouse_x=150, mouse_y=186, mouse_released=True))
            assert editor._cursor > cursor
            click(231, 175)  # FITに戻す。

            # 一覧の作業下書きだけを保存。公開版は旧データ。
            click(100, 13)
            assert repo.load(1).obstacles[0].distance == 150
            assert repo.game_stages()[0].obstacles[0].distance == 130

            # GUIでレーン名をドラッグし、タイムラインへ直接追加する。
            frame(InputFrame(mouse_x=32, mouse_y=252, mouse_pressed=True, mouse_held=True))
            frame(InputFrame(mouse_x=editor._screen_x(690), mouse_y=252, mouse_held=True))
            frame(InputFrame(mouse_x=editor._screen_x(690), mouse_y=252, mouse_released=True))
            assert len(doc.stage.obstacles) == 5
            assert doc.selected[0].distance == 690
            click(94, 175)  # 複製で意図的に区間重複を作る。
            assert doc.issues()
            save_image("editor_validation")
            click(190, 13)  # Undo
            assert not doc.issues()

            # 単体テストは本編シーンへ遷移。選択は先頭に戻す。
            click(editor._screen_x(150), 200)
            click(345, 13)
            assert app._scene_manager._current.__class__.__name__ == "GameScene"
            assert (pyxel.width, pyxel.height) == (256, 144)
            frame(InputFrame(action_pressed=True))
            for _ in range(1200):
                game = app._scene_manager._current
                if game is editor:
                    break
                timing = game._session.timing
                hit = timing.active and abs(timing.radius - timing.parameters.target_radius) <= timing.parameters.tolerance
                frame(InputFrame(action_pressed=hit))
            else:
                raise AssertionError("Gimmick test did not return")
            assert editor.document is doc and "SUCCESS" in editor._status
            assert doc.dirty and (pyxel.width, pyxel.height) == (512, 288)

            # Full Test中断、ポーズメニューから安全に戻る。
            click(287, 13)
            frame(InputFrame(action_pressed=True))
            frame(InputFrame(back_pressed=True))
            frame(InputFrame(down_pressed=True))
            frame(InputFrame(down_pressed=True))
            frame(InputFrame(action_pressed=True))
            assert app._scene_manager._current is editor
            assert editor.document is doc

            # Full Testをクリアし、結果登録ではなく同じエディタへ復帰する。
            click(287, 13)
            frame(InputFrame(action_pressed=True))
            for _ in range(1800):
                game = app._scene_manager._current
                if game is editor:
                    break
                timing = game._session.timing
                hit = timing.active and abs(timing.radius - timing.parameters.target_radius) <= timing.parameters.tolerance
                frame(InputFrame(action_pressed=hit))
            else:
                raise AssertionError("Full test did not return")
            assert "Test CLEAR" in editor._status
            assert editor.document is doc and doc.dirty

            # 評価結果の表示と公開の確認ダイアログ。
            click(406, 13)
            for _ in range(70):
                frame()
                if editor._simulation and editor._simulation.done:
                    break
            assert editor._simulation and editor._simulation.done
            save_image("editor_simulation")
            click(144, 13)
            save_image("editor_publish")
            click(175, 172)
            assert repo.game_stages()[0].obstacles[0].distance == 150
            assert len(repo.game_stages()[0].obstacles) == 5
            assert not doc.dirty
            assert editor._document is doc

            # 未公開Stage 2の3種類の判定と、飛行演出の描画を実Pyxelで通す。
            click(50, 67)
            assert editor.document.stage.stage_id == 2
            click(287, 13)
            game = app._scene_manager._current
            frame(InputFrame(action_pressed=True))
            driver = AutoInputDriver()
            seen = set()
            for _ in range(1800):
                if app._scene_manager._current is editor:
                    break
                pattern = game._session.timing.input_pattern
                if pattern is not None and pattern not in seen:
                    save_image("flight_" + pattern.name.lower())
                    seen.add(pattern)
                frame(driver.capture(game._session))
            else:
                raise AssertionError("Mixed pattern full test did not return")
            assert seen == set(InputPattern) and "Test CLEAR" in editor._status

            # Newは別ID。未保存状態でBackすると確認が表示される。
            click(24, 13)
            new = editor.document
            assert new.stage.stage_id == 4 and new.dirty
            click(484, 13)
            assert editor._dialog is not None
            click(335, 172)  # Cancel
            assert app._scene_manager._current is editor and editor.document is new
            click(484, 13)
            click(254, 172)  # Discard
            assert app._scene_manager._current.__class__.__name__ == "TitleScene"
            assert (pyxel.width, pyxel.height) == (256, 144)
            frame(InputFrame(action_pressed=True))
            assert app._scene_manager._current._selected.obstacles[0].distance == 150

        future = Future()
        future.set_result(ScoreFetchResult(scores=()))
        with (
            patch("pyxel.init", side_effect=init_headless),
            patch("pyxel.run", side_effect=simulate_loop),
            patch.object(app._score_service, "fetch", return_value=future),
            patch.object(app._score_service, "submit_result", side_effect=AssertionError("Editor test submitted score")),
        ):
            app.run()
    print("Stage editor GUI / JSON / test-play smoke test passed")


if __name__ == "__main__":
    main()
