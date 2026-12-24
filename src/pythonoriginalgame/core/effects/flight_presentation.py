"""納期の状態別演出を計算する。ゲームの速度・座標は変更しない。"""

from enum import Enum, auto
import math


class FlightVisualState(Enum):
    """速度とイベントから決まる見た目の状態。"""

    READY = auto()
    CRUISE = auto()
    BOOST = auto()
    DECELERATING = auto()
    CRITICAL = auto()
    FALLING = auto()
    CLEAR = auto()
    CRASH = auto()


# 体力割合や演出時間をまとめて調整する（60fps）。
WARNING_HEALTH = 0.60
CRITICAL_HEALTH = 0.30
BOOST_FRAMES = 30
FALL_FRAMES = 26
FINISH_FRAMES = 48
MAX_DROP = 21.0


class FlightPresentation:
    """速度に連動する表示位置・傾き・噴射・揺れを管理する。"""

    def __init__(self) -> None:
        """発射前の表示状態を用意する。"""
        self.state = FlightVisualState.READY
        self.frame = 0
        self.boost_frames = 0
        self.fall_frames = 0
        self.finish_frames = 0
        self.y_offset = 0.0
        self.angle = 0.0
        self.x_offset = 0.0
        self._sinking = False
        self._finish: FlightVisualState | None = None

    def boost(self) -> None:
        """発射または破壊成功。加速演出を再開し、失敗による落下を解除する。"""
        self.boost_frames = BOOST_FRAMES
        self.fall_frames = 0
        self._sinking = False

    def miss(self) -> None:
        """失敗時に機首を下げる演出を開始する。"""
        self.fall_frames = FALL_FRAMES
        self.boost_frames = 0
        self._sinking = True

    def finish(self, cleared: bool) -> None:
        """クリア・墜落の終了演出を一度だけ開始する。"""
        if self._finish is None:
            self._finish = FlightVisualState.CLEAR if cleared else FlightVisualState.CRASH
            self.finish_frames = FINISH_FRAMES

    @property
    def finished(self) -> bool:
        """終了演出が終わったかを返す。"""
        return self._finish is not None and self.finish_frames == 0

    @property
    def powered(self) -> bool:
        """強いロケット噴射を出す状態かを返す。"""
        return self.state in (FlightVisualState.BOOST, FlightVisualState.CLEAR)

    @property
    def smoking(self) -> bool:
        """失速・落下・墜落の煙を出す状態かを返す。"""
        return self.state in (FlightVisualState.DECELERATING, FlightVisualState.CRITICAL,
                              FlightVisualState.FALLING, FlightVisualState.CRASH)

    def update(self, health: float, flying: bool) -> None:
        """1フレーム進め、体力とイベントから表示オフセットを滑らかに計算する。

        Args:
            health: 現在の速度を0〜1に変換した割合。
            flying: 本編で飛行中かどうか。
        Returns:
            None。表示用の状態だけを更新する。
        """
        self.frame += 1
        self.boost_frames = max(0, self.boost_frames - 1)
        self.fall_frames = max(0, self.fall_frames - 1)
        self.finish_frames = max(0, self.finish_frames - 1)
        if self._finish is not None:
            self.state = self._finish
        elif not flying:
            self.state = FlightVisualState.READY
        elif self.fall_frames:
            self.state = FlightVisualState.FALLING
        elif self.boost_frames:
            self.state = FlightVisualState.BOOST
        elif health <= CRITICAL_HEALTH:
            self.state = FlightVisualState.CRITICAL
        elif health <= WARNING_HEALTH or self._sinking:
            self.state = FlightVisualState.DECELERATING
        else:
            self.state = FlightVisualState.CRUISE

        # 目標位置に向かって補間する。実際の飛行距離/判定には影響しない。
        offset, angle = 0.0, 0.0
        if self.state is FlightVisualState.BOOST:
            offset, angle = -5.0, -7.0
        elif self.state is FlightVisualState.FALLING:
            offset, angle = MAX_DROP, 27.0
        elif self.state is FlightVisualState.DECELERATING:
            offset, angle = max(4.0 if self._sinking else 0.0, (1 - health) * 11), 12.0
        elif self.state is FlightVisualState.CRITICAL:
            offset, angle = MAX_DROP, 20.0
        elif self.state is FlightVisualState.CLEAR:
            offset, angle = -18.0, -10.0
            self.x_offset += 2.5
        elif self.state is FlightVisualState.CRASH:
            offset, angle = 32.0, 38.0
        elif self.state is FlightVisualState.CRUISE:
            offset = math.sin(self.frame / 7) * 1.5
        self.y_offset += (offset - self.y_offset) * 0.14
        self.angle += (angle - self.angle) * 0.18

    @property
    def shake(self) -> int:
        """ブースト・ミス直後の短いカメラシェイク量を返す。"""
        active = self.boost_frames > BOOST_FRAMES - 8 or self.fall_frames > FALL_FRAMES - 8
        return (1 if self.frame % 2 else -1) if active else 0


def health_color(ratio: float) -> int:
    """速度ゲージに使うPyxel標準パレット番号を返す。"""
    if ratio <= CRITICAL_HEALTH:
        return 8  # 赤
    if ratio <= WARNING_HEALTH:
        return 10  # 黄
    return 11  # 緑
