"""企画書の POST /api/scores と GET /api/scores を提供する。"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Query

from ..config import PROJECT_ROOT, SCORE_LIST_LIMIT
from .database import ScoreDatabase
from .models import (
    MAX_LIMIT,
    MAX_STAGE_ID,
    ScoreCreate,
    ScoreCreateResponse,
    ScoreListResponse,
)


def create_app(database_path: Path) -> FastAPI:
    """指定されたDBを使用する FastAPI アプリケーションを作成する。"""
    database = ScoreDatabase(database_path)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        """サーバー起動時にDBを初期化する。"""
        database.initialize()
        yield  # yield までが起動時、以降が終了時に実行される。

    api = FastAPI(title="NokiExtender Score API", lifespan=lifespan)

    @api.post("/api/scores", response_model=ScoreCreateResponse, status_code=201)
    def register_score(request: ScoreCreate) -> ScoreCreateResponse:
        """検証済みリクエストをSQLiteへ1件登録する。"""
        database.insert(request.stage_id, request.score)
        return ScoreCreateResponse(success=True, message="Score registered")

    @api.get("/api/scores", response_model=ScoreListResponse)
    def read_scores(
        stage_id: Annotated[int, Query(ge=1, le=MAX_STAGE_ID)],
        limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = SCORE_LIST_LIMIT,
    ) -> ScoreListResponse:
        """対象ステージのランキングを降順で返す。"""
        return ScoreListResponse(
            success=True,
            stage_id=stage_id,
            scores=database.get_scores(stage_id, limit),
        )

    return api


# uvicorn がこの app を読み込む。テストでは別の一時DBを指定できる。
app = create_app(PROJECT_ROOT / "runtime_data" / "scores.db")
