"""Pyxel アプリケーション全体の初期化とシーン接続。"""

import pyxel

from .config import FPS, GAME_TITLE, RESOURCE_FILE, SCREEN_HEIGHT, SCREEN_WIDTH
from .core.input_manager import InputManager
from .core.resource_manager import ResourceManager
from .core.scene_manager import SceneManager
from .data.game_result import GameResult
from .data.stage_data import StageData
from .network.score_api_client import ScoreApiClient
from .network.score_service import ScoreService
from .scenes.game_scene import GameScene
from .scenes.result_scene import ResultScene
from .scenes.stage_select_scene import StageSelectScene
from .scenes.title_scene import TitleScene


class App:
    """Pyxel のゲームループに更新と描画のコールバックを設定する。"""

    def __init__(self) -> None:
        self._input_manager = InputManager()
        self._scene_manager = SceneManager()
        self._resources = ResourceManager()
        self._score_service = ScoreService(ScoreApiClient())

    def run(self) -> None:
        """Pyxel を初期化し、ウィンドウ終了までゲームループを実行する。"""
        try:
            # Escape は画面を戻る操作として使うため、終了キーを Q に変更する。
            pyxel.init(SCREEN_WIDTH, SCREEN_HEIGHT, title=GAME_TITLE, fps=FPS, quit_key=pyxel.KEY_Q)
            self._resources.load(RESOURCE_FILE)
            self._scene_manager.start(TitleScene(self.show_stage_select))

            # 関数を「実行」せず、その参照を渡す。Pyxelが毎フレーム呼び出す。
            pyxel.run(self.update, self.draw)
        finally:
            self._score_service.close()

    def update(self) -> None:
        """フレームごとの入力・シーン・ゲーム状態を更新する。"""
        input_frame = self._input_manager.capture()
        if input_frame.quit_pressed:
            pyxel.quit()
            return
        self._scene_manager.update(input_frame)

    def draw(self) -> None:
        """現在のシーンの描画を呼び出す。"""
        self._scene_manager.draw()

    def show_title(self) -> None:
        """タイトル画面への遷移を予約する。"""
        self._scene_manager.request(TitleScene(self.show_stage_select))

    def show_stage_select(self, selected_stage_id: int = 1) -> None:
        """共有する通信サービスを渡し、ステージ選択画面へ遷移する。"""
        self._scene_manager.request(
            StageSelectScene(self._score_service, self.show_game, self.show_title, selected_stage_id)
        )

    def show_game(self, stage: StageData) -> None:
        """選択されたステージで新しい GameSession を開始する。"""
        self._scene_manager.request(
            GameScene(stage, self._resources, self.show_result, lambda: self.show_stage_select(stage.stage_id))
        )

    def show_result(self, result: GameResult) -> None:
        """プレイ結果を受け渡し、リザルト画面を開く。"""
        self._scene_manager.request(
            ResultScene(result, self._score_service, self.show_stage_select, self.show_title)
        )
