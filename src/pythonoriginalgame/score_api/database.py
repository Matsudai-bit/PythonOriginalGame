"""SQLite を用いてスコアを永続化する。"""

from contextlib import closing
from pathlib import Path
import sqlite3


class ScoreDatabase:
    """API へのリクエストごとに接続を作成するデータベース操作クラス。"""

    def __init__(self, path: Path) -> None:
        self._path = path  # スコアDBファイルの場所

    def initialize(self) -> None:
        """保存先とテーブルを作成する。既存データは削除しない。"""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self._path)) as connection:
            with connection:  # 成功時に commit、例外時に rollback。
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS scores (
                        id INTEGER PRIMARY KEY,
                        stage_id INTEGER NOT NULL CHECK(stage_id >= 1),
                        score INTEGER NOT NULL CHECK(score >= 0)
                    )
                    """
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_scores ON scores(stage_id, score DESC)"
                )

    def insert(self, stage_id: int, score: int) -> None:
        """ステージとスコアを1件保存する。"""
        with closing(sqlite3.connect(self._path)) as connection:
            with connection:
                # 値は SQL 文字列に連結せず、プレースホルダーを使用する。
                connection.execute(
                    "INSERT INTO scores(stage_id, score) VALUES (?, ?)",
                    (stage_id, score),
                )

    def get_scores(self, stage_id: int, limit: int) -> list[int]:
        """対象ステージのスコアを降順・指定件数以内で取得する。"""
        with closing(sqlite3.connect(self._path)) as connection:
            cursor = connection.execute(
                "SELECT score FROM scores WHERE stage_id = ? "
                "ORDER BY score DESC, id ASC LIMIT ?",
                (stage_id, limit),
            )
            return [row[0] for row in cursor.fetchall()]
