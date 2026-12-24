# エフェクト・アニメーション設計

ゲームの判定、スコア、速度などの本来のロジックと描画演出を分けている。UnityでのParticleSystemの簡易版をPythonで実装している。

## 使用するエフェクト

| EffectId | 用途 |
|---|---|
| LAUNCH | 発射時の飛散・発射音 |
| OBSTACLE_BREAK | 障害物破壊時の紙片 |
| ACCELERATION | 成功時の納期周辺の粒子 |
| MISS | 失敗時の赤系粒子 |
| CLEAR | クリア時の紙吹雪 |
| GAME_OVER | 終了時の煙風粒子と納期の落下 |
| TIMING_READY | 判定受付開始の粒子 |

判定の円、速度・距離ゲージ、速度線は動的な値に合わせてPyxelの図形APIでその場で描く。固定画像に切り替えると判定との一致を取りにくいため、テクスチャにはしていない。

## 呼び出し

```python
from ..core.effects.effect_manager import EffectId

# GameSceneの状態が変化した瞬間に一度だけ呼ぶ
self._effects.play(EffectId.OBSTACLE_BREAK, x, y)
```

- `EffectManager.play()`: 粒子を生成する。
- `update()`: 粒子の位置・速度・寿命をフレーム単位で変更。
- `draw()`: 現在の粒子を小さな矩形として描画。

`EffectDefinition` の値を調整すると粒子の個数、初速、寿命、使用色、重力を変更できる。速度はpx/frame、寿命はframe、重力はpx/frame²。ゲーム内の飛行速度（距離/秒）とは単位が異なる。

Particleは位置、速度、残り寿命、色、大きさを保持。寿命が0以下になれば配列から除外する。描画専用の乱数を使用しているため、飛行やスコアの仕様に影響しない。

## 状態の変化を検知する

`GameScene.update()` ではGameSession更新前に状態を記録し、更新後の状態と比較して1回だけ音とエフェクトを再生する。入力成功が複数のフレームにわたって保持されても、成功演出を何度も発生させない。

- READY → FLYING：発射。
- 障害物がDESTROYED：破壊＋加速。
- 障害物がMISSED：失敗。
- 判定開始または対象変更：判定開始SE・輪・粒子。
- 延長日数増加：スコア音・HUDのハイライト。
- ゲーム終了後：ロジック停止・約0.8秒のクリア飛行／墜落演出の後、ResultSceneへ移る。
- ResultScene.on_enter：従来の音・演出・スコア送信、表示スコアのカウントアップ。

ポーズ中はフレームや粒子を更新しない。見た目の納期上下動・回転は描画上の値のみで、GameSessionのタイミング判定円の座標を変更しない。

## 速度・体力と演出状態の関係

`FlightController.health_ratio` は (現在速度 - 最低速度) / (最高速度 - 最低速度) を0〜1に制限した値。速度と別のHP変数は持たない。

| 状態 | 見た目 |
|---|---|
| READY | 発射待ち |
| BOOST | 機首上向き・ロケット炎・衝撃波・残像・速度線 |
| CRUISE | 通常飛行 |
| DECELERATING | 機首下向き・炎が弱まる/煙・速度線減少（60%以下または失敗後） |
| CRITICAL | 30%以下・赤ゲージ・落下気味の飛行と煙 |
| FALLING | 失敗直後の落下・傾き・揺れ |
| CLEAR / CRASH | クリアの右上方向への突撃、速度ゼロ時の墜落 |

`FlightPresentation.update()` は表示だけを制御する。目標位置との差に0.14を掛け、毎フレーム少しずつ近づける補間で急な移動を滑らかにする。成功・失敗イベントは `boost()` / `miss()` で一度だけ発火させる。終了時間・閾値・補間係数・最大落下量は同ファイルで調整できる。

納期の位置を基準に `_draw_player_health()`でゲージを追従させる。黄は60%以下、赤は30%以下。赤の残量は消さず枠だけ点滅させる。判定円も納期の表示位置に追従するが、成功条件は半径だけで、物理的な落下をゲームに加えたわけではない。

噴射には `pyxel.tri()`（三角形）、衝撃波には `pyxel.circb()`（円の輪郭）、機体の傾きには既存の `ResourceManager.draw_sprite(..., rotate=角度)` を使用。 `pyxel.camera()` と `pyxel.clip()` で描画領域だけを短く揺らし、HUD前に戻す。既存素材・音源はそのまま利用する。

画面遷移はSceneManagerのrevisionをAppが監視し、画面左右の短いワイプを描画する。入力や進行を止めず、メニューの選択カーソルも軽くアニメーションする。

## 調整箇所

- `scenes/game_scene.py` ：発射、飛行アニメーション、多層背景、判定・HUD。
- `scenes/result_scene.py` ：クリア/オーバー演出。
- `core/effects/effect_manager.py` ：粒子。
- `core/effects/flight_presentation.py` ：状態別の表示・時間・体力閾値。
- `core/resources/sprite_catalog.py` ：納期差分、残像、粒子アイコン。
- `core/audio/audio_catalog.py` ：音源割り当て。
