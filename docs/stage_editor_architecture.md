# ステージエディタ実装設計

## フォルダと責務

```text
src/pythonoriginalgame/
├── app.py
├── data/
│   ├── stage_data.py
│   ├── obstacle_data.py
│   ├── stage_json.py
│   ├── stage_repository.py
│   └── stage_validation.py
├── editor/
│   ├── gui.py
│   ├── stage_document.py
│   └── test_play.py
├── scenes/
│   ├── stage_editor_scene.py
│   ├── stage_select_scene.py
│   └── game_scene.py
└── gameplay/
    ├── game_session.py
    ├── flight/flight_controller.py
    ├── stage/stage_manager.py
    └── timing/timing_controller.py
```

| クラス・モジュール | 責務 |
|---|---|
| StageEditorScene | 入力・GUI表示、他のクラスとシーン遷移の接続 |
| Button / Rect | ボタンの表示、マウスヒット領域 |
| StageDocument | 編集中のデータ、選択、操作履歴 |
| StageRepository | 自動発見・読み込み・下書き保存・公開・バックアップ |
| stage_json | JSONの変換、型・バージョン検証 |
| stage_validation | ゲームとしての配置や値の検証 |
| Simulation | 成功入力と無入力の非描画試行 |
| GameSession | 本編とテスト共通のゲーム進行 |
| TimingController | 現在のギミック固有の判定設定を処理 |
| FlightController | ステージごとの飛行速度とギミック個別の加速量 |

```mermaid
flowchart LR
    A[App] --> E[StageEditorScene]
    E --> D[StageDocument]
    E --> R[StageRepository]
    D --> V[共通Validation]
    R --> J[JSON変換]
    R --> Draft[(下書き)]
    R --> Public[(公開JSON)]
    Select[StageSelectScene] --> R
    E --> Test[GameSession / Simulation]
    Select --> Game[GameScene]
    Game --> Test
    Test --> V
```

## 1. PyxelでGUIを構成する

Pyxelに一般的なデスクトップGUIのInspectorやButtonは標準でないため、図形描画とマウス入力から小さなGUI部品を作っている。

```python
# エディタ用のRectで描画範囲とクリック判定を共通化
rect = Rect(82, 6, 36, 15)
button = Button(rect, "SAVE", self._save)
button.draw(mouse_x, mouse_y)
if frame.mouse_pressed and rect.contains(mouse_x, mouse_y):
    button.action()
```

実装は `gui.py` へまとめた。StageEditorSceneの `_buttons()` が現在のドキュメントに合わせたボタン一覧を返す。描画とクリックで同じ矩形定義を使うため、表示されているボタンと操作範囲がずれない。

`InputManager.capture()` でPyxelの `mouse_x` / `mouse_y`、`btnp(MOUSE_BUTTON_LEFT)`、`btn`、`btnr`、`mouse_wheel`、`input_text` 等を取得し、InputFrameへ格納する。ゲーム側は従来のSpaceなどの入力を維持する。

テキスト編集や公開確認はモーダルダイアログとして扱い、表示中は背後のGUI入力を処理しない。

```python
# Editorに入るときだけ論理解像度とマウス表示を切り替える
pyxel.resize(512, 288)
pyxel.mouse(True)
# 出るとき
pyxel.mouse(False)
pyxel.resize(256, 144)
```

現在のウィンドウ倍率設定自体を変更する処理ではない。実際のウィンドウサイズ・整数スケールはOSとPyxelに依存する。

## 2. 距離⇔画面座標の変換

タイムラインの左端に対応する距離をoffset、表示する総距離をspanとする。表示領域をPlotと呼ぶ。

```python
# ワールド距離から画面Xへ
screen_x = plot_x + (distance - offset) / span * plot_width
# マウスXから配置距離へ
distance = offset + (mouse_x - plot_x) / plot_width * span
```

- Zoom: spanを変える。
- Scroll: offsetを変える。
- Snap: 距離を10刻みに丸める。
- 複数ドラッグ: 移動開始時の全選択位置に同じdeltaを加える。
- `pyxel.clip(x, y, w, h)`：タイムライン・簡易プレビューの外に描画しない。処理後は `pyxel.clip()` で解除する。

判定開始位置はdistance - approach_distance。TAP/HOLDの緑の成功区間では、円の補間式を逆算して距離を求める。RAPIDは受付全体が緑になる。

```text
ratio = (radius - min_radius) / (max_radius - min_radius)
remaining = approach_distance × ratio
absolute_distance = gimmick_distance - remaining
```

目標半径±許容値をそれぞれ逆変換する。実際の入力判定と同じパラメータを使うため難易度比較に利用できる。

## 3. 編集状態とUndo/Redo

ステージ・ギミック設定はfrozen dataclassのままとした。編集は `dataclasses.replace` で新しいインスタンスを作成する。

```python
new_stage = replace(old_stage, goal_distance=900)
document.apply(new_stage)
```

変更前のStageDataを履歴に保持する。ギミックの選択は配列のインデックスではなくIDで管理するため、距離や種類の変更・ソート後も選択が維持される。Undo時は履歴から前状態を取得、Redo時は取り消した状態を復元する。

ドラッグ中は毎フレーム履歴を作らず、開始時の状態を保持する。解放時に差があれば1回の変更として確定する。

ドラッグ中はマーカー移動・スクロールバー・プレイヘッド・中ボタンの表示移動を別々の状態として扱う。スクロールバーは押下位置とつまみ左端の差を保持し、描画と操作で同じつまみ計算を使う。

## 4. 本編とテストのデータ連携

従来のSTAGES定数を廃止し、StageRepository.game_stages()から公開済みJSONを読み込む。本編の選択画面は3件ごとにページ表示する。ファイル数を増やすためにソースを変更しなくてよい。

GameSessionにはStageDataからFlightParametersを渡す。TimingController.begin()には、そのギミックのTimingParametersを渡す。次のギミックの受付開始距離は前のギミックの設定ではなく対象ギミック自身の値を使用する。破壊成功時には個別のboost_speedを使う。

テストではAppがGameSceneへ新規GameSessionを渡す。通常のゲームと描画・入力・演出を共用するが、結果コールバックはResultSceneやScoreServiceではなく元のStageEditorSceneを指す。

```mermaid
stateDiagram-v2
    Title --> Editor: STAGE EDITOR
    Editor --> TestGame: FULL TEST / ONE TEST
    TestGame --> Editor: 終了 またはポーズからEDITOR
    Editor --> Title: BACK / Esc
    Title --> StageSelect: START
    StageSelect --> Game: 公開ステージ
    Game --> Result
```

Testプレイ開始時には同じStageDataのスナップショットを使い、編集データの破壊状態などを変更しない。単体テストの場合は選択ギミックだけを含む一時ステージを構築する。テスト後に同じエディタインスタンスへ戻るため編集中の内容と履歴を失わない。

## 5. 追加開発の入口

- ギミック種類追加：ObstacleType、ゲーム側のSprite対応、エディタのKINDS/KIND_COLORS/KIND_SPRITESを追加。
- 入力方式追加：TimingPatternの実装、stage_validationの対応、Inspectorで選択できるように変更。
- ステージパラメータを増やす：StageData/FlightParameters/必要な設定型、JSON変換、検証、Inspector、ゲーム側の適用をセットで更新。
- プリセット：stage_document.pyのPRESETSを追加。
- 新規の音源・画像そのものを制作する場合は既存の[audio_reference](audio_reference.md)・[resource_reference](resource_reference.md)を参照。

## 6. テスト

```powershell
uv run --locked python -m unittest discover -s tests -v
uv run --locked python tests/smoke_pyxel.py
uv run --locked python tests/smoke_stage_editor.py
uv run --locked python -m compileall -q src tests tools
```

ユニットテストはJSON変換・非有限値・重複範囲・公開分離・バックアップ・個別判定・複数ドラッグ・Undo/Redo・シミュレーションを検証する。GUIのヘッドレステストは実Pyxelの描画とresizeで、マウス操作の入力フレームを使って保存・公開・単体テスト・復帰・タイトルへ戻る動作を確認する。

実機Windowsのマウス操作、ネイティブウィンドウの表示倍率、音声出力は手動確認が必要。
