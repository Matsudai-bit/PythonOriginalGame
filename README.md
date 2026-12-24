# NokiExtender

**迫りくる納期を、物理的に吹き飛ばせ！**

Python 3.14 / Pyxel で制作する、ゲーム開発を題材としたタイミングアクション。納期を発射し、期限や会議などの障害物を破壊しながら、飛距離に応じて納期を延長する。

このプロジェクトは授業課題用のゲーム開発基盤。Stage 1 のプレイ、スコアAPI、オリジナルドット絵・サウンド・演出、設定画面、マウスGUIのステージエディタを実装済み。Stage 2は3種類の入力練習用の未公開サンプル、Stage 3は未公開テンプレート。単押し・長押し・連打をエディタで設定できる。

## 1. 開発環境・起動

- Python 3.14（`.python-version`）
- uv（`uv.lock` で依存バージョンを固定）
- Pyxel 3.0.8
- FastAPI / Pydantic / Uvicorn / SQLite（標準ライブラリ）

Windows PowerShell などでリポジトリのルートへ移動し、次を実行する。

```powershell
uv python install 3.14
uv sync --locked
uv run --locked pythonoriginalgame
```

モジュール指定でも起動できる。

```powershell
uv run --locked python -m pythonoriginalgame
```

個々の .py ファイルを直接実行せず、上記のコマンドを使う（srcレイアウトと相対importのため）。

### スコアサーバー

別ターミナルで起動する。サーバーがなくてもゲームはプレイ可能。

```powershell
uv run --locked uvicorn pythonoriginalgame.score_api.main:app --host 127.0.0.1 --port 8000
```

- Swagger UI: http://127.0.0.1:8000/docs
- スコア取得例: http://127.0.0.1:8000/api/scores?stage_id=1&limit=10
- DBは `runtime_data/scores.db` を自動作成する（Git管理外）。
- ローカル授業課題用。外部公開・認証・不正スコア防止は未実装。

## 2. 操作

| 場面 | キー | 動作 |
|---|---|---|
| タイトル | ↑↓ / W,S | START / SETTINGS / STAGE EDITOR / EXIT 選択 |
| メニュー共通 | Space | 決定 |
| ステージ選択 | ←→ / A,D | ステージ選択 |
| ステージ選択 | Space | 公開済みステージを開始 |
| インゲーム | Space | 発射 / タイミング入力 |
| インゲーム | Esc | ポーズ |
| インゲーム | F3 | デバッグ情報 |
| ポーズ | ↑↓ / W,S、Space | 再開 / 設定 / ステージ選択 |
| ポーズ | Esc | 再開 |
| 設定 | ↑↓ / W,S | 項目選択 |
| 設定 | ←→ / A,D | 値の変更 |
| 設定 | Space | フルスクリーン切替・リセット・Back |
| 設定 | Esc | 呼出元に戻る |
| リザルト | Space / Esc | ステージ選択 / タイトル |
| 通常画面 | Q | 終了 |
| エディタ | マウス / Esc | 制作操作 / タイトルへ戻る |

### ギミックの入力方式

| 種類 | 操作 | 成功条件 |
|---|---|---|
| TAP（単押し） | Spaceを押す | 円が緑になった瞬間に押す |
| HOLD（長押し） | 受付開始後にSpaceを押し続け、離す | 指定秒数以上保持し、緑の円で解放 |
| RAPID（連打） | Spaceを繰り返し押す | 障害物を通過するまでに指定回数押す |

押しっぱなしでは連打回数は増えない。HOLDは早く離すと失敗、受付前の押しっぱなしは保持開始として扱わない。成功するとロケット噴射で加速、失敗すると速度が減少して納期が落下する。納期のすぐ上に速度＝HPゲージを表示し、60%以下で黄、30%以下で赤になる。最低速度でHPは空、ゲームオーバー。

## ステージエディタ（STAGE EDITOR）

タイトルで **STAGE EDITOR** を選択する。512×288の専用GUIを表示し、マウスでギミックを配置・編集できる。

![ステージエディタ（旧レイアウトの参考画像）](docs/images/stage_editor.png)

1. STAGESからStage 1〜3を選ぶか、NEW / COPYで制作を開始。
2. タイムラインの種類別レーンをクリックし、+ADDでギミックを配置。またはレーン名から直接ドラッグ＆ドロップ。
3. マーカーをドラッグし、INSPECTORでTAP / HOLD / RAPID、距離・加速量・失敗速度減少・判定半径・最低保持秒数・連打回数などを調整。
4. FULL TEST（全体）/ ONE TEST（選択ギミック）/ SIMULATE（自動実行）で確認。
5. SAVEで下書き、PUBLISHで公開ステージへ反映。通常のSTARTから公開ステージをプレイできる。

下部スクロールバーのつまみを左クリックで押したまま左右へドラッグできる。FITでは全体表示のためスクロールしないので、先に「+」やホイールで拡大する。空きレーンまたは目盛上の左ドラッグで黄色いプレイヘッドを移動、中ボタンドラッグで表示範囲を移動できる。

Undo/Redo、複数選択、複製、スナップ、ズーム、スクロール、3種類のプリセット、配置検証、未保存確認、1世代バックアップを搭載。テストプレイでスコアは登録しない。

- 公開ステージ: `assets/stages/stage_XX.json`（Git管理対象）
- 下書き・バックアップ: `runtime_data/stages/`（Git管理外）
- [エディタ操作マニュアル](docs/stage_editor_reference.md)
- [ステージJSON仕様書](docs/stage_json_reference.md)
- [ステージエディタ実装設計](docs/stage_editor_architecture.md)

## 3. 実装済みのリソース

`assets/game.pyxres` に、独自制作の画像・音声をまとめて保存している。ゲームの起動時に自動で読み込む。

| 分類 | 内容 |
|---|---|
| キャラクター | 「納期」ドット絵、飛行差分、残像 |
| 障害物 | 上司確認・定例会議・仕様期限・修正指示 |
| 背景 | オフィス、雲、遠景・近景の街並み |
| UI | タイトルロゴ、ステージアイコン、ボタン、キー、音声・設定、成功/失敗アイコン |
| BGM | タイトル・セレクト・Stage 1〜3・リザルト・クリア/オーバージングル（計8曲） |
| SE | UI操作、発射、加速、判定開始/成功/失敗、破壊、クリア/オーバー、カウント等（14種） |
| 演出 | 噴射・衝撃波・残像、傾き・落下・失速煙・速度線、HPゲージ、判定/スコア/画面遷移、クリア・墜落 |

Stage 2・3の音源とアイコンは先行制作済み。加速・判定成功の個別SEとカウントダウンは今後の拡張でも使える素材。現状の障害物成功時は、破壊と加速・成功音を1つにまとめたSEを鳴らす。

### Pyxel Editorで画像・音声を変更

ゲームを閉じてから次のコマンドで開く。

```powershell
uv run --locked pyxel edit assets/game.pyxres
```

Image / Sound / Music を編集し、保存してゲームを再起動する。素材配置の詳細は[画像リファレンス](docs/resource_reference.md)、音番号は[音声リファレンス](docs/audio_reference.md)を参照。

**注意**: 次の生成コマンドは、初期素材を再生成して `assets/game.pyxres` 全体を上書きする。Editorで編集した内容を残したい場合は実行しない。必ずバックアップしてから実行する。

```powershell
uv run --locked python tools/build_resources.py
```

## 4. 音を鳴らす方法（重要）

本作では各シーンに共有の `AudioManager` を渡している。シーン内ではSound番号を直接書かず、識別子を利用する。

```python
from ..core.audio.audio_catalog import BgmId, SeId

# シーンの on_enter() などで1回実行
self._audio.play_bgm(BgmId.STAGE_01)

# 入力成功などのイベント発生時に1回実行
self._audio.play_se(SeId.OBSTACLE_BREAK)
```

`core/audio/audio_catalog.py` の `BGM_DEFINITIONS` / `SE_DEFINITIONS` で対応する番号を変更できる。音符や音色そのものの編集はEditorまたは `audio_content.py` と生成ツールを使う。

```python
# Pyxel.init とリソース読み込み後、音源をPythonで直接差し替える例
# Sound 41 は障害物破壊SE。音符、音色、音量、効果、速度の順。
pyxel.sounds[41].set("c3 e3 g3 c4", "p", "7654", "f", 6)
```

BGMは0〜2ch、SEは3chを使用する。個別の音量と優先度はAudioManagerが管理する。音声の詳細、全ID、音源差し替え、WAV/OGGの利用、再生停止方法は **[音声リファレンス](docs/audio_reference.md)** に記載。

## 5. テクスチャ（画像）の読み込みと描画（重要）

Pyxelでは、UnityのTexture2DやSprite Atlasに近い **画像バンク** の一部を取り出して描画する。初期化直後の `ResourceManager.load()` で `game.pyxres` を一括読み込みする。

```python
from ..core.resources.sprite_catalog import SpriteId

# draw() の中で、納期のスプライトを画面座標(20, 40)へ描画
self._resources.draw_sprite(SpriteId.DEADLINE, 20, 40)
self._resources.draw_sprite(SpriteId.DEADLINE, 80, 40, flip_x=True)
```

直接PyxelのAPIを使うと同等の描画は次のとおり。

```python
# 画面X,Y, 画像バンク, 素材のU,V, 幅, 高さ, 透明色
pyxel.blt(20, 40, 0, 0, 0, 36, 22, 0)
```

画像の座標は `core/resources/sprite_catalog.py` に集約。PNGの追加・画像バンク・パレット・透明色・描画範囲・アニメーション・素材IDの追加は **[画像リファレンス](docs/resource_reference.md)** を参照。

## 6. 設定画面

タイトルのSETTINGS、またはプレイ中Esc→SETTINGSでアクセスできる。

| 設定 | 選択範囲 / 初期値 | 反映 |
|---|---|---|
| 画面倍率 | 1〜5倍 / 3倍 | ゲーム再起動後 |
| フルスクリーン | ON/OFF / OFF | 即時 |
| Master | 0〜100% / 80% | 即時 |
| BGM | 0〜100% / 80% | 即時 |
| SE | 0〜100% / 100% | 即時 |

論理解像度は256×144のまま維持する。倍率変更はPyxel 3.0.8の起動引数 `display_scale` を使うため、再起動後に反映する。フルスクリーンと音量は実行中に変更可能。変更は `runtime_data/settings.json` に自動保存される（Git管理外）。Reset settingsで初期値に戻せる。ポーズ中はゲーム進行・距離・判定・演出が停止し、BGMは継続する。

## 7. 拡張する際の主なファイル

パスは `src/pythonoriginalgame/` からの相対パス。

| ファイル | 役割 |
|---|---|
| config.py | 論理解像度、FPS、飛行・判定パラメータ |
| core/resources/sprite_catalog.py | 画像バンク、素材ID、描画範囲 |
| core/resource_manager.py | 素材の読み込み、描画、フォント |
| core/audio/audio_catalog.py | BGM・SE ID、音源番号・優先度 |
| core/audio/audio_content.py | 音符・音色の元データ |
| core/audio/audio_manager.py | 再生・停止・音量、チャンネル管理 |
| core/settings/ | 設定データ・保存・反映 |
| core/effects/effect_manager.py | パーティクルと演出 |
| assets/stages/*.json（リポジトリ直下） | 公開ステージの配置とパラメータ |
| data/stage_data.py / obstacle_data.py | ステージ・ギミックのデータ型 |
| data/stage_repository.py / stage_json.py | JSON読み込み・下書き・公開 |
| editor/ / scenes/stage_editor_scene.py | 編集モデル・GUI・テスト実行 |
| gameplay/timing/timing_pattern.py | 単押し・長押し・連打の判定クラス |
| core/effects/flight_presentation.py | 速度とイベントに応じた表示状態・位置・傾き |
| scenes/ | UI、描画、シーン単位の処理 |
| score_api/ | API、DB |

## 8. 残りのゲーム制作

- Stage 2の練習サンプルの調整・公開、Stage 3の制作
- 実プレイでの判定・音量・演出・難易度の調整

Stage 1の配置と成功時の加速量は維持している。旧JSONにも既定の失敗ペナルティ（速度20）を適用するため、ミス時の難易度は従来より高い。必要ならMiss lossを0にすると旧仕様の失敗速度に戻せる。ステージとギミックのパラメータはJSONから変更できる。

## 9. テスト

今回の変更は作業環境切断のため未実行。マージ前に以下のテストと実機操作を確認すること。

```powershell
uv run --locked python -m unittest discover -s tests -v
uv run --locked python tests/smoke_pyxel.py
uv run --locked python tests/smoke_stage_editor.py
uv run --locked python -m compileall -q src tests tools
```

上記コマンドでゲームロジック・シーン・HTTP・設定保存・音量/優先度・実Pyxelのヘッドレス描画（クリア/オーバー含む）・ステージエディタの操作・JSON保存・テスト復帰を確認する。新しい入力方式・速度ペナルティ・演出状態・マウスドラッグの検証ケースを追加した。実機のウィンドウ・フルスクリーン・音の聴感はWindows環境で確認してほしい。

## 10. 解説資料

- **[ステージエディタ操作マニュアル](docs/stage_editor_reference.md)**
- [ステージJSON仕様](docs/stage_json_reference.md)
- [ステージエディタ実装設計](docs/stage_editor_architecture.md)

- **[音声リファレンス（効果音・BGM）](docs/audio_reference.md)**
- **[画像リファレンス（テクスチャ・Pyxel Editor）](docs/resource_reference.md)**
- [設定画面・ポーズの設計](docs/settings_reference.md)
- [エフェクト・アニメーション設計](docs/effect_reference.md)
- [全体設計・クラス責務](docs/architecture.md)
- [Python版コーディング規約](docs/coding_conventions.md)
- [Pyxel・Python・API機能リファレンス](docs/pyxel_reference.md)
- [機能追加・調整ガイド](docs/implementation_guide.md)
- [アセットフォルダ](assets/README.md)
- [企画書](project/企画書.md)
