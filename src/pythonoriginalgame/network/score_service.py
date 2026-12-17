"""同期HTTPを別スレッドで実行し、Pyxelの更新をブロックしない。"""

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass

from ..data.game_result import GameResult
from .score_api_client import ScoreApiClient, ScoreApiError


@dataclass(frozen=True)
class ScoreFetchResult:
    """ランキング取得結果。空のランキングと通信エラーを区別する。"""

    scores: tuple[int, ...] = ()
    error: str | None = None


@dataclass(frozen=True)
class ScoreSubmitResult:
    """リザルト表示用の登録結果とランキング。"""

    saved: bool
    ranking: ScoreFetchResult


class ScoreService:
    """通信ワーカー1本を所有し、通信結果を Future として返す。"""

    def __init__(self, client: ScoreApiClient) -> None:
        self._client = client
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="score-api")

    def fetch(self, stage_id: int) -> Future[ScoreFetchResult]:
        """ステージ別ランキング取得を予約し、即座に制御を返す。"""
        return self._executor.submit(self._fetch_sync, stage_id)

    def submit_result(self, result: GameResult) -> Future[ScoreSubmitResult]:
        """スコア登録を1回行い、その後ランキング取得を実行する。"""
        return self._executor.submit(self._submit_sync, result)

    def close(self) -> None:
        """ゲーム終了時にワーカーを終了する。実行中の通信はタイムアウトまで待つ。"""
        self._executor.shutdown(wait=True)

    def _fetch_sync(self, stage_id: int) -> ScoreFetchResult:
        """ワーカー上で取得する。通信不可でもゲームは継続する。"""
        try:
            return ScoreFetchResult(scores=self._client.get_scores(stage_id))
        except ScoreApiError as error:
            return ScoreFetchResult(error=str(error))

    def _submit_sync(self, result: GameResult) -> ScoreSubmitResult:
        """登録に失敗してもランキング取得は別途試みる。"""
        saved = False
        try:
            self._client.register_score(result.stage_id, result.score)
            saved = True
        except ScoreApiError:
            # POSTの再送は重複登録につながるため自動再試行しない。
            pass
        ranking = self._fetch_sync(result.stage_id)
        return ScoreSubmitResult(saved=saved, ranking=ranking)
