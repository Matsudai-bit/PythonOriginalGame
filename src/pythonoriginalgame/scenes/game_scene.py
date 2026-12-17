"""インゲーム画面。ゲームロジックは GameSession に委譲する。"""

from collections.abc import Callable

import pyxel

from ..config import (
    BACKGROUND_SCROLL_SCALE,
    DELTA_TIME,
    FLIGHT_SCREEN_Y,
    OBSTACLE_HALF_WIDTH,
    PLAYER_SCREEN_X,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from ..core.draw_utils import draw_centered
from ..core.input_manager import InputFrame
from ..core.resource_manager import ResourceManager
from ..core.scene import Scene
from ..data.game_result import GameResult
from ..data.stage_data import StageData
from ..gameplay.game_session import GameSession, GameState
from ..gameplay.obstacle.obstacle import ObstacleState
from ..gameplay.timing.timing_pattern import TimingResult

# 仮リソースのスプライト配置。assets/README.md と対応する。
PLAYER_IMAGE_BANK = 0
PLAYER_SPRITE_U = 0
PLAYER_SPRITE_V = 0
PLAYER_SPRITE_WIDTH = 32
PLAYER_SPRITE_HEIGHT = 16
PLAYER_TRANSPARENT_COLOR = 0


class GameScene(Scene):
    """1プレイ分の GameSession を保持し、入力と描画を担当する。"""

    def __init__(
        self,
        stage: StageData,
        resources: ResourceManager,
        on_result: Callable[[GameResult], None],
        on_back: Callable[[], None],
    ) -> None:
        self._session = GameSession(stage)
        self._resources = resources
        self._on_result = on_result
        self._on_back = on_back
        self._show_debug = False

    def update(self, input_frame: InputFrame) -> None:
        """ゲームロジックを更新し、終了したらリザルトへ遷移する。"""
        if input_frame.back_pressed:
            self._on_back()
            return
        if input_frame.debug_pressed:
            self._show_debug = not self._show_debug

        self._session.update(input_frame, DELTA_TIME)
        if self._session.result is not None:
            self._on_result(self._session.result)

    def draw(self) -> None:
        """背景、障害物、プレイヤー、入力円、HUDの順に描画する。"""
        pyxel.cls(1)
        self._draw_background()
        self._draw_obstacles()
        self._draw_player()
        self._draw_timing()
        self._draw_hud()

        if self._show_debug:
            self._draw_debug()

    def _world_to_screen_x(self, distance: float) -> float:
        """ワールド座標を、納期がほぼ画面固定になる画面座標に変換する。"""
        return PLAYER_SCREEN_X + distance - self._session.flight.distance

    def _draw_background(self) -> None:
        """飛行距離に応じて仮背景をスクロールさせる。"""
        grid_spacing = 32
        offset = int(self._session.flight.distance * BACKGROUND_SCROLL_SCALE) % grid_spacing
        for x in range(-offset, SCREEN_WIDTH, grid_spacing):
            pyxel.line(x, 40, x, SCREEN_HEIGHT - 20, 5)
        pyxel.line(0, FLIGHT_SCREEN_Y + 20, SCREEN_WIDTH, FLIGHT_SCREEN_Y + 20, 5)

    def _draw_obstacles(self) -> None:
        """飛行距離との差を用いてワールド座標の障害物を描画する。"""
        for obstacle in self._session.obstacles.obstacles:
            if obstacle.state is ObstacleState.DESTROYED:
                continue  # 成功した障害物だけが破壊される。
            x = int(self._world_to_screen_x(obstacle.data.distance))
            if x < -30 or x > SCREEN_WIDTH + 30:
                continue
            color = 8 if obstacle.state is ObstacleState.MISSED else 9
            pyxel.rect(x - OBSTACLE_HALF_WIDTH, FLIGHT_SCREEN_Y - 15, OBSTACLE_HALF_WIDTH * 2, 30, color)
            pyxel.rectb(x - OBSTACLE_HALF_WIDTH, FLIGHT_SCREEN_Y - 15, OBSTACLE_HALF_WIDTH * 2, 30, 7)
            pyxel.text(x - 16, FLIGHT_SCREEN_Y - 24, obstacle.data.obstacle_type.value, 7)

    def _draw_player(self) -> None:
        """素材ありならスプライト、未制作なら仮の納期オブジェクトを描画する。"""
        if self._resources.loaded:
            pyxel.blt(
                PLAYER_SCREEN_X - PLAYER_SPRITE_WIDTH // 2,
                FLIGHT_SCREEN_Y - PLAYER_SPRITE_HEIGHT // 2,
                PLAYER_IMAGE_BANK,
                PLAYER_SPRITE_U,
                PLAYER_SPRITE_V,
                PLAYER_SPRITE_WIDTH,
                PLAYER_SPRITE_HEIGHT,
                PLAYER_TRANSPARENT_COLOR,
            )
        else:
            # 組み込みフォントは日本語非対応のため、素材完成までは NOKI で代用。
            pyxel.rect(PLAYER_SCREEN_X - 16, FLIGHT_SCREEN_Y - 8, 32, 16, 10)
            pyxel.text(PLAYER_SCREEN_X - 8, FLIGHT_SCREEN_Y - 3, "NOKI", 0)

    def _draw_timing(self) -> None:
        """動く円と固定の目標円を描画し、入力可能範囲を色でも伝える。"""
        timing = self._session.timing
        if not timing.active:
            return

        params = timing.parameters
        valid = abs(timing.radius - params.target_radius) <= params.tolerance
        # 目標円を先に描画。大きい円が縮小して重なった瞬間を狙う。
        pyxel.circb(PLAYER_SCREEN_X, FLIGHT_SCREEN_Y, params.target_radius, 7)
        pyxel.circb(PLAYER_SCREEN_X, FLIGHT_SCREEN_Y, timing.radius, 11 if valid else 8)
        draw_centered(108, "SPACE NOW!" if valid else "MATCH THE RINGS", 11 if valid else 7)

    def _draw_hud(self) -> None:
        """速度・距離・延長日数を画面上部に描画する。"""
        session = self._session
        pyxel.rect(0, 0, SCREEN_WIDTH, 34, 0)
        pyxel.text(5, 4, f"SPEED {session.flight.speed:5.1f}", 7)
        pyxel.text(5, 14, f"DAYS +{session.score}", 10)
        pyxel.text(149, 4, f"BREAK {session.obstacles.destroyed_count}", 7)
        pyxel.text(149, 14, f"DIST {int(session.flight.distance)}", 7)

        # 進行度バー。バーの長さは現在距離 / ゴール距離の比率から計算する。
        progress = min(1.0, session.flight.distance / session.stage.data.goal_distance)
        pyxel.rect(5, 25, 246, 4, 5)
        pyxel.rect(5, 25, int(246 * progress), 4, 11)

        if session.state is GameState.READY:
            draw_centered(108, "SPACE: LAUNCH", 10)
        elif not session.timing.active:
            if session.last_timing_result is TimingResult.SUCCESS:
                draw_centered(108, "BREAK! SPEED UP", 11)
            elif session.last_timing_result is TimingResult.FAILURE:
                draw_centered(108, "MISS", 8)
        draw_centered(132, "SPACE: ACTION   F3: DEBUG   ESC: BACK", 6)

    def _draw_debug(self) -> None:
        """F3で切替可能な、ゲーム数値検証用の情報。"""
        target = self._session.obstacles.current
        remaining = None if target is None else target.data.distance - self._session.flight.distance
        remaining_text = "-" if remaining is None else f"{remaining:.1f}"
        pyxel.rect(123, 40, 128, 34, 0)
        pyxel.text(126, 43, "DEBUG", 10)
        pyxel.text(126, 53, f"NEXT DIST: {remaining_text}", 7)
        pyxel.text(126, 63, f"RADIUS: {self._session.timing.radius:.1f}", 7)
