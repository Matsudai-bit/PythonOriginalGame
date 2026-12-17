"""各画面が実装する処理を定義する。"""

from abc import ABC, abstractmethod

from .input_manager import InputFrame


class Scene(ABC):
    """タイトルなどの各シーンの共通インターフェース。"""

    def on_enter(self) -> None:
        """シーンに入るときに一度だけ呼ばれる。"""

    def on_exit(self) -> None:
        """シーンから出るときに一度だけ呼ばれる。"""

    @abstractmethod
    def update(self, input_frame: InputFrame) -> None:
        """入力を受け取り、ゲーム内の状態を1フレーム更新する。"""

    @abstractmethod
    def draw(self) -> None:
        """現在の状態を描画する。状態は変更しない。"""
