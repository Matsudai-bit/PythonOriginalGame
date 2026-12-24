"""画面サイズ・飛行・判定など、調整対象になるパラメータをまとめる。"""

from dataclasses import dataclass
from pathlib import Path

# --- ゲーム全体の設定 ---
GAME_TITLE = "NokiExtender"
SCREEN_WIDTH = 256
SCREEN_HEIGHT = 144
FPS = 60
DELTA_TIME = 1.0 / FPS

# --- ギミック個別設定（旧JSONにも適用） ---
DEFAULT_HOLD_SECONDS = 0.2
DEFAULT_RAPID_COUNT = 4
DEFAULT_MISS_PENALTY = 20.0
MIN_HOLD_SECONDS = 0.05
MAX_HOLD_SECONDS = 10.0
MAX_RAPID_COUNT = 120

# --- 描画・カメラ ---
PLAYER_SCREEN_X = 45
FLIGHT_SCREEN_Y = 80
OBSTACLE_HALF_WIDTH = 9
BACKGROUND_SCROLL_SCALE = 0.4

# --- 通信・リソース ---
API_BASE_URL = "http://127.0.0.1:8000"
API_TIMEOUT_SECONDS = 1.0
SCORE_LIST_LIMIT = 10
# カレントディレクトリではなく、このファイルの場所を基準にする。
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESOURCE_FILE = PROJECT_ROOT / "assets" / "game.pyxres"


@dataclass(frozen=True)
class FlightParameters:
    """飛行速度の設定。単位は距離/秒、加減速は距離/秒²。"""

    initial_speed: float = 100.0  # 発射速度
    deceleration: float = 24.0  # 1秒で失う速度
    minimum_speed: float = 8.0  # これ未満ならゲームオーバー
    maximum_speed: float = 180.0  # 加速の上限
    boost_speed: float = 70.0  # 障害物破壊時の速度加算量
    distance_per_day: float = 20.0  # 延長1日あたりの飛行距離


@dataclass(frozen=True)
class TimingParameters:
    """単押し・長押しの判定設定。円の半径と障害物までの距離を定義する。"""

    approach_distance: float = 100.0
    min_radius: float = 5.0
    max_radius: float = 35.0
    target_radius: float = 13.0
    tolerance: float = 3.5


FLIGHT = FlightParameters()
TIMING = TimingParameters()
