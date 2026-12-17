"""オリジナルのチップチューン音源。素材生成時にMusic/Soundへ登録する。"""

from dataclasses import dataclass

import pyxel


@dataclass(frozen=True)
class SoundScore:
    """Pyxel Sound.set に渡す音符列・音色・音量・効果・速度。"""

    notes: str
    tones: str
    volumes: str
    effects: str
    speed: int


# 8曲それぞれのメロディ、ベース、リズム。各チャンネルは同じ音符数・速度。
# r は休符。ピッチ・音色を変更して tools/build_resources.py で再生成できる。
# メロディは明るい長調、ステージ2/3は短調とテンポ上昇で差別化。
MUSIC_SCORES = (
    # TITLE (32音)
    (
        SoundScore("c3 e3 g3 r e3 g3 c4 r a3 g3 e3 r d3 f3 g3 r c3 e3 g3 c4 b3 g3 e3 r f3 a3 g3 e3 d3 g3 c3 r", "p", "5443", "n", 20),
        SoundScore("c1 r g1 r c1 r g1 r a1 r e1 r g1 r g1 r c1 r g1 r e1 r b1 r f1 r c2 r g1 r c1 r", "t", "5", "n", 20),
        SoundScore("c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r c1 r", "n", "2000", "f", 20),
    ),
    # STAGE SELECT
    (
        SoundScore("g3 r a3 c4 g3 r e3 r f3 a3 c4 r g3 r e3 r d3 f3 a3 r e3 g3 b3 r c4 b3 a3 g3 e3 d3 c3 r", "s", "4433", "n", 24),
        SoundScore("c1 r c2 r g1 r g1 r f1 r c2 r g1 r g1 r d1 r a1 r e1 r b1 r c1 r g1 r c1 r g1 r", "t", "4", "n", 24),
        SoundScore("c1 r r c1 r r c1 r c1 r r c1 r c1 r r c1 r r c1 r r c1 r c1 r c1 r c1 r r r", "n", "2000", "f", 24),
    ),
    # STAGE 1 疾走
    (
        SoundScore("e3 e3 g3 a3 c4 a3 g3 e3 f3 f3 a3 c4 d4 c4 a3 f3 e3 g3 b3 d4 c4 b3 g3 e3 f3 a3 c4 a3 g3 f3 e3 d3", "s", "5443", "n", 12),
        SoundScore("c1 c1 g1 c2 c1 g1 c2 g1 f1 f1 c2 f1 f1 c2 f1 c2 e1 e1 b1 e2 e1 b1 e2 b1 f1 c2 f1 c2 g1 d2 g1 d2", "t", "6544", "n", 12),
        SoundScore("c1 r c1 c1 c1 r c1 r c1 r c1 c1 c1 r c1 r c1 r c1 c1 c1 r c1 r c1 r c1 c1 c1 r c1 r", "n", "3021", "f", 12),
    ),
    # STAGE 2 緊張
    (
        SoundScore("a2 c3 e3 a3 g3 e3 c3 e3 f3 e3 d3 c3 b2 d3 e3 r a2 c3 e3 g#3 a3 g#3 e3 c3 f3 e3 d3 b2 c3 e3 a2 r", "p", "5443", "n", 11),
        SoundScore("a1 a1 e1 a1 e1 a1 e1 a1 f1 f1 c2 f1 e1 e1 b1 e1 a1 a1 e1 a1 e1 a1 e1 a1 f1 c2 f1 c2 e1 e1 a1 a1", "t", "5443", "n", 11),
        SoundScore("c1 r c1 r c1 c1 c1 r c1 r c1 r c1 c1 c1 r c1 r c1 r c1 c1 c1 r c1 r c1 r c1 c1 c1 r", "n", "3021", "f", 11),
    ),
    # STAGE 3 切迫
    (
        SoundScore("d3 f3 a3 d4 c4 a3 f3 e3 d3 f3 a3 c4 b-3 a3 g3 f3 e3 g3 b-3 c#4 d4 c#4 b-3 a3 d4 a3 f3 d3 e3 g3 a3 c#4", "s", "6554", "n", 9),
        SoundScore("d1 d1 a1 d2 d1 a1 d2 a1 d1 d1 a1 d2 g1 d2 g1 d2 a1 a1 e2 a1 a1 e2 a1 e2 d1 a1 d2 a1 a1 e2 a1 e2", "t", "6554", "n", 9),
        SoundScore("c1 c1 r c1 c1 r c1 c1 c1 c1 r c1 c1 r c1 c1 c1 c1 r c1 c1 r c1 c1 c1 c1 r c1 c1 r c1 c1", "n", "3121", "f", 9),
    ),
    # RESULT
    (
        SoundScore("c3 r e3 r g3 r a3 r g3 r e3 r d3 r f3 r c3 r e3 r g3 r c4 r a3 r g3 r e3 r c3 r", "t", "4332", "n", 30),
        SoundScore("c1 r r r f1 r r r g1 r r r g1 r r r c1 r r r c1 r r r f1 r r r g1 r c1 r", "t", "3", "n", 30),
        SoundScore("c1 r r r c1 r r r c1 r r r c1 r r r c1 r r r c1 r r r c1 r r r c1 r r r", "n", "1000", "f", 30),
    ),
    # CLEAR ジングル、ループなし
    (
        SoundScore("c3 e3 g3 c4 e4 g4 g4 r a3 c4 e4 g4 c4 c4 r r", "p", "6654", "n", 15),
        SoundScore("c1 r g1 r c2 r g1 r f1 r c2 r c1 c1 r r", "t", "5", "n", 15),
        SoundScore("c1 r c1 r c1 r c1 r c1 r c1 r c1 c1 r r", "n", "3020", "f", 15),
    ),
    # OVER ジングル
    (
        SoundScore("e3 r d#3 r d3 r c#3 r c3 b2 a2 r g2 g2 r r", "t", "5543", "f", 20),
        SoundScore("e1 r d#1 r d1 r c#1 r c1 r g1 r c1 c1 r r", "t", "4", "n", 20),
        SoundScore("c1 r r r c1 r r r c1 r r r c1 r r r", "n", "2000", "f", 20),
    ),
)

SE_SCORES = {
    32: SoundScore("g3 c4", "p", "43", "n", 5),  # 移動
    33: SoundScore("c3 e3 g3 c4", "p", "6554", "n", 6),
    34: SoundScore("g3 d3", "t", "54", "f", 8),
    35: SoundScore("e3 g3", "s", "43", "n", 5),
    36: SoundScore("c1 e1 g1 c2 e2 g2 c3 g3", "npps", "76655432", "s", 6),
    37: SoundScore("c2 g2 c3 e3 g3", "s", "76543", "s", 5),
    38: SoundScore("a3 r a3", "p", "443", "n", 7),
    39: SoundScore("e3 g3 c4 e4", "p", "7654", "n", 6),
    40: SoundScore("e3 c3 g2", "s", "654", "f", 10),
    # 障害物破壊は紙の破裂音と成功・加速の上昇音を1音源に合成。
    41: SoundScore("c1 g1 c2 e3 g3 c4 e4", "nnnpppp", "7766543", "f", 6),
    42: SoundScore("c3 e3 g3 c4", "p", "7654", "n", 12),
    43: SoundScore("c3 b2 a2 g2", "t", "6543", "f", 12),
    44: SoundScore("c4", "t", "3", "f", 4),
    45: SoundScore("a3 a3", "p", "53", "n", 8),
}


def _set_sound(index: int, score: SoundScore) -> None:
    """音符列をSoundバンクへ設定する。"""
    pyxel.sounds[index].set(score.notes, score.tones, score.volumes, score.effects, score.speed)


def build_audio_banks() -> None:
    """音源を全8曲・14効果音作成する。Pyxel.init後に実行する。"""
    for music_index, channels in enumerate(MUSIC_SCORES):
        sequence = []
        for channel, score in enumerate(channels):
            sound_index = music_index * 3 + channel
            _set_sound(sound_index, score)
            sequence.append([sound_index])
        pyxel.musics[music_index].set(*sequence, [])
    for index, score in SE_SCORES.items():
        _set_sound(index, score)
