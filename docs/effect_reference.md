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
- 判定開始または対象変更：判定開始SE。
- 延長日数増加：スコア音。
- ResultScene.on_enter：クリアまたはオーバーの音・演出・スコア送信。

ポーズ中はフレームや粒子を更新しない。見た目の納期上下動・回転は描画上の値のみで、GameSessionのタイミング判定円の座標を変更しない。

## 調整箇所

- `scenes/game_scene.py` ：発射、飛行アニメーション、多層背景、判定・HUD。
- `scenes/result_scene.py` ：クリア/オーバー演出。
- `core/effects/effect_manager.py` ：粒子。
- `core/resources/sprite_catalog.py` ：納期差分、残像、粒子アイコン。
- `core/audio/audio_catalog.py` ：音源割り当て。
