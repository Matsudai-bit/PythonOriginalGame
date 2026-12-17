"""標準ライブラリで API を呼び出す。通信処理をゲームから分離する。"""

import json
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..config import API_BASE_URL, API_TIMEOUT_SECONDS, SCORE_LIST_LIMIT


class ScoreApiError(Exception):
    """通信失敗、HTTP エラー、応答の仕様違反をまとめた例外。"""


class ScoreApiClient:
    """HTTPでスコアを登録・取得する同期クライアント。"""

    def __init__(
        self, base_url: str = API_BASE_URL, timeout: float = API_TIMEOUT_SECONDS
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def register_score(self, stage_id: int, score: int) -> None:
        """POSTで1件登録する。失敗した場合は ScoreApiError を送出する。"""
        body = json.dumps({"stage_id": stage_id, "score": score}).encode("utf-8")
        request = Request(
            f"{self._base_url}/api/scores",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        response = self._request(request)
        if response.get("success") is not True:
            raise ScoreApiError("Server did not accept the score")

    def get_scores(self, stage_id: int, limit: int = SCORE_LIST_LIMIT) -> tuple[int, ...]:
        """GETでステージ別のスコア一覧を取得する。"""
        query = urlencode({"stage_id": stage_id, "limit": limit})
        request = Request(f"{self._base_url}/api/scores?{query}", method="GET")
        response = self._request(request)

        # JSON が辞書でも必ずしも企画書通りとは限らないので確認する。
        scores = response.get("scores")
        if (
            response.get("success") is not True
            or response.get("stage_id") != stage_id
            or not isinstance(scores, list)
            or any(type(value) is not int or value < 0 for value in scores)
            or len(scores) > limit
            or scores != sorted(scores, reverse=True)
        ):
            raise ScoreApiError("Invalid score response")
        return tuple(scores)

    def _request(self, request: Request) -> dict[str, Any]:
        """HTTP通信し、JSONを辞書へ変換する。エラーは統一する。"""
        try:
            with urlopen(request, timeout=self._timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (URLError, OSError, ValueError) as error:
            raise ScoreApiError("Score API is unavailable") from error

        if not isinstance(payload, dict):
            raise ScoreApiError("Expected a JSON object")
        return payload
