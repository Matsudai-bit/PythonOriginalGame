# 音声リファレンス（Pyxel 3.0.8）

本作のBGM・SEは、外部音源を必要としないオリジナルのチップチューン。Pyxel Editorで編集可能な音符データとして `assets/game.pyxres` に収録している。

## 1. Unityとの対応と構造

| 概念 | Pyxel / 本作 |
|---|---|
| AudioClip（短い素材） | `pyxel.sounds[index]` の Sound |
| 複数パートの楽曲 | `pyxel.musics[index]` の Music |
| AudioSource | `pyxel.channels[channel]` と `pyxel.play()` |
| AudioMixer / 音量グループ | 本作のAudioManagerによるチャンネルのgain管理 |
| AudioClip参照 | `BgmId` / `SeId`（番号とは別の識別子） |

Soundは音符・音色・音量・エフェクト・速度からなる短い音源。Musicは複数のSoundをどのチャンネルでどの順番で演奏するかを記述したデータ。Musicそのものに音符を直接入力するわけではない。

```mermaid
flowchart LR
    S[Scene] -->|"play_bgm / play_se"| A[AudioManager]
    A --> C[Audio catalog]
    C --> M[Music / Sound index]
    M --> P[Pyxel banks]
    P --> B["ch 0〜2: BGM"]
    P --> E["ch 3: SE"]
    V[SettingsManager] -->|"gain更新"| A
```

- `audio_catalog.py`: ID、音番号、ループ、再生優先度。
- `audio_content.py`: 初期音源の楽譜（元データ）。
- `audio_manager.py`: 再生・停止・音量制御。
- `game.pyxres`: 実行時読み込み対象・Editorで編集する実データ。

## 2. ゲーム内で音を再生する

SceneにはAppから同じAudioManagerが渡される。例えば `game_scene.py` のような scenes 内のクラスでは以下のように使用する。

```python
from ..core.audio.audio_catalog import BgmId, SeId

# シーン開始時に1回。既定でループする。
self._audio.play_bgm(BgmId.STAGE_01)

# 同じBGMでも先頭から再生したい場合。
self._audio.play_bgm(BgmId.STAGE_01, restart=True)

# 障害物破壊イベントが発生した瞬間に1回だけ鳴らす。
self._audio.play_se(SeId.OBSTACLE_BREAK)

# それぞれ独立して停止できる。
self._audio.stop_bgm()
self._audio.stop_se()
```

重要: `draw()` は毎フレーム呼ばれるので音を再生してはいけない。`update()` 内でも常に再生するのではなく、押下・状態変化の瞬間のみ呼ぶ。

```python
# InputFrame の pressed は「押した瞬間」だけTrue
if input_frame.action_pressed:
    self._audio.play_se(SeId.UI_DECIDE)
```

`GameScene.update()` は GameSession 更新の前後で障害物の状態を比較する。未処理→破壊の変化を検出したときだけ破壊SEとエフェクトを起動する。TimingResult.SUCCESSが次の判定まで保持されても音が連打されない。

## 3. BGM一覧

各Musicはメロディ、ベース、リズムの3パート。Music番号 * 3 から始まる3つのSoundを割り当てている。番号は0始まり。

| BgmId | Music番号 | 使用Sound番号 | ループ | 用途 |
|---|---:|---|---|---|
| TITLE | 0 | 0,1,2 | ○ | タイトル・そこから開く設定 |
| STAGE_SELECT | 1 | 3,4,5 | ○ | 選択画面 |
| STAGE_01 | 2 | 6,7,8 | ○ | Stage 1 |
| STAGE_02 | 3 | 9,10,11 | ○ | Stage 2（先行制作） |
| STAGE_03 | 4 | 12,13,14 | ○ | Stage 3（先行制作） |
| RESULT | 5 | 15,16,17 | ○ | 結果ジングル終了後 |
| GAME_CLEAR | 6 | 18,19,20 | × | クリアジングル |
| GAME_OVER | 7 | 21,22,23 | × | オーバージングル |

`STAGE_BGM` はステージID→BgmIdの対応表。初期状態はStage 1のみ公開済み。ステージエディタのSTAGE Inspectorで既存3曲を割り当て、ステージの公開後に本編で使用できる。ResultSceneはジングルが終了したかを `AudioManager.bgm_playing` で確認し、RESULTへ切り替える。

## 4. SE一覧

| SeId | Sound番号 | 優先度 | 用途 |
|---|---:|---:|---|
| UI_MOVE | 32 | 1 | カーソル |
| UI_DECIDE | 33 | 3 | 決定 |
| UI_CANCEL | 34 | 3 | 戻る |
| UI_ADJUST | 35 | 2 | 設定変更 |
| LAUNCH | 36 | 8 | 発射 |
| ACCELERATION | 37 | 6 | 加速単体（拡張用） |
| TIMING_START | 38 | 4 | 判定開始 |
| TIMING_SUCCESS | 39 | 7 | 成功単体（拡張用） |
| TIMING_FAILURE | 40 | 9 | 失敗 |
| OBSTACLE_BREAK | 41 | 10 | 破壊＋成功・加速 |
| GAME_CLEAR | 42 | 12 | クリア |
| GAME_OVER | 43 | 12 | ゲームオーバー |
| SCORE_COUNT | 44 | 2 | 延長日数が増加 |
| COUNTDOWN | 45 | 4 | カウントダウン（拡張用） |

SEは1チャンネル。再生中のSEより低優先度の音は再生を見送る（play_seの戻り値False）。同等以上なら先行音を上書きする。例えば成功音をスコア音で中断しない。複数の効果音を同時に鳴らす場合には、BGMチャンネルの再配分など設計変更が必要。

## 5. Pyxel Editorで曲・SEを編集する

```powershell
uv run --locked pyxel edit assets/game.pyxres
```

1. Sound Editorへ切り替える。
2. 編集したいSound番号を表から選ぶ。破壊音なら41。
3. 音符（ピッチ・休符）、音色、音量、エフェクト、Speedを編集する。
4. Soundの試聴で確認する。
5. BGMならMusic Editorで対象Music番号を選び、各チャンネルに並ぶSound番号を確認する。
6. 0〜2chをメロディ・ベース・リズムとし、3chは空のままにする。
7. 保存、ゲーム終了・再起動。実際に対象イベントを発生させて確認する。

Sound番号やMusic番号が同じならPythonソースを変更する必要はない。配置番号を変更した場合は `audio_catalog.py` の定義も更新する。

## 6. Pythonコードで音源を変更する

### A. 既存のIDを別番号へ割り当てる

`audio_catalog.py` 内の辞書の値を編集する。例えば新しいSound 46をEditorで制作済みなら：

```python
# SE_DEFINITIONS 内の OBSTACLE_BREAK の行
SeId.OBSTACLE_BREAK: SeDefinition(46, 10),
```

SEを再生している全シーンが自動でSound 46を使うようになる。priorityの10は従来と同じ。

### B. 音符を直接指定する

Pyxelの `Sound.set(notes, tones, volumes, effects, speed)` を使う。必ず `pyxel.init` と `pyxel.load` の後に実行する（先に書くとロード時に上書きされる）。

```python
import pyxel

pyxel.sounds[41].set(
    "c3 e3 g3 c4",  # 音符。ド、ミ、ソ、高いド
    "p",            # パルス波
    "7654",         # 各音の音量
    "f",            # フェードアウト
    6,              # 1音の長さ = 6/120秒
)
```

本プロジェクトで永続的に適用したい場合は `App.run()` の `self._resources.load(RESOURCE_FILE)` の直後で一度実行する（必要なら独立関数へ分離）。通常モードの変更をEditorへ保存したい場合は後述の生成手順を使う。

| 引数 | 書き方 |
|---|---|
| notes | c,d,e,f,g,a,b + オクターブ0〜4、#（シャープ）、-（フラット）、r（休符） |
| tones | t=三角波、s=矩形波、p=パルス波、n=ノイズ |
| volumes | 0〜7。0は無音、7は最大 |
| effects | n=なし、s=スライド、v=ビブラート、f=フェードアウト、h/qなども指定可能（本作では未使用） |
| speed | 小さいほど速い。120なら1音1秒、12なら1音0.1秒 |

音色・音量・効果の文字列が音符より短ければ繰り返して適用する。4音、speed=6なら約0.2秒。Soundには `set_notes`、`set_tones`、`set_volumes`、`set_effects` もある。

### C. Python楽譜を編集して素材を再生成する

`audio_content.py` の `MUSIC_SCORES` または `SE_SCORES` を編集し、以下を実行する。

```powershell
uv run --locked python tools/build_resources.py
```

**警告：このツールは画像も含めてgame.pyxresを全上書きする。Editorで手編集したデータはバックアップしておく。** EditorとPython生成元は自動同期しない。

画像を変更済みで音声だけコードから変更したい場合、A/Bの方法またはEditorで編集する。

### D. Musicをコードで組む

```python
# Sound 24〜26を使う新規曲（これらの番号は初期素材では未使用）
pyxel.sounds[24].set("c3 e3 g3 e3", "s", "5", "n", 15)
pyxel.sounds[25].set("c1 r g1 r", "t", "4", "n", 15)
pyxel.sounds[26].set("c1 r c1 r", "n", "2", "f", 15)
pyxel.musics[8].set([24], [25], [26], [])

# audio_catalog.py のBGM定義で例としてタイトルを Music 8 に変更:
# BgmId.TITLE: BgmDefinition(8),
```

1つのチャンネルに複数のSoundを並べることも可能（`[24, 27]`）。ループ時のずれを防ぐため、全パートの合計再生時間をそろえる。

### E. WAV/OGGを使う（任意の追加制作）

Pyxel 3.0.8はPCM音源も扱える。自分が制作した音声や、配布許可のある音声を使う。

```python
from pythonoriginalgame.config import PROJECT_ROOT

# 自分で配置した assets/audio/custom_break.wav を使用する例
path = PROJECT_ROOT / "assets" / "audio" / "custom_break.wav"
pyxel.sounds[41].pcm(str(path))
```

これは使用例であり、上記ファイルは本作に同梱していない。必ずファイルを配置し、読み込み後に設定する。Musicの1パートとしてOGGを使う場合は、Music内をそのPCMのSound番号1つ＋空チャンネルにすることも可能。PCM/MMLはpyxresへ通常音符データとして保存されないので、外部ファイルと読み込み設定をGit管理する。

## 7. Pyxel APIを直接使う場合

```python
pyxel.play(3, 41)                         # ch 3でSound 41を1回
pyxel.play(0, [0, 1], loop=True)          # ch 0でSound列を順にループ
pyxel.playm(0, loop=True)                 # Music 0をそのMusicのチャンネル定義で演奏
pyxel.stop(3)                            # ch 3だけ停止
pyxel.play_pos(3)                         # 再生位置。再生中でなければNone
```

本作内で直接play/playmを混在させると、AudioManagerの優先度やBGM状態管理を迂回してしまう。通常はAudioManager経由で呼び、上記は単独でPyxelを学ぶための例にする。

## 8. 音量

音量設定(%)を0〜1へ変換し、チャンネル個別のgainに掛け合わせる。

```text
BGM gain = 0.125 × (Master / 100) × (BGM / 100)
SE  gain = 0.125 × (Master / 100) × (SE / 100)
```

0.125は基準のチャンネルgain。音符に設定されたvolume（0〜7）とは別。再生中も変更が反映される。

```python
# 一時的なソース側の音量変更（0.0〜1.0）
self._audio.set_master_volume(0.5)
self._audio.set_bgm_volume(0.8)
self._audio.set_se_volume(1.0)
```

直接AudioManagerへ設定する変更はJSONへ保存されない。設定画面と永続データを一致させたい場合はSettingsManager経由で変更する。

音が出ないときは、Masterと対象カテゴリの音量、番号のSoundが空でないこと、ゲーム再起動、OSの音声出力を確認する。開発テスト環境ではオーディオデバイスがないため、実機での聴感・音量バランス調整は別途行う。
