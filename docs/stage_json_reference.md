# ステージJSON仕様（version 1）

ステージごとに独立したJSONを使用する。Pythonソース内の定義表を編集する必要はない。

## 保存先

```text
assets/stages/
  stage_01.json            # 既存Stage 1（公開済み）
  stage_02.json            # Stage 2の未公開入力練習サンプル
  stage_03.json            # Stage 3の未公開テンプレート
runtime_data/stages/
  stage_01.json            # エディタで保存した下書き
  backups/
    draft_stage_01.json.bak
    public_stage_01.json.bak
```

ファイル名は `stage_{stage_id:02}.json`（2桁以上のゼロ埋め）。例：1→stage_01.json、123→stage_123.json。JSON内部のstage_idがファイル名と一致しないとエラー。UTF-8、バージョン番号は整数1。

- エディタは下書きを優先して読み込み、なければ公開データを読む。
- 本編はassets/stagesのみを読む。下書きを読み込まない。
- 公開データのplayableがfalseなら本編から開始できない。
- 壊れた公開JSONは本編一覧で開始不可となる。ゲーム全体を停止させない。
- 既存データを変更する場合は公開前にバックアップを取り、Git差分も確認する。

## 構造例

```json
{
  "version": 1,
  "stage_id": 1,
  "name": "Development",
  "goal_distance": 720,
  "playable": true,
  "bgm": "STAGE_01",
  "flight": {
    "initial_speed": 100,
    "deceleration": 24,
    "minimum_speed": 8,
    "maximum_speed": 180,
    "boost_speed": 70,
    "distance_per_day": 20
  },
  "gimmicks": [
    {
      "id": "gimmick_001",
      "type": "SUPERVISOR_REVIEW",
      "distance": 130,
      "input_pattern": "SINGLE_PRESS",
      "boost_speed": 70,
      "miss_penalty": 20,
      "hold_seconds": 0.2,
      "rapid_count": 4,
      "timing": {
        "approach_distance": 100,
        "min_radius": 5,
        "max_radius": 35,
        "target_radius": 13,
        "tolerance": 3.5
      }
    }
  ]
}
```

実際のStage 1には4個のギミックが含まれる。

## ステージ項目

| キー | 型 | 意味 |
|---|---|---|
| version | int | 必須。1のみ |
| stage_id | int | 必須。1〜1,000,000、ファイル名と一致 |
| name | string | 必須。1〜40文字（公開時） |
| goal_distance | number | 必須。1〜100,000 |
| playable | bool | 本編から開始できるか（省略時true） |
| bgm | string | STAGE_01 / STAGE_02 / STAGE_03（既定STAGE_01） |
| flight | object | ステージ固有の飛行パラメータ |
| gimmicks | array | 障害物の配列、最大1000個 |

数値は整数でも小数でも受理する。bool、NaN、Infinity、絶対値100万超は拒否する。ファイルサイズ上限2,000,000 bytes。読み込み時に距離順へソートされる。

### flight

| キー | 単位 | 初期値 |
|---|---|---:|
| initial_speed | 距離/s | 100 |
| deceleration | 距離/s² | 24 |
| minimum_speed | 距離/s | 8 |
| maximum_speed | 距離/s | 180 |
| boost_speed | 距離/s | 70 |
| distance_per_day | 距離/日 | 20 |

速度は0.1〜2000、minimum <= initial <= maximum。deceleration・boostは0〜2000。distance_per_dayは0.1〜100000。flightの省略項目はconfig.pyのFLIGHTを使用する。boost_speedは既定値であり、ギミックにboost_speedが明示されている場合はそちらを優先する。

### gimmicks

| キー | 型 | 内容 |
|---|---|---|
| id | string | 必須。ステージ内で一意の編集用ID |
| type | string | SUPERVISOR_REVIEW / REGULAR_MEETING / SPECIFICATION / FEEDBACK |
| distance | number | 発射点からの距離。0より大きくゴールより小さい |
| input_pattern | string | SINGLE_PRESS（既定） / HOLD / RAPID_PRESS |
| boost_speed | number | 個別の成功加速量。省略時flight.boost_speed |
| miss_penalty | number | 失敗時の速度減少量。0〜2000、既定20 |
| hold_seconds | number | HOLDの最低保持秒数。0.05〜10、既定0.2 |
| rapid_count | int | RAPIDの必要押下回数。1〜120、既定4 |
| timing | object | 判定設定。省略項目はconfig.pyのTIMING |

各ギミックの判定設定は次の値を持つ。

| キー | 意味 | 初期値 |
|---|---|---:|
| approach_distance | 判定受付の距離 | 100 |
| min_radius | 最小半径（px） | 5 |
| max_radius | 最大半径（px） | 35 |
| target_radius | 成功の目標半径（px） | 13 |
| tolerance | 誤差許容（px） | 3.5 |

approach_distanceは1〜100000。半径は1〜50で、min < target < max。toleranceは0.1〜(max-min)。TAP/HOLDで円を使い、RAPIDでは受付距離を判定に使用する。半径設定は他モードへの切替用に保持される。追加キーは省略可能で旧version 1のJSONも読み込める。次回保存時に値が明示される。

## 検証の考え方

1. **JSON構造の検証**：型、バージョン、列挙値、ID、非有限数、サイズ。
2. **ゲーム実行条件の検証**：飛行速度、範囲、個別判定、重複、入力方式ごとのパラメータ。

配置が未完成の下書きは1を満たせば保存できる。全体テスト・公開には2も必要。単体テストでは選択ギミックだけを持つ一時ステージを2で検証する。

同時に判定を受け付けないため、距離の昇順に並べたとき、各ギミックの距離と前のギミックの距離の差が**現在のギミックのapproach_distance以上**であることを要求する。最初のギミックは発射地点0から計算する。

## Pythonから扱う

```python
from pythonoriginalgame.data.stage_repository import StageRepository

repository = StageRepository()

# 編集用データ（下書き優先）
stage = repository.load(1)

# 本編で使用する公開ステージ一覧
stages = repository.game_stages()

# 編集用データを保存
repository.save(stage)

# 検証・公開（エラーならValueError）
public_stage = repository.publish(stage)
```

`StageData` / `ObstacleData` はfrozen dataclass。変更するときは `dataclasses.replace` を使用する。JSON形式との変換は `stage_from_json` / `stage_to_json` を使う。

本編やエディタでJSONを直接編集した場合は、エディタのRELOADまたはステージ選択へ入り直すと反映される。
