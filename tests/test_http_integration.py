"""実際のローカルHTTP通信で、ゲーム側クライアントとサーバーを接続する。"""

from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic, sleep
import unittest

import uvicorn

from pythonoriginalgame.data.game_result import GameResult
from pythonoriginalgame.network.score_api_client import ScoreApiClient
from pythonoriginalgame.network.score_service import ScoreService
from pythonoriginalgame.score_api.main import create_app


class HttpIntegrationTest(unittest.TestCase):
    def test_real_http_and_sqlite(self) -> None:
        with TemporaryDirectory() as directory:
            # OSに空きポートを選ばせる。他の開発サーバーと競合しない。
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                port = listener.getsockname()[1]
                server = uvicorn.Server(uvicorn.Config(
                    create_app(Path(directory) / "scores.db"),
                    host="127.0.0.1",
                    port=port,
                    log_level="error",
                ))
                worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
                worker.start()
                try:
                    deadline = monotonic() + 5
                    while not server.started and worker.is_alive() and monotonic() < deadline:
                        sleep(0.01)
                    self.assertTrue(server.started, "Uvicorn did not start")

                    service = ScoreService(ScoreApiClient(base_url=f"http://127.0.0.1:{port}"))
                    try:
                        result = service.submit_result(GameResult(1, 36, 720, 4, True)).result(timeout=5)
                        self.assertTrue(result.saved)
                        self.assertEqual(result.ranking.scores, (36,))
                        self.assertEqual(service.fetch(1).result(timeout=5).scores, (36,))
                        self.assertEqual(service.fetch(2).result(timeout=5).scores, ())
                    finally:
                        service.close()
                finally:
                    server.should_exit = True
                    worker.join(timeout=5)
                self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main()
