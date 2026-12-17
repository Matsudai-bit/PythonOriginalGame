"""Pyxelの初期化と、アプリ全体で共有するサービスを接続する。"""

import pyxel

from .config import FPS, GAME_TITLE, PROJECT_ROOT, RESOURCE_FILE, SCREEN_HEIGHT, SCREEN_WIDTH
from .core.audio.audio_manager import AudioManager
from .core.input_manager import InputManager
from .core.resource_manager import ResourceManager
from .core.scene_manager import SceneManager
from .core.settings.settings_manager import SettingsManager
from .core.settings.settings_repository import SettingsRepository
from .data.game_result import GameResult
from .data.stage_data import StageData
from .network.score_api_client import ScoreApiClient
from .network.score_service import ScoreService
from .scenes.game_scene import GameScene
from .scenes.result_scene import ResultScene
from .scenes.settings_scene import SettingsScene
from .scenes.stage_select_scene import StageSelectScene
from .scenes.title_scene import TitleScene


class App:
    """共有するAudio・Resource・Settingsを生成し、ソフトウェアの各画面へ渡す。"""

    def __init__(self, settings_repository: SettingsRepository | None = None) -> None:
        self._input_manager = InputManager()
        self._scene_manager = SceneManager()
        self._resources = ResourceManager()
        self._audio = AudioManager()
        # テスト用に任意の保存先を注入できる。通常はruntime_data/settings.json。
        repo = settings_repository or SettingsRepository(PROJECT_ROOT / "runtime_data" / "settings.json")
        self._settings = SettingsManager(repo, self._audio)
        self._score_service = ScoreService(ScoreApiClient())

    def run(self) -> None:
        """Pyxelを1回初期化し、設定とリソースを反映してゲームループを開始する。"""
        try:
            display = self._settings.settings.display
            pyxel.init(SCREEN_WIDTH, SCREEN_HEIGHT, title=GAME_TITLE, fps=FPS,
                       quit_key=pyxel.KEY_Q, display_scale=display.screen_scale)
            # 内部解像度は変更せず、整数倍表示。fullscreenは別設定。
            pyxel.integer_scale(True)
            self._resources.load(RESOURCE_FILE)
            self._audio.initialize(resources_loaded=self._resources.loaded)
            self._settings.apply()
            self._scene_manager.start(self._create_title())
            pyxel.run(self.update, self.draw)
        finally:
            self._score_service.close()

    def update(self) -> None:
        """毎フレームの入力・シーン状態を更新する。"""
        input_frame = self._input_manager.capture()
        if input_frame.quit_pressed:
            pyxel.quit()
            return
        self._scene_manager.update(input_frame)

    def draw(self) -> None:
        """現在のシーンを描画する。"""
        self._scene_manager.draw()

    def _create_title(self) -> TitleScene:
        """タイトルからステージ選択・設定へアクセスできる。"""
        return TitleScene(self.show_stage_select, self.show_settings, self._audio, self._resources)

    def show_title(self) -> None:
        """タイトルへの遷移を予約する。"""
        self._scene_manager.request(self._create_title())

    def show_settings(self) -> None:
        """タイトルから設定画面へ遷移する。"""
        self._scene_manager.request(SettingsScene(self._settings, self._audio, self._resources, self.show_title))

    def show_stage_select(self, selected_stage_id: int = 1) -> None:
        """ステージ選択画面へ遷移する。"""
        self._scene_manager.request(StageSelectScene(
            self._score_service, self._audio, self._resources,
            self.show_game, self.show_title, selected_stage_id
        ))

    def show_game(self, stage: StageData) -> None:
        """選択されたステージで新しいGameSessionを作成する。"""
        self._scene_manager.request(GameScene(
            stage, self._resources, self._audio, self._settings,
            self.show_result, lambda: self.show_stage_select(stage.stage_id)
        ))

    def show_result(self, result: GameResult) -> None:
        """リザルト画面へ遷移する。"""
        self._scene_manager.request(ResultScene(
            result, self._score_service, self._audio, self._resources,
            self.show_stage_select, self.show_title
        ))
