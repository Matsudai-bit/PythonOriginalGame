"""見た目だけのパーティクル・演出を管理する。"""

from dataclasses import dataclass
from enum import Enum, auto
import random

import pyxel


class EffectId(Enum):
    """エフェクト識別子。ゲームの判定結果とは独立させる。"""

    LAUNCH = auto()
    OBSTACLE_BREAK = auto()
    ACCELERATION = auto()
    MISS = auto()
    CLEAR = auto()
    GAME_OVER = auto()
    TIMING_READY = auto()


@dataclass(frozen=True)
class EffectDefinition:
    """1回のエフェクトが発生させる粒子のパラメータ。"""

    count: int
    speed: float
    life: int
    colors: tuple[int, ...]
    gravity: float = 0.0


EFFECTS = {
    EffectId.LAUNCH: EffectDefinition(22, 2.2, 25, (6, 7, 9, 10), 0.03),
    EffectId.OBSTACLE_BREAK: EffectDefinition(26, 2.5, 28, (7, 6, 9, 10), 0.06),
    EffectId.ACCELERATION: EffectDefinition(14, 3.0, 16, (10, 9, 7)),
    EffectId.MISS: EffectDefinition(12, 1.5, 20, (8, 14, 7), 0.04),
    EffectId.CLEAR: EffectDefinition(50, 2.7, 90, (7, 9, 10, 11, 12, 14), 0.03),
    EffectId.TIMING_READY: EffectDefinition(9, 1.4, 18, (7, 11, 12)),
    EffectId.GAME_OVER: EffectDefinition(25, 1.5, 50, (5, 6, 13), 0.02),
}


@dataclass
class Particle:
    """1粒の位置、速度、残り寿命、色を保持する。"""

    x: float
    y: float
    vx: float
    vy: float
    life: int
    color: int
    gravity: float
    size: int


class EffectManager:
    """粒子を生成し、寿命が尽きたものを削除する。"""

    def __init__(self) -> None:
        self._particles: list[Particle] = []
        # 見た目の乱数はゲームの判定・スコアに影響しない。
        self._random = random.Random()

    def play(self, effect_id: EffectId, x: float, y: float) -> None:
        """指定位置で粒子エフェクトを1回発生させる。"""
        definition = EFFECTS[effect_id]
        for _ in range(definition.count):
            self._particles.append(Particle(
                x, y, self._random.uniform(-definition.speed, definition.speed),
                self._random.uniform(-definition.speed, definition.speed),
                self._random.randint(definition.life // 2, definition.life),
                self._random.choice(definition.colors), definition.gravity,
                self._random.randint(1, 3),
            ))

    def exhaust(self, x: float, y: float, *, smoke: bool = False) -> None:
        """納期の後方へ炎または煙を飛ばす。1フレームごとに少量だけ追加する。"""
        colors = (5, 6, 13) if smoke else (7, 9, 10)
        speed = 1.2 if smoke else 3.5
        self._particles.append(Particle(
            x, y, -self._random.uniform(speed * 0.5, speed),
            self._random.uniform(-0.8, 0.2), self._random.randint(12, 24),
            self._random.choice(colors), -0.015 if smoke else 0.0,
            self._random.randint(1, 3),
        ))

    def update(self) -> None:
        """位置を1フレーム進め、寿命が切れた粒子を除去する。"""
        for particle in self._particles:
            particle.x += particle.vx
            particle.y += particle.vy
            particle.vy += particle.gravity
            particle.life -= 1
        self._particles = [particle for particle in self._particles if particle.life > 0]

    def draw(self) -> None:
        """残っている粒子を描画する。"""
        for particle in self._particles:
            pyxel.rect(particle.x, particle.y, particle.size, particle.size, particle.color)
