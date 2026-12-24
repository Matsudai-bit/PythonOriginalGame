# NokiExtender 基盤設計書

## 目的と実装範囲

授業で扱った uv（第1〜2回）、FastAPI・Pydantic・SQLite（第3〜6回）、Pyxel（第8〜10回）を用い、ゲームの1周とスコア管理までを接続する。完成品や過度なエンジン抽象化ではなく、クラスの責務を理解し、自分で仕様を追加できる構成を目指す。

既存Gitのパッケージ名 `pythonoriginalgame` と起動エントリを保存した。サーバーもその下の `score_api` にまとめ、1つのuvプロジェクトからゲーム・サーバーを別プロセスで起動する。

## フォルダ構造

```text
PythonOriginalGame/
├── assets/                    # game.pyxres（画像・BGM・SE）、フォント
├── docs/                      # 学習・設計・使用手順
├── project/                   # 既存の企画書
├── src/pythonoriginalgame/
│   ├── __init__.py            # main()
│   ├── __main__.py            # モジュール実行
│   ├── app.py                 # エントリ、ゲームループ、画面生成
│   ├── config.py              # 共通パラメータ
│   ├── core/                  # 入力・シーン・素材・共通描画
│   │   ├── audio/            # 音源ID・音符・音声の再生
│   │   ├── resources/        # スプライト定義
│   │   ├── effects/          # パーティクル
│   │   └── settings/         # 設定保存と反映
│   ├── editor/                # 編集モデル、GUI部品、テスト・シミュレーション
│   ├── scenes/                # タイトル、選択、ゲーム、リザルト、設定、ポーズ、エディタ
│   ├── data/                  # 変更しない設定・結果データ
│   ├── gameplay/              # ゲームロジック（Pyxel非依存）
│   │   ├── game_session.py
│   │   ├── flight/
│   │   ├── obstacle/
│   │   ├── timing/
│   │   ├── stage/
│   │   └── score/
│   ├── network/               # APIクライアント、通信ワーカー
│   └── score_api/             # FastAPI、モデル、DB
├── tools/build_resources.py  # 初期リソースの再生成
├── tests/
├── pyproject.toml
└── uv.lock
```

## 全体構成

```mermaid
flowchart TD
    A[App]
    P[Pyxel]
    I[InputManager]
    SM[SceneManager]
    T[TitleScene]
    S[StageSelectScene]
    G[GameScene]
    R[ResultScene]
    SE[SettingsScene]
    AU[AudioManager]
    RE[ResourceManager]
    SMG[SettingsManager]
    PM[PauseMenu]
    EF[EffectManager]
    GS[GameSession]
    F[FlightController]
    O[ObstacleManager]
    TM[TimingController]
    ST[StageManager]
    SC[ScoreManager]
    NS[ScoreService]
    NC[ScoreApiClient]
    API[FastAPI]
    DB[(SQLite)]
    P -->|update / draw| A
    A --> I
    A --> SM
    SM --> T & S & G & R & SE
    A --> AU & RE & SMG
    SE --> SMG
    SMG --> AU
    G --> PM & EF
    R --> EF
    G --> GS
    GS --> F & O & TM & ST & SC
    S --> NS
    R --> NS
    NS --> NC
    NC -->|HTTP| API
    API --> DB
```

- App がシーンの生成と依存関係の接続を担当する。シーン同士は直接 import しない。
- GameSession はプレイ中の処理順序だけを調整し、各コンポーネントが固有のルールを実行する。
- Pyxelの関数は App・core・scenes・editor/gui に限定。GameSession以下のゲームロジックは描画なしでテストできる。
- APIクライアントとAPIサーバーはHTTPでのみ接続。クライアントはサーバーの内部DBへ直接触れない。

## クラス責務

| クラス | 管理するもの | 管理しないもの |
|---|---|---|
| App | 初期化、シーン生成、ゲームループ | 判定・ゲームバランス |
| InputManager | 入力の取得 | 入力後のゲーム処理 |
| InputFrame | 1フレームの入力情報 | キー操作の実行 |
| Scene | ライフサイクル共通定義 | 具体的な画面 |
| SceneManager | 現在・次のシーン | ゲーム進行 |
| ResourceManager | pyxres、フォント、ID指定で描画 | 素材作成 |
| AudioManager | 音源の再生・停止、音量と優先度 | シーンの意思決定 |
| SettingsManager | 設定・更新・反映・保存の窓口 | UI描画 |
| SettingsRepository | 設定JSONの読み書き | 表示・音量の操作 |
| DisplayManager | フルスクリーン切り替え | 内部解像度とゲーム座標 |
| SettingsScene | 設定画面 | 設定の保存方法 |
| PauseMenu | 停止中の入力・メニュー | GameSessionの進行 |
| EffectManager | 見た目の粒子の寿命、描画 | ゲーム判定 |
| TitleScene | タイトル表示と開始操作 | ステージの内容 |
| StageSelectScene | 選択、記録表示 | 飛行制御 |
| GameScene | 入力伝達、ワールド→スクリーン変換、描画 | ゲームの判定 |
| GameSession | 1プレイの進行とコンポジション | Pyxel、HTTP |
| FlightController | 速度と飛行距離 | 障害物、入力判定 |
| Obstacle / ObstacleManager | 障害物状態、処理対象、破壊数 | 飛行 |
| TimingController | 判定開始、円の半径、終了判定 | 加減速 |
| TimingPattern / SinglePressPattern | 入力パターン固有の判定 | 障害物リスト |
| StageManager | ステージ設定検証・ゴール | シーン |
| ScoreManager | 距離から日数への換算 | 保存 |
| ResultScene | 結果表示と通信予約 | スコア再計算 |
| ScoreService | 通信スレッド、Future | 描画 |
| ScoreApiClient | HTTPリクエスト、レスポンス検証 | SQLite |
| ScoreDatabase | テーブル作成、登録・取得 | HTTP |

## シーンと状態

```mermaid
stateDiagram-v2
    [*] --> Title
    Title --> StageSelect: START
    Title --> Settings: SETTINGS
    Settings --> Title: Back / Esc
    StageSelect --> Title: Esc
    StageSelect --> Game: Space / playable
    Game --> Pause: Esc
    Pause --> Game: Resume / Esc
    Pause --> PauseSettings: SETTINGS
    PauseSettings --> Pause: Back / Esc
    Pause --> StageSelect: STAGE SELECT (中断、未登録)
    Game --> Result: CLEAR / GAME OVER
    Result --> StageSelect: Space
    Result --> Title: Esc
```

SceneManager は `request()` を受けても即時に切り替えない。現在の `update()` が完了してから `on_exit()` →次の `on_enter()` を呼ぶ。そのフレームの入力を遷移先へ使い回さないため、決定キーが即座に発射キーとして処理されない。

タイトルからの設定はSceneManagerで遷移する。ポーズから設定を開く場合はGameSceneがそのまま保持され、内部メニューだけを切り替える。ポーズ中はGameSessionとエフェクトの更新を停止し、BGMは継続する。

GameSession は別の状態（READY / FLYING / FINISHED）を管理する。READYのSpaceで発射し、FLYING中に判定処理を行い、FINISHEDで変更不可能な GameResult を生成する。

## 1フレームの更新順序

1. App が InputManager.capture() を呼ぶ。
2. 通常時のみ GameScene が GameSession.update() へ入力情報と固定フレーム時間を渡す。
3. READY なら発射のみ。FLYING なら、前回描画と同じ半径で入力判定する。
4. 成功なら現在障害物を破壊してブースト、失敗なら個別の速度ペナルティを一度だけ適用する。
5. 減速、距離更新を行う。
6. 障害物を通過した場合は失敗とし、次の障害物に接近すると新規判定円を準備する。
7. ゴール到達 → 速度不足の順で終了条件を確認する。
8. GameScene が更新前後の状態変化に基づき、音・エフェクトを一度だけ再生する。SceneManager が遷移を反映する。次の draw で現在の画面を表示する。

## 飛行・入力判定の仮仕様

- 横方向の1次元飛行。画面上の納期は固定し、ワールド距離と飛行距離の差を障害物の画面座標にする。
- 速度は距離/秒、減速度は距離/秒²。固定60フレーム/秒で `dt = 1 / FPS`。
- `v = max(0, v - deceleration * dt)`、`distance += v * dt`。
- 障害物への残り距離を接近開始距離で除算し、0〜1に丸める。
- `radius = min_radius + (max_radius - min_radius) * ratio`。近づくと大きい円が小さくなる。
- 目標半径との差の絶対値が許容値以内で Space を押したとき成功。範囲外の押下は即失敗、入力しないまま通過も失敗。
- 成功時のみ破壊数と速度を加算する。失敗した障害物は赤色のまま通過する。ギミックごとのmiss_penalty（既定20）を一度だけ適用する。
- 判定対象は1個ずつ。検証用ステージでは接近距離と同じ100以上の間隔を要求する。
- ゴールを越えた場合、スコア用距離はゴール値でクランプする。スコアは1日分の距離で割り小数点以下切り捨て。
- 円の縮小を基本形とし、単押しは成功円で押下、長押しは最低時間保持して成功円で解放、連打は受付範囲内で指定回数押下する。

いずれも config.py で調整可能な仮仕様であり、最終ゲームバランスではない。

## スコア管理・API

- ResultScene.on_enter() で1回だけ POST を予約し、登録後 GET を行う。
- StageSelectScene.on_enter() と選択した実装済みステージが変化したとき GET を予約する。
- 通信は ThreadPoolExecutor の1ワーカーで実行し、Scene.update() は Future.done() で完了を確認する。描画や入力処理を通信で待機させない。
- 失敗時はゲーム進行を止めない。POSTの自動再送は重複登録を避けるために行わない。
- SQLiteでは1リクエスト中に接続を開閉し、パラメータ化SQLを利用する。ステージ単位の降順検索にインデックスを作る。

| メソッド | パス | リクエスト | 成功レスポンス |
|---|---|---|---|
| POST | /api/scores | JSON {stage_id:int, score:int} | 201 {success:bool, message:str} |
| GET | /api/scores | stage_id:int, limit:int=10 | 200 {success:bool, stage_id:int, scores:list[int]} |

不正な値・欠落はFastAPI標準の422応答。登録がない場合のGETは `scores: []`。ランキングの上位4件を画面に表示しているが、取得は標準10件。スコア重複時も個別プレイとして保存する。

**設計の対象外**: 認証・不正対策・ネットワーク公開・永続的なオフラインスコア同期・最終的な素材/音量/難易度調整・ステージ2の難易度調整とステージ3の制作。


## リソース・設定・演出の詳細

- [音声](audio_reference.md)
- [画像](resource_reference.md)
- [設定](settings_reference.md)
- [演出](effect_reference.md)

## ステージ制作・JSON化（追加実装）

本編のステージ一覧は `StageRepository.game_stages()` を使用し、assets/stagesの公開JSONを読み込む。エディタは下書きディレクトリを優先する。全体の飛行パラメータと個別ギミックの加速・判定設定は、GameSessionで実際に適用する。StageData / ObstacleDataの不変性は維持し、編集時は新しいデータへ置き換える。

- [エディタ操作マニュアル](stage_editor_reference.md)
- [JSON仕様](stage_json_reference.md)
- [クラス設計とシーン遷移](stage_editor_architecture.md)
