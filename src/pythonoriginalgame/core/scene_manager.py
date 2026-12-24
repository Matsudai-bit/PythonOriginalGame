"""シーンのライフサイクルと切り替えを管理する。"""

from .input_manager import InputFrame
from .scene import Scene


class SceneManager:
    """Update の終了時にシーンを1回だけ切り替える管理クラス。"""

    def __init__(self) -> None:
        self._current: Scene | None = None  # 現在のシーン
        self._pending: Scene | None = None  # 次のシーン
        self._revision = 0

    @property
    def revision(self) -> int:
        """画面が切り替わった回数を返す。遷移演出のイベントとして使う。"""
        return self._revision

    def request(self, scene: Scene) -> None:
        """次のシーンを予約する。現在の Update 中には切り替えない。"""
        if self._pending is None:
            self._pending = scene

    def start(self, scene: Scene) -> None:
        """初期シーンを設定し、開始処理を呼ぶ。"""
        if self._current is not None:
            raise RuntimeError("SceneManager has already started")
        self._current = scene
        scene.on_enter()

    def update(self, input_frame: InputFrame) -> None:
        """現在のシーンを更新し、予約済みの遷移を反映する。"""
        if self._current is not None:
            self._current.update(input_frame)

        # 遷移先には同じフレームの入力を渡さない。
        # 例: タイトル決定の Space が、そのまま発射に使われることを防ぐ。
        if self._pending is not None:
            next_scene = self._pending
            self._pending = None
            if self._current is not None:
                self._current.on_exit()
            self._current = next_scene
            self._current.on_enter()
            self._revision += 1

    def draw(self) -> None:
        """現在のシーンだけを描画する。"""
        if self._current is not None:
            self._current.draw()
