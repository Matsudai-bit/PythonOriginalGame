# 設定画面・ポーズの設計

## 設定項目と保存

タイトルまたはポーズから同じSettingsSceneを生成する。ゲームの起動には再起動が必要な項目があるが、設定値は変更操作ごとに保存する。

| 項目 | データ | 値 |
|---|---|---|
| Screen size | DisplaySettings.screen_scale | 1〜5、初期3 |
| Fullscreen | DisplaySettings.fullscreen | bool、初期False |
| Master | AudioSettings.master_volume | 0〜100、初期80 |
| BGM | AudioSettings.bgm_volume | 0〜100、初期80 |
| SE | AudioSettings.se_volume | 0〜100、初期100 |

`runtime_data/settings.json` を自動管理する（Git管理外）。

```json
{
  "display": {
    "screen_scale": 3,
    "fullscreen": false
  },
  "audio": {
    "master_volume": 80,
    "bgm_volume": 80,
    "se_volume": 100
  }
}
```

初回起動時、ファイルがなければ既定値を取得する。変更時に保存される。
破損・不正な型・範囲外データは既定値に戻す。一時ファイルに書き込んで置き換えるため、途中で不完全なJSONになる危険を減らしている。書き込みに失敗した場合は画面にSAVE FAILEDを表示し、現在起動中の設定のみを維持する。次の変更やResetで再試行する。

## クラスの責務

- GameSettings / DisplaySettings / AudioSettings：不変の設定データ（frozen dataclass）。
- SettingsRepository：JSONロード・検証・保存のみ。
- SettingsManager：設定変更の窓口。音量と表示を変更後、保存する。
- DisplayManager：画面のフルスクリーン切替と起動時倍率の保持。
- SettingsScene：入力・描画。設定の値はSettingsManagerから取得。
- PauseMenu：ポーズ中のメニュー入力と描画。

```mermaid
flowchart LR
    U[SettingsScene] --> M[SettingsManager]
    M --> G[GameSettings]
    M --> R[SettingsRepository]
    R --> J[(settings.json)]
    M --> A[AudioManager]
    M --> D[DisplayManager]
    D --> P[Pyxel]
```

## Pythonから変更する方法

```python
# Sceneの中から、同じ SettingsManager インスタンスを利用する例。
self._settings.change_scale(1)               # 倍率を1増やす
self._settings.toggle_fullscreen()           # ON/OFFを反転
self._settings.change_volume("bgm_volume", -10)  # BGMを10%ポイント下げる
self._settings.reset()                       # 全設定を初期値へ戻す
```

`dataclasses.replace` を使って既存の不変データから、指定した項目だけ変更した新しいインスタンスを作成する。C#のread-only設定値を更新する窓口に近い考え方。

## 画面倍率と論理解像度を分ける理由

内部描画サイズは256×144。ウィンドウ倍率だけを変更する。

| 倍率 | 表示サイズ(px) |
|---|---|
| 1x | 256×144 |
| 2x | 512×288 |
| 3x | 768×432 |
| 4x | 1024×576 |
| 5x | 1280×720 |

Pyxel 3.0.8では `pyxel.init(..., display_scale=倍率)` が起動時の倍率を指定する。`pyxel.resize` は内部のスクリーンサイズを変えるものであり、倍率変更とは別物。ゲームロジックやUI座標が崩れないようにresizeは使用しない。倍率は保存して次の起動時に適用し、その場で再起動を促す表示を出す。

`pyxel.fullscreen(True/False)` でフルスクリーンは即時切り替え可能。`pyxel.integer_scale(True)` で整数倍描画を採用している。モニター・OSによって余白や実際のウィンドウの大きさが変わる場合がある。

## ポーズ

```mermaid
stateDiagram-v2
    [*] --> Game
    Game --> Pause: Esc
    Pause --> Game: Resume / Esc
    Pause --> Settings: Settings
    Settings --> Pause: Back / Esc
    Pause --> StageSelect: Stage Select
```

ポーズ中のGameScene.updateはGameSession.updateへ進まず、PauseMenu（またはSettingsScene）だけに入力を渡してreturnする。GameSessionを破棄しないので速度、距離、タイミングの半径、障害物状態を保持できる。アニメーションと粒子も更新されない。BGMを継続して音量設定をその場で確認できる。

Stage Selectによる中断はスコア登録しない。スコアは完了したゲームのResultScene到達時だけ登録する。
