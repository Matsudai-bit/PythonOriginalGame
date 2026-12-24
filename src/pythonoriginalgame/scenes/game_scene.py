"""インゲーム描画・演出・ポーズ。ゲームロジックは GameSession に委譲する。"""

from collections.abc import Callable
import math

import pyxel

from ..config import DELTA_TIME, FLIGHT_SCREEN_Y, PLAYER_SCREEN_X, SCREEN_WIDTH
from ..core.audio.audio_catalog import STAGE_BGM, BgmId, SeId
from ..core.audio.audio_manager import AudioManager
from ..core.draw_utils import draw_centered, draw_gauge, draw_panel
from ..core.effects.effect_manager import EffectId, EffectManager
from ..core.effects.flight_presentation import FlightPresentation, FlightVisualState, BOOST_FRAMES, health_color
from ..core.input_manager import InputFrame
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId
from ..core.scene import Scene
from ..core.settings.settings_manager import SettingsManager
from ..data.game_result import GameResult
from ..data.obstacle_data import InputPattern, ObstacleType
from ..data.stage_data import StageData
from ..gameplay.game_session import GameSession, GameState
from ..gameplay.obstacle.obstacle import ObstacleState
from ..gameplay.timing.timing_pattern import TimingResult
from .pause_menu import PauseMenu
from .settings_scene import SettingsScene

OBSTACLE_SPRITES = {
    ObstacleType.SUPERVISOR_REVIEW: SpriteId.REVIEW,
    ObstacleType.REGULAR_MEETING: SpriteId.MEETING,
    ObstacleType.SPECIFICATION: SpriteId.SPECIFICATION,
    ObstacleType.FEEDBACK: SpriteId.FEEDBACK,
}
OBSTACLE_LABELS = {
    ObstacleType.SUPERVISOR_REVIEW: "上司確認",
    ObstacleType.REGULAR_MEETING: "定例会議",
    ObstacleType.SPECIFICATION: "仕様期限",
    ObstacleType.FEEDBACK: "修正指示",
}


class GameScene(Scene):
    """ゲームセッションの状態から画像・エフェクト・音を制御する。"""

    def __init__(
        self, stage: StageData, resources: ResourceManager, audio: AudioManager,
        settings: SettingsManager, on_result: Callable[[GameResult], None],
        on_back: Callable[[], None],
        *, test_session: GameSession | None = None,
    ) -> None:
        self._session = test_session or GameSession(stage)
        self._test_mode = test_session is not None
        self._resources = resources
        self._audio = audio
        self._settings = settings
        self._on_result = on_result
        self._on_back = on_back
        self._effects = EffectManager()
        self._visual = FlightPresentation()
        self._score_flash = 0
        self._approach_flash = 0
        self._sent_result = False
        self._show_debug = False
        self._animation_frame = 0  # ポーズ中に増やさないため、pyxel.frame_countを使わない。
        self._pause: PauseMenu | None = None
        self._pause_settings: SettingsScene | None = None
        self._feedback_frames = 0
        self._feedback: TimingResult = TimingResult.PENDING

    def on_enter(self) -> None:
        """ステージごとのBGMを再生する。"""
        stage = self._session.stage.data
        bgm = BgmId[stage.bgm] if stage.bgm else STAGE_BGM.get(stage.stage_id, BgmId.STAGE_01)
        self._audio.play_bgm(bgm)

    def _open_pause(self) -> None:
        """ゲームセッションを破棄せずポーズメニューを作成する。"""
        self._audio.play_se(SeId.UI_CANCEL)
        self._pause = PauseMenu(
            self._audio, self._resources, self._resume,
            self._open_settings, self._on_back, exit_label="EDITOR" if self._test_mode else "STAGE SELECT",
        )

    def _resume(self) -> None:
        """ポーズを解除する。同じGameSessionの状態を再開する。"""
        self._pause = None
        self._pause_settings = None

    def _open_settings(self) -> None:
        """ポーズ内から共通設定画面を表示する。"""
        self._pause_settings = SettingsScene(
            self._settings, self._audio, self._resources, self._close_settings
        )

    def _close_settings(self) -> None:
        """設定からポーズに戻る。フライトは依然停止中。"""
        self._pause_settings = None

    def update(self, input_frame: InputFrame) -> None:
        """通常時のみロジック・アニメーション・粒子を更新する。"""
        if self._pause_settings is not None:
            self._pause_settings.update(input_frame)
            return
        if self._pause is not None:
            self._pause.update(input_frame)
            return
        if self._session.result is not None:
            # 結果は確定済み。演出だけ再生し、終了時に一度だけ画面を切り替える。
            self._advance_finish()
            return
        if input_frame.back_pressed:
            self._open_pause()
            return
        if input_frame.debug_pressed:
            self._show_debug = not self._show_debug

        # 更新前後の状態差を使うことで、決定音を毎フレーム再生しない。
        old_state = self._session.state
        old_active = self._session.timing.active
        old_target = self._session.obstacles.current
        old_score = self._session.score
        old_states = tuple(obstacle.state for obstacle in self._session.obstacles.obstacles)
        self._session.update(input_frame, DELTA_TIME)
        self._animation_frame += 1
        self._effects.update()
        self._feedback_frames = max(0, self._feedback_frames - 1)
        self._score_flash = max(0, self._score_flash - 1)
        self._approach_flash = max(0, self._approach_flash - 1)
        if old_state is GameState.READY and self._session.state is GameState.FLYING:
            self._visual.boost()
            self._audio.play_se(SeId.LAUNCH)
            self._effects.play(EffectId.LAUNCH, PLAYER_SCREEN_X - 14, FLIGHT_SCREEN_Y)
        if self._session.score > old_score:
            self._score_flash = 18
            self._audio.play_se(SeId.SCORE_COUNT)

        for before, obstacle in zip(old_states, self._session.obstacles.obstacles):
            if before is obstacle.state:
                continue
            x = self._world_to_screen_x(obstacle.data.distance)
            self._feedback_frames = 35
            if obstacle.state is ObstacleState.DESTROYED:
                # 破壊音1つに成功音・加速感を合成。SEチャンネルでの競合を避ける。
                self._audio.play_se(SeId.OBSTACLE_BREAK)
                self._effects.play(EffectId.OBSTACLE_BREAK, x, FLIGHT_SCREEN_Y)
                self._effects.play(EffectId.ACCELERATION, PLAYER_SCREEN_X, FLIGHT_SCREEN_Y)
                self._visual.boost()
                self._feedback = TimingResult.SUCCESS
            elif obstacle.state is ObstacleState.MISSED:
                self._audio.play_se(SeId.TIMING_FAILURE)
                self._effects.play(EffectId.MISS, x, FLIGHT_SCREEN_Y)
                self._visual.miss()
                self._feedback = TimingResult.FAILURE
        if self._session.timing.active and (not old_active or old_target is not self._session.obstacles.current):
            self._approach_flash = 12
            self._effects.play(EffectId.TIMING_READY, PLAYER_SCREEN_X, self._player_y)
            self._audio.play_se(SeId.TIMING_START)

        if self._session.result is not None:
            self._visual.finish(self._session.result.cleared)
        self._update_visual()

    @property
    def _player_x(self) -> float:
        """表示用納期の中心X。終了演出の移動量を加える。"""
        return PLAYER_SCREEN_X + self._visual.x_offset

    @property
    def _player_y(self) -> float:
        """表示用納期の中心Y。速度とは別の落下表現を加える。"""
        return FLIGHT_SCREEN_Y + self._visual.y_offset

    def _update_visual(self) -> None:
        """速度・演出状態を更新し、ロケット炎や失速煙を後方へ生成する。"""
        self._visual.update(self._session.flight.health_ratio, self._session.state is GameState.FLYING)
        if self._visual.powered or self._visual.smoking:
            if self._visual.powered or self._animation_frame % 3 == 0:
                self._effects.exhaust(self._player_x - 18, self._player_y,
                                      smoke=self._visual.smoking)

    def _advance_finish(self) -> None:
        """実際のゲーム進行を停止したまま、ゴール・墜落演出を進める。"""
        self._animation_frame += 1
        self._effects.update()
        self._update_visual()
        if self._visual.state is FlightVisualState.CRASH and self._visual.finish_frames == 10:
            self._effects.play(EffectId.GAME_OVER, self._player_x, self._player_y)
        if self._visual.finished and not self._sent_result:
            self._sent_result = True
            if self._session.result is not None:
                self._on_result(self._session.result)

    def draw(self) -> None:
        """描画だけを行う。設定・ポーズ中もフライト状態を変更しない。"""
        if self._pause_settings is not None:
            self._pause_settings.draw()
            return
        pyxel.cls(12)
        # 画面揺れの対象はゲーム世界のみ。HUDには座標変化を適用しない。
        pyxel.clip(0, 31, SCREEN_WIDTH, 101)
        pyxel.camera(0, self._visual.shake)
        self._draw_background()
        self._draw_obstacles()
        self._draw_player()
        self._effects.draw()
        self._draw_timing()
        self._draw_player_health()
        pyxel.camera()
        pyxel.clip()
        self._draw_hud()

        if self._show_debug:
            self._draw_debug()
        if self._pause is not None:
            self._pause.draw()

    def _world_to_screen_x(self, distance: float) -> float:
        """ワールド座標と現在の飛行距離との差分から描画座標を計算する。"""
        return PLAYER_SCREEN_X + distance - self._session.flight.distance

    def _draw_background(self) -> None:
        """雲・遠景・近景を異なる速度でスクロールさせる。"""
        distance = self._session.flight.distance
        pyxel.rect(0, 30, SCREEN_WIDTH, 104, 12)
        pyxel.rect(0, 100, SCREEN_WIDTH, 34, 6)
        self._resources.draw_tiled(SpriteId.CLOUDS, distance * 0.17, 35)
        self._resources.draw_tiled(SpriteId.DISTANT_CITY, distance * 0.45, 77)
        self._resources.draw_tiled(SpriteId.NEAR_CITY, distance * 0.85, 90)
        # スピードに応じて速度線の本数を増やす。座標は描画時の決定的な値。
        speed_ratio = self._session.flight.health_ratio
        if self._session.state is GameState.FLYING:
            for index in range(int(12 * speed_ratio) + (10 if self._visual.powered else 0)):
                x = (index * 37 - int(self._animation_frame * (3 + 8 * speed_ratio))) % SCREEN_WIDTH
                y = 39 + index * 7 % 77
                pyxel.line(x, y, x + 5 + speed_ratio * 13, y, 7)

    def _draw_obstacles(self) -> None:
        """障害物タイプごとのスプライトと、未処理/失敗状態を表示する。"""
        for obstacle in self._session.obstacles.obstacles:
            if obstacle.state is ObstacleState.DESTROYED:
                continue
            x = int(self._world_to_screen_x(obstacle.data.distance))
            if x < -30 or x > SCREEN_WIDTH + 30:
                continue
            kind = obstacle.data.obstacle_type
            self._resources.draw_sprite(OBSTACLE_SPRITES[kind], x - 12, FLIGHT_SCREEN_Y - 15)
            if obstacle.state is ObstacleState.MISSED:
                self._resources.draw_sprite(SpriteId.MISS, x - 6, FLIGHT_SCREEN_Y + 6)
            else:
                pyxel.rect(x - 21, FLIGHT_SCREEN_Y - 28, 42, 12, 1)
                self._resources.text(x - 20, FLIGHT_SCREEN_Y - 28, OBSTACLE_LABELS[kind],
                                     7, fallback=kind.value)

    def _draw_player(self) -> None:
        """速度や破壊結果に応じて機体の傾き、噴射、衝撃波を描く。"""
        x, y = self._player_x, self._player_y
        powered = self._visual.powered
        angle = self._visual.angle
        if powered:
            # 噴射は機首と逆方向。残像は後方から本体へ描画する。
            for distance in (12, 7):
                pyxel.rect(x - 18 - distance, y - 3, 17, 6, 9 if distance == 12 else 10)
            length = 22 + (self._animation_frame % 4) * 3
            rear_x = x - 15
            rear_y = y - math.sin(math.radians(angle)) * 15
            tail_y = rear_y - math.sin(math.radians(angle)) * length
            pyxel.tri(rear_x, rear_y - 6, rear_x, rear_y + 6, rear_x - length, tail_y, 9)
            pyxel.tri(rear_x, rear_y - 3, rear_x, rear_y + 3, rear_x - length * 0.7, tail_y, 10)
            pyxel.tri(rear_x, rear_y - 2, rear_x, rear_y + 2, rear_x - length * 0.36, tail_y, 7)
            elapsed = BOOST_FRAMES - self._visual.boost_frames
            if self._visual.boost_frames > 12:
                pyxel.circb(x, y, 9 + elapsed * 1.5, 7 if elapsed < 7 else 10)
            # 機首から前方へ走る突撃線。
            for index in range(3):
                pyxel.line(x + 12, y - 11 + index * 11, x + 29 + index * 3, y - 11 + index * 11, 7)
        elif self._session.state is GameState.FLYING and not self._visual.smoking:
            self._resources.draw_sprite(SpriteId.TRAIL, x - 29, y - 4)

        sprite = SpriteId.DEADLINE_FLARE if powered else SpriteId.DEADLINE
        self._resources.draw_sprite(sprite, x - 18, y - 11, rotate=angle)

    def _draw_player_health(self) -> None:
        """納期直上に速度＝体力のゲージを表示する。最低速度で空になる。"""
        flight = self._session.flight
        health = flight.health_ratio
        if self._session.state is GameState.READY:
            # 発射前はテスト用初速を含む、実際の発射予定速度を表示する。
            width = flight.parameters.maximum_speed - flight.parameters.minimum_speed
            health = (self._session.launch_speed - flight.parameters.minimum_speed) / max(width, 0.001)
        x, y = int(self._player_x) - 22, int(self._player_y) - 22
        color = health_color(health)
        pyxel.rect(x - 1, y - 7, 46, 14, 1)
        pyxel.text(x + 1, y - 6, "HP / SPEED", color)
        draw_gauge(x, y + 1, 44, 6, health, color)
        if color == 8:
            # 赤色の残量は点滅で消さず、枠だけを点滅させて読み取りやすくする。
            pyxel.rectb(x - 1, y, 46, 8, 8 if self._animation_frame // 8 % 2 == 0 else 5)

    def _draw_timing(self) -> None:
        """単押し・長押しには判定円、連打には受付残りの円を表示する。"""
        timing = self._session.timing
        if not timing.active or self._session.result is not None:
            return
        x, y = self._player_x, self._player_y
        if timing.input_pattern is not InputPattern.RAPID_PRESS:
            pyxel.circb(x + 1, y + 1, timing.parameters.target_radius, 1)
            pyxel.circb(x, y, timing.parameters.target_radius, 7)
        valid = timing.in_target or timing.input_pattern is InputPattern.RAPID_PRESS
        pyxel.circb(x, y, timing.radius, 11 if valid else 8)
        if valid:
            pyxel.circb(x, y, timing.radius + 1, 10)
        if self._approach_flash:
            pyxel.circb(x, y, max(3, timing.radius + self._approach_flash), 7)

    def _draw_timing_instruction(self) -> None:
        """入力方式・進行状況に合わせた操作案内と進捗ゲージを表示する。"""
        timing = self._session.timing
        pattern = timing.input_pattern
        progress = timing.progress
        draw_panel(94, 110, 130, 19)
        if pattern is InputPattern.SINGLE_PRESS:
            label = "TAP: SPACE NOW!" if timing.in_target else "TAP: MATCH RINGS"
            color = 11 if timing.in_target else 7
        elif pattern is InputPattern.HOLD:
            ready = progress.held_seconds + 1e-9 >= progress.required_seconds and timing.in_target
            if not progress.started:
                label = "PRESS & HOLD SPACE"
            elif ready:
                label = "RELEASE NOW!"
            else:
                label = "KEEP HOLDING"
            color = 11 if ready else 10
            draw_gauge(100, 122, 118, 5, progress.ratio, color)
        else:
            label = f"MASH SPACE {progress.press_count}/{progress.required_count}"
            color = 10
            draw_gauge(100, 122, 118, 5, progress.ratio, 11)
        pyxel.text(159 - len(label) * 2, 114, label, color)

    def _draw_hud(self) -> None:
        """残り体力とは別に、延長日数・破壊数・ステージ進捗を表示する。"""
        session = self._session
        pyxel.rect(0, 0, SCREEN_WIDTH, 30, 1)
        pyxel.line(0, 30, SCREEN_WIDTH - 1, 30, 5)
        pyxel.text(5, 4, f"DAYS +{session.score:02}", 7 if self._score_flash else 10)
        if self._score_flash:
            pyxel.rectb(2, 2, 51, 10, 10)
        pyxel.text(85, 4, f"BREAK {session.obstacles.destroyed_count}", 7)
        pyxel.text(165, 4, f"SPEED {session.flight.speed:5.1f}", 6)
        pyxel.text(5, 13, f"DIST {int(session.flight.distance)} / {int(session.stage.data.goal_distance)}", 6)
        draw_gauge(5, 22, 246, 5, session.flight.distance / session.stage.data.goal_distance, 11)
        if session.result is not None:
            draw_panel(94, 110, 130, 19)
            label = "STAGE CLEAR!" if session.result.cleared else "SPEED LOST..."
            pyxel.text(159 - len(label) * 2, 116, label, 11 if session.result.cleared else 8)
        elif session.state is GameState.READY:
            draw_panel(80, 109, 96, 18)
            draw_centered(115, "SPACE: LAUNCH", 10)
        elif session.timing.active:
            self._draw_timing_instruction()
        elif self._feedback_frames > 0:
            success = self._feedback is TimingResult.SUCCESS
            draw_panel(94, 110, 130, 19)
            label = "BREAK! SPEED UP" if success else "MISS! SPEED DOWN"
            pyxel.text(159 - len(label) * 2, 116, label, 11 if success else 8)
        pyxel.rect(0, 132, SCREEN_WIDTH, 12, 1)
        draw_centered(135, "TEST - SPACE: ACTION   ESC: PAUSE" if self._test_mode else "SPACE: ACTION   F3: DEBUG   ESC: PAUSE", 7)

    def _draw_debug(self) -> None:
        """F3で検証用データを表示する。"""
        target = self._session.obstacles.current
        remaining = None if target is None else target.data.distance - self._session.flight.distance
        remaining_text = "-" if remaining is None else f"{remaining:.1f}"
        draw_panel(126, 35, 125, 31)
        pyxel.text(129, 39, "DEBUG", 10)
        pyxel.text(129, 48, f"NEXT DIST: {remaining_text}", 7)
        pyxel.text(129, 57, f"RADIUS: {self._session.timing.radius:.1f}", 7)
