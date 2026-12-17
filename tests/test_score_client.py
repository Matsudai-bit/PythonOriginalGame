"""APIクライアントとバックグラウンド通信を検証する。"""

import json
from unittest.mock import patch
from urllib.error import URLError
import unittest

from pythonoriginalgame.data.game_result import GameResult
from pythonoriginalgame.network.score_api_client import ScoreApiClient, ScoreApiError
from pythonoriginalgame.network.score_service import ScoreService


class FakeResponse:
    """urlopen のレスポンスを模擬する小さなテスト用クラス。"""

    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> None:
        pass

    def read(self) -> bytes:
        return json.dumps(self._payload).encode("utf-8")


class ScoreClientTest(unittest.TestCase):
    def test_request_payload_and_order(self) -> None:
        client = ScoreApiClient()
        with patch("pythonoriginalgame.network.score_api_client.urlopen") as request:
            request.return_value = FakeResponse({"success": True, "message": "Score registered"})
            client.register_score(1, 42)
            post = request.call_args.args[0]
            self.assertEqual(post.method, "POST")
            self.assertEqual(json.loads(post.data), {"stage_id": 1, "score": 42})

            request.return_value = FakeResponse({"success": True, "stage_id": 1, "scores": [42, 10]})
            self.assertEqual(client.get_scores(1, 2), (42, 10))
            self.assertIn("stage_id=1&limit=2", request.call_args.args[0].full_url)

    def test_invalid_response(self) -> None:
        client = ScoreApiClient()
        with patch("pythonoriginalgame.network.score_api_client.urlopen") as request:
            request.return_value = FakeResponse({"success": True, "stage_id": 1, "scores": [False]})
            with self.assertRaises(ScoreApiError):
                client.get_scores(1)

    def test_service_offline(self) -> None:
        service = ScoreService(ScoreApiClient())
        try:
            with patch(
                "pythonoriginalgame.network.score_api_client.urlopen",
                side_effect=URLError("offline"),
            ) as request:
                response = service.submit_result(GameResult(1, 6, 120, 0, False)).result(timeout=3)
                self.assertFalse(response.saved)
                self.assertIsNotNone(response.ranking.error)
                self.assertEqual(request.call_count, 2)  # POSTは1回、GETも1回。
        finally:
            service.close()


if __name__ == "__main__":
    unittest.main()
