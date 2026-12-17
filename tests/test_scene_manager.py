"""シーン遷移時のライフサイクルと入力引継ぎ防止を検証する。"""

import unittest

from pythonoriginalgame.core.input_manager import InputFrame
from pythonoriginalgame.core.scene import Scene
from pythonoriginalgame.core.scene_manager import SceneManager


class RecordingScene(Scene):
    """テスト用にイベントを記録するシーン。"""

    def __init__(self, events: list[str], name: str, manager: SceneManager) -> None:
        self.events = events
        self.name = name
        self.manager = manager
        self.next_scene: Scene | None = None

    def on_enter(self) -> None:
        self.events.append(f"{self.name}:enter")

    def on_exit(self) -> None:
        self.events.append(f"{self.name}:exit")

    def update(self, input_frame: InputFrame) -> None:
        self.events.append(f"{self.name}:update:{input_frame.action_pressed}")
        if self.next_scene is not None:
            self.manager.request(self.next_scene)

    def draw(self) -> None:
        self.events.append(f"{self.name}:draw")


class SceneManagerTest(unittest.TestCase):
    def test_deferred_transition(self) -> None:
        events: list[str] = []
        manager = SceneManager()
        first = RecordingScene(events, "first", manager)
        second = RecordingScene(events, "second", manager)
        first.next_scene = second

        manager.start(first)
        manager.update(InputFrame(action_pressed=True))
        manager.draw()
        manager.update(InputFrame())

        self.assertEqual(events, [
            "first:enter", "first:update:True", "first:exit",
            "second:enter", "second:draw", "second:update:False",
        ])


if __name__ == "__main__":
    unittest.main()
