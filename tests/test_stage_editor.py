"""GUI非依存のJSON・編集・個別ギミック・シミュレーションのテスト。"""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pythonoriginalgame.config import DELTA_TIME, TIMING
from pythonoriginalgame.core.input_manager import InputFrame
from pythonoriginalgame.data.obstacle_data import InputPattern, ObstacleData, ObstacleType
from pythonoriginalgame.data.stage_data import StageData
from pythonoriginalgame.data.stage_json import stage_from_json, stage_to_json
from pythonoriginalgame.data.stage_repository import StageRepository
from pythonoriginalgame.data.stage_validation import validate_stage
from pythonoriginalgame.editor.stage_document import StageDocument
from pythonoriginalgame.editor.test_play import Simulation, make_test_session
from pythonoriginalgame.gameplay.game_session import GameSession

BASE = StageRepository(Path(__file__).parent / "fixtures/stages").game_stages()[0]


class StageJsonTest(unittest.TestCase):
    """編集可能なJSONと本編データの分離を検証する。"""

    def setUp(self) -> None:
        """実リポジトリに触れない一時保存先を作る。"""
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = StageRepository(self.root / "public", self.root / "draft")

    def test_round_trip(self) -> None:
        """変換往復でギミックIDと個別パラメータが維持される。"""
        self.assertEqual(stage_from_json(stage_to_json(BASE)), BASE)

    def test_pattern_json_compatibility(self) -> None:
        """旧JSONの既定値と、新しいHOLD/RAPIDパラメータ保存を検証する。"""
        data = stage_to_json(BASE)
        first = data["gimmicks"][0]
        for key in ("hold_seconds", "rapid_count", "miss_penalty"):
            del first[key]
        self.assertEqual(stage_from_json(data), BASE)
        first.update(input_pattern="HOLD", hold_seconds=0.35, rapid_count=7, miss_penalty=15)
        stage = stage_from_json(data)
        self.assertIs(stage.obstacles[0].input_pattern, InputPattern.HOLD)
        self.assertEqual(stage.obstacles[0].hold_seconds, 0.35)
        self.assertEqual(stage_from_json(stage_to_json(stage)), stage)
        first["rapid_count"] = 2.5
        with self.assertRaises(ValueError):
            stage_from_json(data)

    def test_pattern_parameter_validation(self) -> None:
        """値域外の設定を公開・テスト前に拒否する。"""
        invalid = replace(BASE.obstacles[0], input_pattern=InputPattern.RAPID_PRESS, rapid_count=0)
        stage = replace(BASE, obstacles=(invalid, *BASE.obstacles[1:]))
        self.assertTrue(validate_stage(stage))

    def test_draft_publish_and_backup(self) -> None:
        """下書きの変更が公開版に影響せず、公開後に反映される。"""
        self.repo.publish(BASE)
        changed = replace(BASE, name="Changed")
        self.repo.save(changed)
        self.assertEqual(self.repo.load(1), changed)
        self.assertEqual(self.repo.game_stages()[0], BASE)
        self.assertTrue((self.root / "draft/backups/draft_stage_01.json.bak").is_file())
        self.repo.publish(changed)
        self.assertEqual(self.repo.game_stages()[0], changed)
        self.assertTrue((self.root / "draft/backups/public_stage_01.json.bak").is_file())

    def test_invalid_draft_not_published(self) -> None:
        """不正な配置は下書き保存できるが公開できない。"""
        invalid = replace(BASE, goal_distance=100)
        self.repo.save(invalid)
        self.assertEqual(self.repo.load(1).goal_distance, 100)
        with self.assertRaises(ValueError):
            self.repo.publish(invalid)
        self.assertEqual(self.repo.game_stages(), ())

    def test_malformed_nonfinite_and_invalid_enums(self) -> None:
        """不正な型、NaN、未知の列挙値、重複IDを読み込み時に拒否する。"""
        for change in (
            {"goal_distance": float("nan")},
            {"stage_id": True},
            {"bgm": "INVALID"},
            {"version": 99},
        ):
            with self.assertRaises(ValueError):
                stage_from_json(stage_to_json(BASE) | change)
        data = stage_to_json(BASE)
        data["gimmicks"][1]["id"] = data["gimmicks"][0]["id"]
        with self.assertRaises(ValueError):
            stage_from_json(data)
        self.repo.publish(BASE)
        (self.root / "public/stage_01.json").write_text("{broken")
        self.assertFalse(self.repo.game_stages()[0].playable)

    def test_dynamic_ids(self) -> None:
        """公開ファイル・下書き・現在の未保存IDが衝突しない。"""
        self.repo.publish(BASE)
        self.repo.save(replace(BASE, stage_id=2, name="B"))
        self.assertEqual(self.repo.next_id(3), 4)
        self.assertEqual(len(self.repo.entries()), 2)
        self.assertEqual(len(self.repo.game_stages()), 1)

    def test_gimmick_specific_overlap(self) -> None:
        """各ギミック自身のapproach距離を用いて区間重複を検出する。"""
        first, second, *others = BASE.obstacles
        second = replace(second, timing=replace(TIMING, approach_distance=150))
        stage = replace(BASE, obstacles=(first, second, *others))
        self.assertTrue(any(i.gimmick_id == second.gimmick_id for i in validate_stage(stage)))
        with self.assertRaises(ValueError):
            GameSession(stage)


class EditorModelTest(unittest.TestCase):
    """編集モデルの履歴と安定IDを検証する。"""

    def test_multi_drag_undo_redo(self) -> None:
        """複数選択の移動間隔を保ち、ドラッグ全体を1回でUndoする。"""
        doc = StageDocument(BASE)
        first, second = BASE.obstacles[:2]
        doc.select(first.gimmick_id)
        doc.select(second.gimmick_id, toggle=True)
        doc.begin_drag()
        doc.drag(10)
        doc.drag(20)
        doc.end_drag()
        self.assertEqual([o.distance for o in doc.selected], [150, 290])
        self.assertTrue(doc.dirty)
        doc.undo()
        self.assertEqual(doc.stage, BASE)
        self.assertFalse(doc.dirty)
        doc.redo()
        self.assertEqual([o.distance for o in doc.selected], [150, 290])

    def test_add_duplicate_delete_and_preset(self) -> None:
        """複製IDは一意であり、個別パラメータのプリセットを反映できる。"""
        doc = StageDocument(BASE)
        self.assertTrue(doc.add(ObstacleType.FEEDBACK, 660))
        added = doc.selected[0].gimmick_id
        doc.apply_preset("Hard")
        self.assertEqual(doc.selected[0].timing.tolerance, 1.5)
        self.assertTrue(doc.duplicate())
        self.assertNotEqual(doc.selected[0].gimmick_id, added)
        self.assertEqual(len(doc.stage.obstacles), 6)
        doc.delete()
        self.assertEqual(len(doc.stage.obstacles), 5)
        doc.undo()
        self.assertEqual(len(doc.stage.obstacles), 6)


class RuntimeStageTest(unittest.TestCase):
    """JSONの個別パラメータが実際のゲーム処理へ渡るかを検証する。"""

    def test_gimmick_start_and_boost(self) -> None:
        """前のギミックではなく選択ギミックの判定と加速量を使用する。"""
        obstacle = replace(BASE.obstacles[1], timing=replace(TIMING, approach_distance=80,
                           target_radius=20, tolerance=1), boost_speed=30)
        stage = replace(BASE, obstacles=(obstacle,), goal_distance=300)
        session = make_test_session(stage, obstacle, 60)
        session.update(InputFrame(action_pressed=True), DELTA_TIME)
        self.assertAlmostEqual(session.flight.distance, 190)
        self.assertEqual(session.flight.speed, 60)
        self.assertEqual(session.timing.parameters, obstacle.timing)
        for _ in range(500):
            timing = session.timing
            if timing.active and abs(timing.radius - 20) <= 1:
                old = session.flight.speed
                session.update(InputFrame(action_pressed=True), DELTA_TIME)
                self.assertAlmostEqual(session.flight.speed, old + 30 - stage.flight.deceleration * DELTA_TIME)
                self.assertEqual(session.obstacles.destroyed_count, 1)
                break
            session.update(InputFrame(), DELTA_TIME)
        else:
            self.fail("Gimmick test never reached the timing window")

    def test_mixed_input_simulation(self) -> None:
        """配布予定のStage 2で単押し・長押し・連打を全て自動検証する。"""
        path = Path(__file__).resolve().parents[1] / "assets/stages"
        stage = StageRepository(path).game_stages()[1]
        self.assertFalse(stage.playable)
        self.assertEqual({o.input_pattern for o in stage.obstacles}, set(InputPattern))
        self.assertFalse(validate_stage(stage))
        trial = Simulation(stage)
        while not trial.done:
            trial.update()
        perfect, missed = trial.results
        self.assertIsNotNone(perfect)
        self.assertTrue(perfect.cleared)
        self.assertEqual(perfect.destroyed_count, 4)
        self.assertIsNotNone(missed)
        self.assertFalse(missed.cleared)

    def test_simulation(self) -> None:
        """全成功を狙う試行はStage 1をクリアし、無入力は失敗する。"""
        trial = Simulation(BASE)
        while not trial.done:
            trial.update()
        perfect, missed = trial.results
        self.assertTrue(perfect.cleared)
        self.assertEqual(perfect.destroyed_count, 4)
        self.assertFalse(missed.cleared)


if __name__ == "__main__":
    unittest.main()
