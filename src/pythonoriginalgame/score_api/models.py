"""Pydantic による API の受信・送信データ定義。"""

from pydantic import BaseModel, Field


# SQLite INTEGER の範囲を超えない、授業課題向けの上限。
MAX_SCORE = 1_000_000_000
MAX_STAGE_ID = 1_000_000
MAX_LIMIT = 100


class ScoreCreate(BaseModel):
    """POST /api/scores の JSON ボディ。"""

    stage_id: int = Field(strict=True, ge=1, le=MAX_STAGE_ID)
    score: int = Field(strict=True, ge=0, le=MAX_SCORE)


class ScoreCreateResponse(BaseModel):
    """スコアの登録結果。"""

    success: bool
    message: str


class ScoreListResponse(BaseModel):
    """ステージごとのスコア一覧（高い順）。"""

    success: bool
    stage_id: int
    scores: list[int]
