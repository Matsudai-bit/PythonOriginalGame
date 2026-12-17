# NokiExtender

迫りくる納期を、物理的に吹き飛ばせ！

Python 3.14 / Pyxel によるタイミングアクション。ゲーム開発の期限や予定を障害物として破壊し、飛行距離に応じて納期を延長します。

本ブランチでは、授業課題を自分で拡張するための **ゲーム開発基盤（B案）** を実装しています。完成品ではなく、Stage 1 の検証用ゲーム、スコア登録・取得、および開発用の解説資料を用意しています。

## 開発環境

- Python 3.14（`.python-version`）
- uv（依存パッケージは `uv.lock` で管理）
- Pyxel 3.0.8（ロック時）
- FastAPI / Pydantic / Uvicorn / SQLite（標準ライブラリ）
- VS Code または任意の Python 対応エディタ

## セットアップ・起動（Windows PowerShell）

リポジトリのルートで実行する。

```powershell
uv python install 3.14
uv sync --locked
uv run --locked pythonoriginalgame
```

同じゲームをモジュール指定でも起動できる。

```powershell
uv run --locked python -m pythonoriginalgame
```

`main.py` を直接実行する形式ではなく、src レイアウトのパッケージとして実行する。ファイルを個別に Run すると相対 import が失敗するため、上記コマンドを使用すること。

### スコアサーバーの起動

ゲームとは別のターミナルで、リポジトリのルートから次を実行する。

```powershell
uv run --locked uvicorn pythonoriginalgame.score_api.main:app --host 127.0.0.1 --port 8000
```

- Swagger UI: http://127.0.0.1:8000/docs
- スコア取得例: http://127.0.0.1:8000/api/scores?stage_id=1&limit=10
- 起動時に `runtime_data/scores.db` を自動作成する（Git管理外）
- サーバーなしでもゲームは起動・プレイできる。通信失敗時はランキング・登録エラーを表示する。
- ローカル授業課題用のAPIであり、外部公開や認証、不正スコア防止は実装していない。

## 操作

| 場面 | キー | 動作 |
|---|---|---|
| タイトル | Space | ステージセレクト |
| ステージセレクト | Left / Right | ステージ選択 |
| ステージセレクト | Space | プレイ開始（Stage 1のみ） |
| インゲーム | Space | 発射 / 判定円に合わせた入力 |
| インゲーム | F3 | デバッグ表示の切り替え |
| リザルト | Space | ステージセレクトに戻る |
| 各画面 | Esc | 前画面（リザルトではタイトル） |
| 全体 | Q | 終了 |

Spaceの押しっぱなしでは連続入力にならない。判定円が固定円と重なり、緑色になったときに押す。

## 現在の実装範囲

| 完成済みの基盤 | 今後制作するもの |
|---|---|
| 4シーンの遷移・入力管理 | 本番の画面デザイン |
| 検証用Stage 1（4種類の障害物） | Stage 2・3の具体的配置・難易度 |
| 発射・減速・加速・距離・日数計算 | 飛行演出、パーティクル、BGM、効果音 |
| 単押しタイミング判定・破壊・失敗 | 長押し、連打のパターン |
| ゲームクリア / オーバー / リザルト | ゲームバランス調整 |
| FastAPI / SQLite / 非同期ランキング表示 | 任意の追加仕様、ネットワーク公開 |

素材がない初期状態でも実行できるように、図形と英語の仮テキストを使用している。日本語の「納期」は Pyxel Editor のスプライトで差し替える（[素材制作手順](assets/README.md)）。

## 調整・実装する場所

- `src/pythonoriginalgame/config.py`: 解像度、FPS、飛行、判定パラメータ
- `src/pythonoriginalgame/data/stage_data.py`: ステージと障害物の配置
- `src/pythonoriginalgame/gameplay/timing/timing_pattern.py`: 入力パターンの追加
- `src/pythonoriginalgame/scenes/`: 画面描画、演出
- `src/pythonoriginalgame/score_api/`: APIとDB

## 検証

```powershell
uv run --locked python -m unittest discover -s tests -v
uv run --locked python tests/smoke_pyxel.py
uv run --locked python -m compileall -q src tests
```

ユニットテストは飛行・タイミング判定・シーン遷移・ステージ・API・DB・エラー処理を確認する。HTTP統合テストは空きローカルポートと一時DBを利用する。ヘッドレステストは実際の Pyxel 描画APIを使用する（人による操作感・音・Windowsの実ウィンドウ確認は別途必要）。

## 解説資料

- [全体設計・クラス責務](docs/architecture.md)
- [Python版コーディング規約](docs/coding_conventions.md)
- [Pyxel・Python・API機能リファレンス](docs/pyxel_reference.md)
- [機能追加・調整ガイド](docs/implementation_guide.md)
- [アセット制作・読み込み手順](assets/README.md)
- [企画書](project/企画書.md)
