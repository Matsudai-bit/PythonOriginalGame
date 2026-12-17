"""リザルト画面と API クライアントへ渡す結果データ。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class GameResult:
    """1回のプレイ結果。生成後の変更は禁止する。"""

    stage_id: int
    score: int  # 納期の延長日数
    distance: float
    destroyed_count: int
    cleared: bool
