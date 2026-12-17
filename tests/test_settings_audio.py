"""設定永続化、音量、チャンネル分離・優先度の自動テスト。"""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch, MagicMock

from pythonoriginalgame.core.audio.audio_catalog import BgmId, SeId
from pythonoriginalgame.core.audio.audio_manager import AudioManager, BASE_CHANNEL_GAIN
from pythonoriginalgame.core.settings.game_settings import GameSettings
from pythonoriginalgame.core.settings.settings_manager import SettingsManager
from pythonoriginalgame.core.settings.settings_repository import SettingsRepository


class SettingsTest(TestCase):
    def test_settings_round_trip(self) -> None:
        """設定変更が保存され、再起動後にも読み込める。"""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            audio = MagicMock()
            manager = SettingsManager(SettingsRepository(path), audio)
            with patch("pythonoriginalgame.core.settings.display_manager.pyxel.fullscreen") as fullscreen:
                manager.change_scale(1)
                manager.change_volume("bgm_volume", -20)
                manager.toggle_fullscreen()
                self.assertEqual(manager.settings.display.screen_scale, 4)
                self.assertTrue(manager.restart_required)
                self.assertEqual(manager.settings.audio.bgm_volume, 60)
                self.assertEqual(SettingsRepository(path).load(), manager.settings)
                fullscreen.assert_called_once_with(True)
                audio.set_volumes.assert_called_with(80, 60, 100)
                manager.reset()
                self.assertEqual(manager.settings, GameSettings())
                self.assertFalse(manager.restart_required)
                self.assertEqual(SettingsRepository(path).load(), GameSettings())

    def test_malformed_and_out_of_range_settings(self) -> None:
        """JSON破損・不正な値を既定値で補う。"""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            repo = SettingsRepository(path)
            path.write_text("{", encoding="utf-8")
            self.assertEqual(repo.load(), GameSettings())
            path.write_text('{"display":{"screen_scale":99,"fullscreen":1},"audio":{"bgm_volume":22,"se_volume":true}}', encoding="utf-8")
            settings = repo.load()
            self.assertEqual(settings.display, GameSettings().display)
            self.assertEqual(settings.audio.bgm_volume, 22)
            self.assertEqual(settings.audio.se_volume, 100)

    def test_clamp_volume_scale(self) -> None:
        """選択値が有効範囲から外れない。"""
        with TemporaryDirectory() as directory:
            manager = SettingsManager(SettingsRepository(Path(directory) / "settings.json"), MagicMock())
            manager.change_scale(100)
            manager.change_volume("master_volume", -200)
            self.assertEqual(manager.settings.display.screen_scale, 5)
            self.assertEqual(manager.settings.audio.master_volume, 0)

    def test_save_error(self) -> None:
        """保存失敗でも現在の設定を利用でき、エラーをUIへ通知する。"""
        repo = MagicMock()
        repo.load.return_value = GameSettings()
        repo.save.side_effect = OSError("read-only")
        manager = SettingsManager(repo, MagicMock())
        manager.change_scale(-1)
        self.assertTrue(manager.save_failed)
        self.assertEqual(manager.settings.display.screen_scale, 2)


class AudioTest(TestCase):
    def setUp(self) -> None:
        self.mock = patch("pythonoriginalgame.core.audio.audio_manager.pyxel").start()
        self.addCleanup(patch.stopall)
        self.mock.channels = [SimpleNamespace(gain=0.0) for _ in range(4)]
        self.mock.musics = [SimpleNamespace(seqs=[[i * 3], [i * 3 + 1], [i * 3 + 2], []]) for i in range(8)]
        self.mock.play_pos.return_value = None
        self.audio = AudioManager()
        self.audio.initialize(resources_loaded=True)

    def test_volume_gain(self) -> None:
        """音量がマスターとカテゴリの積としてチャンネルに適用される。"""
        self.audio.set_volumes(50, 20, 80)
        for ch in range(3):
            self.assertAlmostEqual(self.mock.channels[ch].gain, BASE_CHANNEL_GAIN * 0.5 * 0.2)
        self.assertAlmostEqual(self.mock.channels[3].gain, BASE_CHANNEL_GAIN * 0.5 * 0.8)

    def test_bgm_and_se_channels_separate(self) -> None:
        """BGM変更がSEチャンネルへ触れない。"""
        self.audio.play_bgm(BgmId.TITLE)
        self.assertEqual([c.args[0] for c in self.mock.play.call_args_list], [0, 1, 2])
        self.audio.play_se(SeId.LAUNCH)
        self.assertEqual(self.mock.play.call_args.args[0], 3)
        self.audio.play_bgm(BgmId.STAGE_01)
        self.assertTrue(all(c.args[0] != 3 for c in self.mock.stop.call_args_list))

    def test_priority(self) -> None:
        """破壊音の再生中に低優先度のUI音が鳴らない。"""
        self.assertTrue(self.audio.play_se(SeId.OBSTACLE_BREAK))
        self.mock.play_pos.return_value = (0, 0.05)
        self.assertFalse(self.audio.play_se(SeId.UI_MOVE))
        self.assertTrue(self.audio.play_se(SeId.GAME_CLEAR))
        self.mock.play_pos.return_value = None
        self.assertTrue(self.audio.play_se(SeId.UI_MOVE))
