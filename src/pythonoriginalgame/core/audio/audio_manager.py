"""BGMとSEを独立したチャンネルで管理する。"""

import pyxel

from .audio_catalog import BGM_DEFINITIONS, SE_DEFINITIONS, BgmId, SeId

# BGMと効果音が互いに停止しないよう、使用チャンネルを分離する。
BGM_CHANNELS = (0, 1, 2)
SE_CHANNEL = 3
BASE_CHANNEL_GAIN = 0.125


class AudioManager:
    """各シーンは音源IDだけで音を鳴らす。音量・競合はここで管理する。"""

    def __init__(self) -> None:
        self._ready = False
        self._bgm: BgmId | None = None
        self._se_priority = -1
        self._master = 80
        self._bgm_volume = 80
        self._se_volume = 100

    def initialize(self, *, resources_loaded: bool) -> None:
        """リソース未配置時はコードで定義した音源を構築して補完する。"""
        if not resources_loaded:
            from .audio_content import build_audio_banks
            build_audio_banks()
        self._ready = True
        self._apply_gains()

    @property
    def bgm_playing(self) -> bool:
        """True: BGMチャンネルのいずれかで再生中。"""
        return self._ready and any(pyxel.play_pos(ch) is not None for ch in BGM_CHANNELS)

    def set_volumes(self, master: int, bgm: int, se: int) -> None:
        """設定音量（0〜100%）を保存し、全チャンネルへ即時反映する。"""
        self._master = max(0, min(100, master))
        self._bgm_volume = max(0, min(100, bgm))
        self._se_volume = max(0, min(100, se))
        if self._ready:
            self._apply_gains()

    def set_master_volume(self, volume: float) -> None:
        """マスター音量（0.0〜1.0）を変更する。"""
        self.set_volumes(round(volume * 100), self._bgm_volume, self._se_volume)

    def set_bgm_volume(self, volume: float) -> None:
        """BGM音量（0.0〜1.0）を変更する。"""
        self.set_volumes(self._master, round(volume * 100), self._se_volume)

    def set_se_volume(self, volume: float) -> None:
        """SE音量（0.0〜1.0）を変更する。"""
        self.set_volumes(self._master, self._bgm_volume, round(volume * 100))

    def _apply_gains(self) -> None:
        """元のチャンネルgainにマスター音量とカテゴリ音量を掛け合わせる。"""
        master = self._master / 100.0
        for channel in BGM_CHANNELS:
            pyxel.channels[channel].gain = BASE_CHANNEL_GAIN * master * self._bgm_volume / 100.0
        pyxel.channels[SE_CHANNEL].gain = BASE_CHANNEL_GAIN * master * self._se_volume / 100.0

    def play_bgm(self, bgm_id: BgmId, *, restart: bool = False) -> None:
        """Musicの各Sound列を0〜2chで再生する。SEチャンネルには触れない。"""
        if not self._ready or (bgm_id is self._bgm and not restart):
            return
        self.stop_bgm()
        definition = BGM_DEFINITIONS[bgm_id]
        sequences = pyxel.musics[definition.music_index].seqs
        # playmではなくシーケンスごとにplayすることでSEチャンネルを確実に守る。
        for channel in BGM_CHANNELS:
            if channel < len(sequences) and sequences[channel]:
                pyxel.play(channel, list(sequences[channel]), loop=definition.loop)
        self._bgm = bgm_id

    def stop_bgm(self) -> None:
        """BGMのみ停止する。SEには影響しない。"""
        if self._ready:
            for channel in BGM_CHANNELS:
                pyxel.stop(channel)
        self._bgm = None

    def play_se(self, se_id: SeId) -> bool:
        """SEを再生する。低優先度の音が先行中の重要な音を遮らない。

        Returns:
            True: 再生した。False: 初期化前または優先度で再生しなかった。
        """
        if not self._ready:
            return False
        definition = SE_DEFINITIONS[se_id]
        if pyxel.play_pos(SE_CHANNEL) is not None and definition.priority < self._se_priority:
            return False
        pyxel.play(SE_CHANNEL, definition.sound_index)
        self._se_priority = definition.priority
        return True

    def stop_se(self) -> None:
        """SEのみ停止する。"""
        if self._ready:
            pyxel.stop(SE_CHANNEL)
        self._se_priority = -1
