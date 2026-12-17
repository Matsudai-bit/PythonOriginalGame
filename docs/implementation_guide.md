# 実装・調整ガイド

## 1. 最初に確認すること

1. READMEのセットアップを行う。
2. サーバーを起動せずに、タイトル→ステージセレクト→発射→ゲームオーバーを確認する。
3. 円の色が緑になる瞬間にSpaceを押し、障害物4個を破壊してStage 1をクリアする。
4. F3で障害物までの距離と現在の半径を確認する。
5. APIを起動し、Swagger UIでPOST/GETを試す。次にゲームを1回終了し、リザルトの記録が保存されるか確認する。
6. タイトルのSETTINGSとプレイ中のEsc→SETTINGSから設定画面を確認する。倍率変更後の再起動、音量調整、ポーズ中に距離が進まないことを確認する。

## 2. 仮パラメータ

`src/pythonoriginalgame/config.py` の設定だけを変更して調整する。コード中の分岐を個別に改変する必要はない。

| 設定 | 初期値 | 意味 |
|---|---:|---|
| FPS | 60 | 更新回数/秒 |
| initial_speed | 100.0 | 初速（距離/秒） |
| deceleration | 24.0 | 減速度（距離/秒²） |
| minimum_speed | 8.0 | 終了基準速度 |
| maximum_speed | 180.0 | 最大速度 |
| boost_speed | 70.0 | 入力成功時の速度加算 |
| distance_per_day | 20.0 | 1延長日あたりの距離 |
| approach_distance | 100.0 | 障害物への接近判定距離 |
| min_radius / max_radius | 5.0 / 35.0 | 動く円の最小 / 最大半径 |
| target_radius | 13.0 | 目標の円の半径 |
| tolerance | 3.5 | 半径の判定許容値 |

仮Stage 1の終点は距離720、障害物は130 / 270 / 420 / 570。全て成功しゴールに到達した場合、36日、破壊数4となる。仮の数値なので実際に遊びながら調整する。

max_radius > target_radius > min_radius、tolerance > 0、approach_distance > 0、0 < minimum_speed < initial_speed <= maximum_speed となる値で調整すること。

## 3. ステージ2・3の追加

`data/stage_data.py` の STAGES 内にある未実装ステージを変更する。

```python
StageData(
    stage_id=2,
    name="Milestone",
    goal_distance=800.0,
    obstacles=(
        ObstacleData(ObstacleType.SUPERVISOR_REVIEW, 130.0),
        ObstacleData(ObstacleType.FEEDBACK, 270.0),
        ObstacleData(ObstacleType.REGULAR_MEETING, 420.0),
        ObstacleData(ObstacleType.SPECIFICATION, 570.0),
        ObstacleData(ObstacleType.FEEDBACK, 710.0),
    ),
    playable=True,
)
```

ゴールまでの範囲内に配置し、障害物同士の間隔（最初の障害物は発射地点からの距離）を approach_distance 以上にする。複数のタイミング入力を同時に表示する仕様へ変更する場合は ObstacleManager / TimingController の設計変更が必要。

## 4. 長押し・連打の追加

追加対象: `gameplay/timing/timing_pattern.py`。

1. TimingPattern を継承し、HoldPattern または RapidPressPattern を作成する。
2. `evaluate(input_frame, radius, parameters)` の実装を用意する。
3. 1障害物ごとにPatternのインスタンスが生成されるので、押し続けたフレーム数や連打回数はインスタンス変数に保持する。
4. 判定中は TimingResult.PENDING、成功時は SUCCESS、失敗時は FAILURE を返す。通過時はコントローラー側で失敗と判定する。
5. `create_pattern()` に InputPattern.HOLD / RAPID_PRESS の生成分岐を追加する。
6. ステージデータに該当する InputPattern を指定する。未実装を指定した場合はステージ初期化でエラーになる（単押しにすり替えない）。
7. GameScene._draw_timing() を拡張し、入力パターン種別、長押し/連打の進行度を表示する。必要に応じて読み取り専用のプロパティを TimingController に追加する。

長押しでは `action_pressed / action_held / action_released`、連打では `action_pressed` を利用する。受付開始直後の押し始め条件、必要回数、離すタイミング、許容フレーム数などの詳細仕様は企画書で未決定のため実装していない。

## 5. 描画・演出

- 現在は `assets/game.pyxres` の納期・障害物・背景などを ResourceManager 経由で描画する。
- `GameScene._draw_player()` で飛行差分・残像・上下動を調整する。
- `GameScene._draw_background()` で雲・遠景・近景それぞれのスクロール速度を変更する。
- `GameScene.update()` は更新前後の状態を比較して、効果音・粒子を1回だけ再生する。last_timing_resultの値だけで毎フレーム再生しない。
- `EffectManager` のEFFECTSで粒子の色、寿命などを変更する。
- HUDの位置・色・表示文言は scenes/ と core/draw_utils.py を調整する。
- 素材編集の詳細：[画像](resource_reference.md)、[音声](audio_reference.md)、[演出](effect_reference.md)、[設定](settings_reference.md)。

## 6. APIを確認する

Uvicornでサーバーを起動し、http://127.0.0.1:8000/docs にアクセスする。

POST /api/scores の Try it out に以下を入力する。

```json
{
    "stage_id": 1,
    "score": 30
}
```

成功時（HTTP 201）:

```json
{
    "success": true,
    "message": "Score registered"
}
```

GET /api/scores を stage_id=1、limit=10 で実行する。期待結果（記録が1回だけの場合）:

```json
{
    "success": true,
    "stage_id": 1,
    "scores": [30]
}
```

スコアは降順。未登録のステージは空配列。stage_idやscoreが不正なPOSTでは422となる。ランキング用DBは runtime_data/scores.db に保存。リセットしたい場合はサーバーを停止し、自分で保存データをバックアップしてからDBファイルを削除する（次回起動時に空のDBができる）。

## 7. 課題制作での注意点

- `assets/game.pyxres` は実装済み。Editorで編集した素材は生成スクリプトで上書きされるため、再生成時はバックアップする。
- `uv add` で依存関係を増やしたときは pyproject.toml と uv.lock をセットでコミットする。
- 起動は `uv run --locked pythonoriginalgame`。各モジュールを直接起動しない。
- `POST /api/scores` は公開インターネット上で使う想定ではない。端末内の 127.0.0.1 に限定する。
- サーバー未起動や通信エラーの場合はゲーム内で保存失敗が表示される。自動再送・ローカルの未送信履歴は現時点では実装していない。

## 8. 動作検証の結果

- Python 3.14.11 / Pyxel 3.0.8 の実環境で uv sync --locked。
- GameSession の全成功クリア、無入力ゲームオーバー、誤入力、二重判定防止、ステージ未実装・配置エラーを検証。
- FastAPI Pydantic検証、SQLite永続化、ステージ別ランキング、オフライン時の通信結果をテスト。
- 実際のUvicornとHTTPクライアントでローカル通信をテスト。
- Pyxelの実ライブラリでタイトル、ステージ選択、ゲーム、ポーズ、設定、結果（クリア・オーバー）のヘッドレス描画検証。
- 設定JSONの検証・永続化・ポーズ中の距離停止、音源バンクの有効性、音量・優先度を確認。
- Windows上での実ウィンドウ、人間によるタイミングの操作感・音の聴感、フルスクリーンの実機確認は未実施。
