"""JSONスキーマの変換。Pyxelやファイル操作を必要としない。"""

from dataclasses import asdict
import math
from typing import Any

from ..config import DEFAULT_HOLD_SECONDS, DEFAULT_MISS_PENALTY, DEFAULT_RAPID_COUNT, FLIGHT, TIMING, FlightParameters, TimingParameters
from .obstacle_data import InputPattern, ObstacleData, ObstacleType
from .stage_data import StageData

SCHEMA_VERSION = 1
MAX_STAGE_ID = 1_000_000
MAX_GIMMICKS = 1000
STAGE_BGMS = ("STAGE_01", "STAGE_02", "STAGE_03")
# 極端な値を描画APIへ渡さない。意味的な上限はstage_validationが管理。
MAX_ABSOLUTE_NUMBER = 1_000_000.0


def _object(value: Any, label: str) -> dict:
    """値がJSONオブジェクトなら返す。その他の型は拒否する。"""
    if not isinstance(value, dict):
        raise ValueError(f"{label}: expected object")
    return value


def _number(value: Any, label: str) -> float:
    """有限の数値を返す。boolやNaN、Infinityは拒否する。"""
    if type(value) not in (int, float):
        raise ValueError(f"{label}: expected finite number")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError(f"{label}: number too large") from exc
    if not math.isfinite(number) or abs(number) > MAX_ABSOLUTE_NUMBER:
        raise ValueError(f"{label}: expected finite number within +/-1000000")
    return number


def _string(value: Any, label: str) -> str:
    """空でない文字列を返す。"""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label}: expected non-empty string")
    return value


def _parameters(cls, value: Any, defaults, label: str):
    """辞書に含まれる数値を設定型へ変換し、不足値を既定値で補完する。"""
    source = _object(value, label)
    return cls(**{
        key: _number(source.get(key, default), f"{label}.{key}")
        for key, default in asdict(defaults).items()
    })


def stage_from_json(value: Any) -> StageData:
    """JSONオブジェクトをStageDataへ変換する。構造が不正ならValueError。

    ここでは編集途中の範囲エラーや重複配置は許す。
    本編・テスト開始時の意味的な検証は validate_stage が担当する。
    """
    data = _object(value, "stage")
    if type(data.get("version")) is not int or data["version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported stage JSON version")

    stage_id = data.get("stage_id")
    if type(stage_id) is not int or not 1 <= stage_id <= MAX_STAGE_ID:
        raise ValueError("stage_id: expected 1..1000000")

    name = _string(data.get("name"), "name")
    goal = _number(data.get("goal_distance"), "goal_distance")
    playable = data.get("playable", True)
    if type(playable) is not bool:
        raise ValueError("playable: expected boolean")
    bgm = _string(data.get("bgm", "STAGE_01"), "bgm")
    if bgm not in STAGE_BGMS:
        raise ValueError("bgm: unknown stage BGM")

    flight = _parameters(FlightParameters, data.get("flight", {}), FLIGHT, "flight")
    items = data.get("gimmicks", [])
    if not isinstance(items, list) or len(items) > MAX_GIMMICKS:
        raise ValueError(f"gimmicks: expected array (max {MAX_GIMMICKS})")

    obstacles = []
    ids = set()
    for index, raw in enumerate(items):
        item = _object(raw, f"gimmick {index + 1}")
        identifier = _string(item.get("id"), "gimmick.id")
        if identifier in ids:
            raise ValueError(f"Duplicate gimmick ID: {identifier}")
        ids.add(identifier)
        try:
            kind = ObstacleType[_string(item.get("type"), "gimmick.type")]
            pattern = InputPattern[_string(item.get("input_pattern", "SINGLE_PRESS"), "input_pattern")]
        except KeyError as exc:
            raise ValueError(f"Unknown gimmick or input pattern: {exc}") from exc

        timing = _parameters(TimingParameters, item.get("timing", {}), TIMING, identifier)
        # 追加フィールドがない旧JSONも同じversion 1のまま読み込む。
        rapid_count = item.get("rapid_count", DEFAULT_RAPID_COUNT)
        if type(rapid_count) is not int or abs(rapid_count) > MAX_ABSOLUTE_NUMBER:
            raise ValueError("rapid_count: expected integer within +/-1000000")
        obstacles.append(ObstacleData(
            kind, _number(item.get("distance"), "distance"), pattern,
            timing, _number(item.get("boost_speed", flight.boost_speed), "boost_speed"), identifier,
            _number(item.get("hold_seconds", DEFAULT_HOLD_SECONDS), "hold_seconds"),
            rapid_count, _number(item.get("miss_penalty", DEFAULT_MISS_PENALTY), "miss_penalty"),
        ))

    return StageData(stage_id, name, goal, tuple(sorted(obstacles, key=lambda o: o.distance)),
                     playable, flight, bgm)


def stage_to_json(stage: StageData) -> dict:
    """StageDataをバージョン付きJSON向け辞書へ直列化する。"""
    return {
        "version": SCHEMA_VERSION,
        "stage_id": stage.stage_id,
        "name": stage.name,
        "goal_distance": stage.goal_distance,
        "playable": stage.playable,
        "bgm": stage.bgm or STAGE_BGMS[min(stage.stage_id - 1, 2)],
        "flight": asdict(stage.flight),
        "gimmicks": [
            {
                "id": obstacle.gimmick_id or f"gimmick_{index + 1:03}",
                "type": obstacle.obstacle_type.name,
                "distance": obstacle.distance,
                "input_pattern": obstacle.input_pattern.name,
                "boost_speed": stage.flight.boost_speed if obstacle.boost_speed is None else obstacle.boost_speed,
                "hold_seconds": obstacle.hold_seconds,
                "rapid_count": obstacle.rapid_count,
                "miss_penalty": obstacle.miss_penalty,
                "timing": asdict(obstacle.timing or TIMING),
            }
            for index, obstacle in enumerate(sorted(stage.obstacles, key=lambda o: o.distance))
        ],
    }
