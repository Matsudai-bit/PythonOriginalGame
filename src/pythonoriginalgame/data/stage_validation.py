"""ステージの構造と入力受付区間を検証する。エディタ・本編で共用。"""

from dataclasses import dataclass
import math

from ..config import MAX_HOLD_SECONDS, MAX_RAPID_COUNT, MIN_HOLD_SECONDS, TIMING, FlightParameters, TimingParameters
from .obstacle_data import InputPattern
from .stage_data import StageData
from .stage_json import MAX_GIMMICKS, MAX_STAGE_ID, STAGE_BGMS

MAX_DISTANCE = 100_000.0
MAX_SPEED = 2_000.0
MIN_DISTANCE_PER_DAY = 0.1
MAX_RADIUS = 50.0


@dataclass(frozen=True)
class ValidationIssue:
    """問題の理由と、対象ギミック（空ならステージ全体）。"""

    message: str
    gimmick_id: str = ""


def validate_stage(stage: StageData, timing: TimingParameters = TIMING,
                   flight: FlightParameters | None = None) -> tuple[ValidationIssue, ...]:
    """実行可能な値・配置かを検証し、すべてのエラーを返す。

    playableフラグの有無に関係なく、制作途中のステージにも使用できる。
    """
    errors: list[ValidationIssue] = []
    params = flight or stage.flight

    def check(condition: bool, message: str, identifier: str = "") -> None:
        """条件を満たさない場合に問題を追加する。"""
        if not condition:
            errors.append(ValidationIssue(message, identifier))

    def bounded(value: float, lower: float, upper: float) -> bool:
        """有限の範囲内にある数値かどうか返す。"""
        return math.isfinite(value) and lower <= value <= upper

    check(1 <= stage.stage_id <= MAX_STAGE_ID, "Stage ID is out of range")
    check(bool(stage.name.strip()) and len(stage.name) <= 40, "Stage name: 1-40 characters")
    check(bounded(stage.goal_distance, 1, MAX_DISTANCE), "Goal: 1..100000")
    check(not stage.bgm or stage.bgm in STAGE_BGMS, "Invalid BGM")
    check(len(stage.obstacles) <= MAX_GIMMICKS, "Too many gimmicks")
    check(bounded(params.minimum_speed, 0.1, MAX_SPEED) and
          bounded(params.initial_speed, params.minimum_speed, MAX_SPEED) and
          bounded(params.maximum_speed, params.initial_speed, MAX_SPEED),
          "Speed: 0.1 <= min <= initial <= max <= 2000")
    check(bounded(params.deceleration, 0, MAX_SPEED), "Deceleration: 0..2000")
    check(bounded(params.distance_per_day, MIN_DISTANCE_PER_DAY, MAX_DISTANCE), "Distance/day: 0.1..100000")
    check(bounded(params.boost_speed, 0, MAX_SPEED), "Default boost: 0..2000")

    last_distance = 0.0
    ids = set()
    for obstacle in sorted(stage.obstacles, key=lambda item: item.distance):
        identifier = obstacle.gimmick_id
        label = f"{identifier or obstacle.obstacle_type.value}"
        t = obstacle.timing or timing
        check(not identifier or identifier not in ids, f"{label}: duplicate ID", identifier)
        ids.add(identifier)
        check(math.isfinite(obstacle.distance) and 0 < obstacle.distance < stage.goal_distance,
              f"{label}: must be between start and goal", identifier)
        check(bounded(t.approach_distance, 1, MAX_DISTANCE), f"{label}: invalid approach distance", identifier)
        check(obstacle.distance - last_distance >= t.approach_distance,
              f"{label}: timing range overlaps previous/start", identifier)
        check(bounded(t.min_radius, 1, MAX_RADIUS) and t.min_radius < t.target_radius < t.max_radius
              and bounded(t.max_radius, 1, MAX_RADIUS), f"{label}: min < target < max <= 50", identifier)
        check(bounded(t.tolerance, 0.1, max(0.1, t.max_radius - t.min_radius)),
              f"{label}: invalid tolerance", identifier)
        boost = params.boost_speed if obstacle.boost_speed is None else obstacle.boost_speed
        check(bounded(boost, 0, MAX_SPEED), f"{label}: boost 0..2000", identifier)
        check(isinstance(obstacle.input_pattern, InputPattern), f"{label}: invalid input pattern", identifier)
        check(bounded(obstacle.hold_seconds, MIN_HOLD_SECONDS, MAX_HOLD_SECONDS),
              f"{label}: hold seconds 0.05..10", identifier)
        check(type(obstacle.rapid_count) is int and 1 <= obstacle.rapid_count <= MAX_RAPID_COUNT,
              f"{label}: press count 1..120 (integer)", identifier)
        check(bounded(obstacle.miss_penalty, 0, MAX_SPEED), f"{label}: miss loss 0..2000", identifier)
        last_distance = obstacle.distance

    return tuple(errors)
