"""StageDataを編集するモデル。Pyxelを使わずに単体テスト可能。"""

from dataclasses import replace
from uuid import uuid4

from ..config import TIMING, TimingParameters
from ..data.obstacle_data import ObstacleData, ObstacleType
from ..data.stage_data import StageData
from ..data.stage_validation import ValidationIssue, validate_stage
from ..data.stage_json import MAX_GIMMICKS

HISTORY_LIMIT = 100

# パラメータを再利用する定義済みプリセット。画像・入力方式は維持する。
PRESETS = {
    "Standard": (TIMING, 70.0),
    "Easy": (TimingParameters(100, 5, 35, 15, 6), 85.0),
    "Hard": (TimingParameters(100, 5, 35, 13, 1.5), 60.0),
}


def new_gimmick_id() -> str:
    """同じステージ内で順序変更に影響されないIDを生成する。"""
    return f"g_{uuid4().hex[:8]}"


class StageDocument:
    """変更前の不変データを履歴に保持し、編集・Undo/Redoを扱う。"""

    def __init__(self, stage: StageData, *, saved: bool = True) -> None:
        """編集対象をセットする。新規・複製の場合は未保存扱い。"""
        self.stage = stage
        self.saved = stage if saved else None
        self.selection: set[str] = set()
        self._undo: list[StageData] = []
        self._redo: list[StageData] = []
        self._drag_before: StageData | None = None

    @property
    def dirty(self) -> bool:
        """現在の内容が最後の保存時点と異なるかを返す。"""
        return self.stage != self.saved

    @property
    def selected(self) -> tuple[ObstacleData, ...]:
        """現在選択しているギミックを配置順で取得する。"""
        return tuple(o for o in self.stage.obstacles if o.gimmick_id in self.selection)

    @property
    def can_undo(self) -> bool:
        """Undo可能か返す。"""
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        """Redo可能か返す。"""
        return bool(self._redo)

    def _clean_selection(self) -> None:
        """削除済みのIDが選択に残らないようにする。"""
        self.selection.intersection_update(o.gimmick_id for o in self.stage.obstacles)

    def _push(self, previous: StageData) -> None:
        """履歴を追加し、古い履歴を制限する。新規変更時はRedoを破棄する。"""
        self._undo.append(previous)
        self._undo = self._undo[-HISTORY_LIMIT:]
        self._redo.clear()

    def apply(self, stage: StageData) -> None:
        """内容の変更を1回のUndo単位として反映する。"""
        if stage == self.stage:
            return

        self._push(self.stage)
        self.stage = stage
        self._clean_selection()

    def mark_saved(self, stage: StageData | None = None) -> None:
        """保存・公開後の基準を更新する。公開時のplayableのみ変更される。"""
        if stage is not None:
            self.stage = stage
        self.saved = self.stage

    def undo(self) -> None:
        """直前の状態に戻し、Redo用に現在の状態を保存する。"""
        if self._undo:
            self._redo.append(self.stage)
            self.stage = self._undo.pop()
            self._clean_selection()

    def redo(self) -> None:
        """最後に取り消した編集を再適用する。"""
        if self._redo:
            self._undo.append(self.stage)
            self.stage = self._redo.pop()
            self._clean_selection()

    def select(self, identifier: str, *, toggle: bool = False) -> None:
        """単一選択またはShiftによる選択の追加・解除を行う。"""
        if toggle:
            if identifier in self.selection:
                self.selection.remove(identifier)
            else:
                self.selection.add(identifier)
        else:
            self.selection = {identifier}

    def add(self, kind: ObstacleType, distance: float) -> bool:
        """指定距離にギミックを配置する。上限到達時はFalse。"""
        if len(self.stage.obstacles) >= MAX_GIMMICKS:
            return False
        identifier = new_gimmick_id()
        item = ObstacleData(kind, distance, timing=TIMING, boost_speed=self.stage.flight.boost_speed,
                            gimmick_id=identifier)
        self.apply(replace(self.stage, obstacles=self.stage.obstacles + (item,)))
        self.selection = {identifier}
        return True

    def edit_selected(self, **changes) -> None:
        """選択したギミックすべての指定フィールドを変更する。"""
        self.apply(replace(self.stage, obstacles=tuple(
            replace(item, **changes) if item.gimmick_id in self.selection else item
            for item in self.stage.obstacles
        )))

    def edit_timing(self, key: str, value: float) -> None:
        """選択したギミックの判定パラメータ1項目を変更する。"""
        self.apply(replace(self.stage, obstacles=tuple(
            replace(item, timing=replace(item.timing or TIMING, **{key: value}))
            if item.gimmick_id in self.selection else item for item in self.stage.obstacles
        )))

    def apply_preset(self, name: str) -> None:
        """選択中ギミックに判定と加速のプリセットを適用する。"""
        timing, boost = PRESETS[name]
        self.edit_selected(timing=timing, boost_speed=boost)

    def delete(self) -> None:
        """選択中のギミックをまとめて削除する。"""
        self.apply(replace(self.stage, obstacles=tuple(
            item for item in self.stage.obstacles if item.gimmick_id not in self.selection
        )))

    def duplicate(self) -> bool:
        """選択ギミックを距離10だけ右へ複製し、複製先を選択する。"""
        selected = self.selected
        if not selected or len(self.stage.obstacles) + len(selected) > MAX_GIMMICKS:
            return False
        copies = tuple(replace(o, distance=min(max(1, self.stage.goal_distance - 1), o.distance + 10),
                               gimmick_id=new_gimmick_id()) for o in selected)
        self.apply(replace(self.stage, obstacles=self.stage.obstacles + copies))
        self.selection = {item.gimmick_id for item in copies}
        return True

    def begin_drag(self) -> None:
        """ドラッグ開始時点のデータを記録する。"""
        self._drag_before = self.stage

    def drag(self, delta: float) -> None:
        """開始時点からの相対距離で選択項目を移動する。履歴はまだ作らない。"""
        before = self._drag_before
        if before is None or not self.selection:
            return
        group = [o for o in before.obstacles if o.gimmick_id in self.selection]
        if not group:
            return
        # 複数選択時は相対間隔を維持し、始点・終点の外に出さない。
        delta = max(1 - min(o.distance for o in group),
                    min(max(1, before.goal_distance - 1) - max(o.distance for o in group), delta))
        self.stage = replace(before, obstacles=tuple(
            replace(o, distance=round(o.distance + delta, 2)) if o.gimmick_id in self.selection else o
            for o in before.obstacles
        ))

    def end_drag(self) -> None:
        """ドラッグ全体を1回のUndo単位にまとめる。"""
        if self._drag_before is not None and self.stage != self._drag_before:
            self._push(self._drag_before)
        self._drag_before = None

    def issues(self) -> tuple[ValidationIssue, ...]:
        """現在のステージについて共通バリデーションを実行する。"""
        return validate_stage(self.stage)
