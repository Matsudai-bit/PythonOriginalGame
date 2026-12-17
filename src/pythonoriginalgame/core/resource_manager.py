"""Pyxel Editor のリソースを一度だけ読み込む。"""

from pathlib import Path


class ResourceManager:
    """リソースが未完成でもゲームを起動できるようにする。"""

    def __init__(self) -> None:
        self._loaded = False  # game.pyxres の読み込み結果

    @property
    def loaded(self) -> bool:
        """True: リソース読み込み済み。False: 仮描画を使用する。"""
        return self._loaded

    def load(self, path: Path) -> None:
        """指定されたファイルが存在する場合だけロードする。"""
        if not path.is_file():
            return

        import pyxel

        # 存在するのに破損している場合はエラーにして原因を隠さない。
        pyxel.load(str(path))
        self._loaded = True
