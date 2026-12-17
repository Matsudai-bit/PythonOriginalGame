"""FastAPI、Pydantic、SQLiteの連携を一時DBで検証する。"""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient

from pythonoriginalgame.score_api.main import create_app


class ScoreApiTest(unittest.TestCase):
    def test_registration_ranking_and_persistence(self) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "scores.db"
            with TestClient(create_app(path)) as client:
                for stage_id, score in [(1, 10), (1, 30), (1, 20), (2, 99)]:
                    response = client.post("/api/scores", json={"stage_id": stage_id, "score": score})
                    self.assertEqual(response.status_code, 201)
                    self.assertTrue(response.json()["success"])

                response = client.get("/api/scores", params={"stage_id": 1, "limit": 2})
                self.assertEqual(response.json(), {"success": True, "stage_id": 1, "scores": [30, 20]})
                self.assertEqual(client.get("/api/scores", params={"stage_id": 2}).json()["scores"], [99])
                self.assertEqual(client.get("/api/scores", params={"stage_id": 3}).json()["scores"], [])

            # 新規サーバーインスタンスでも以前のデータが残る。
            with TestClient(create_app(path)) as client:
                self.assertEqual(client.get("/api/scores", params={"stage_id": 1}).json()["scores"], [30, 20, 10])

    def test_validation(self) -> None:
        with TemporaryDirectory() as directory:
            with TestClient(create_app(Path(directory) / "scores.db")) as client:
                for payload in (
                    {"stage_id": 0, "score": 10},
                    {"stage_id": 1, "score": -1},
                    {"stage_id": 1, "score": "10"},
                    {"stage_id": 1, "score": True},
                    {"stage_id": 1},
                ):
                    self.assertEqual(client.post("/api/scores", json=payload).status_code, 422)

                for params in ({}, {"stage_id": 0}, {"stage_id": 1, "limit": 0}, {"stage_id": 1, "limit": 101}):
                    self.assertEqual(client.get("/api/scores", params=params).status_code, 422)


if __name__ == "__main__":
    unittest.main()
