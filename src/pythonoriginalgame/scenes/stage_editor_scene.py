"""距離タイムライン、ステージ一覧、プレビュー、Inspectorを持つ制作画面。"""

from collections.abc import Callable
from dataclasses import dataclass, replace
import math

import pyxel

from ..config import MAX_HOLD_SECONDS, MAX_RAPID_COUNT, MIN_HOLD_SECONDS, SCREEN_HEIGHT, SCREEN_WIDTH, TIMING
from ..core.audio.audio_catalog import BgmId
from ..core.audio.audio_manager import AudioManager
from ..core.input_manager import InputFrame
from ..core.resource_manager import ResourceManager
from ..core.resources.sprite_catalog import SpriteId
from ..core.scene import Scene
from ..data.game_result import GameResult
from ..data.obstacle_data import InputPattern, ObstacleType
from ..data.stage_data import StageData
from ..data.stage_json import STAGE_BGMS
from ..data.stage_repository import StageEntry, StageRepository
from ..data.stage_validation import MAX_DISTANCE, MAX_SPEED, MAX_RADIUS
from ..editor.gui import Button, Rect, panel, short
from ..editor.stage_document import PRESETS, StageDocument
from ..editor.test_play import Simulation, make_test_session
from ..gameplay.game_session import GameSession

EDITOR_WIDTH, EDITOR_HEIGHT = 512, 288
LIST = Rect(6, 27, 100, 124)
PREVIEW = Rect(110, 27, 240, 124)
TIMELINE = Rect(6, 155, 344, 119)
INSPECTOR = Rect(354, 27, 152, 247)
PLOT = Rect(65, 185, 280, 76)
SCROLLBAR = Rect(238, 263, 107, 10)
PATTERN_LABELS = {InputPattern.SINGLE_PRESS: "TAP", InputPattern.HOLD: "HOLD", InputPattern.RAPID_PRESS: "RAPID"}
LANE_HEIGHT = 18
KINDS = tuple(ObstacleType)
KIND_COLORS = (12, 11, 9, 14)
KIND_SPRITES = (SpriteId.REVIEW, SpriteId.MEETING, SpriteId.SPECIFICATION, SpriteId.FEEDBACK)
LIST_ROWS = 5


@dataclass
class TextDialog:
    """数値・名前をクリックして編集するモーダル入力欄。"""

    title: str
    text: str
    apply: Callable[[str], None]
    error: str = ""
    replace_on_type: bool = True


@dataclass
class ConfirmDialog:
    """未保存・公開操作の確認ダイアログ。"""

    title: str
    detail: str
    actions: tuple[tuple[str, Callable[[], None]], ...]


class StageEditorScene(Scene):
    """GUIを描画し、操作をStageDocument/Repositoryへ委譲する。

    Appがこのインスタンスを保持してテスト後に戻すので、編集状態や
    Undo/Redo、ズーム、選択情報をファイルへ保存せず維持できる。
    """

    def __init__(self, repository: StageRepository, resources: ResourceManager,
                 audio: AudioManager, on_back: Callable[[], None],
                 on_test: Callable[["StageEditorScene", GameSession, bool], None]) -> None:
        """依存クラスと遷移コールバックを受け取る。"""
        self._repository = repository
        self._resources = resources
        self._audio = audio
        self._on_back = on_back
        self._on_test = on_test
        self._entries: tuple[StageEntry, ...] = ()
        self._list_scroll = 0
        self._document: StageDocument | None = None
        self._stage_tab = True
        self._kind = KINDS[0]
        self._cursor = 130.0
        self._offset = 0.0
        self._span = 720.0
        self._snap = True
        self._drag_x: int | None = None
        self._drag_distance = 0.0
        self._scroll_drag = False
        self._scroll_grab = 0.0
        self._cursor_drag = False
        self._pan_drag: tuple[int, float] | None = None
        self._palette_drag: ObstacleType | None = None
        self._issue_index = 0
        self._mouse = (0, 0)
        self._status = "Select a stage or create a new one"
        self._dialog: TextDialog | ConfirmDialog | None = None
        self._simulation: Simulation | None = None
        self._sim_stage: StageData | None = None
        self._test_speed: float | None = None
        self._preset_index = 0
        self._refresh()
        if self._entries:
            first = next((e for e in self._entries if not e.error), None)
            if first is not None:
                self._load(first.stage_id)

    @property
    def document(self) -> StageDocument | None:
        """編集中ドキュメントを参照する（テスト・App連携用）。"""
        return self._document

    def on_enter(self) -> None:
        """制作画面のみ大きな論理解像度・マウスカーソルを使う。"""
        pyxel.resize(EDITOR_WIDTH, EDITOR_HEIGHT)
        pyxel.mouse(True)
        self._audio.play_bgm(BgmId.STAGE_SELECT)

    def on_exit(self) -> None:
        """本編やテストプレイの前に元の画面サイズと操作設定へ戻す。"""
        if self._document:
            self._document.end_drag()
        self._drag_x = None
        self._scroll_drag = False
        self._cursor_drag = False
        self._pan_drag = None
        self._palette_drag = None
        pyxel.mouse(False)
        pyxel.resize(SCREEN_WIDTH, SCREEN_HEIGHT)

    def receive_test_result(self, result: GameResult | None, single: bool) -> None:
        """テスト終了・中断の結果をステータスへ表示する。スコア登録は行わない。"""
        if result is None:
            self._status = "Test stopped - editing state retained"
        elif single:
            self._status = f"Gimmick test: {'SUCCESS' if result.destroyed_count else 'MISS'} / dist {result.distance:.1f}"
        else:
            self._status = f"Test {'CLEAR' if result.cleared else 'OVER'}  {result.distance:.1f}m  +{result.score} days  broke {result.destroyed_count}"

    def _refresh(self) -> None:
        """ディスク上の一覧を再取得し、スクロールを範囲内にする。"""
        self._entries = self._repository.entries()
        self._list_scroll = max(0, min(self._list_scroll, max(0, len(self._entries) - LIST_ROWS)))

    def _set_document(self, stage: StageData, *, saved: bool) -> None:
        """新しいステージを表示し、カメラと選択状態を初期化する。"""
        self._document = StageDocument(stage, saved=saved)
        self._cursor = min(130.0, max(1, stage.goal_distance - 1))
        self._stage_tab = True
        self._test_speed = None
        self._simulation = None
        self._sim_stage = None
        self._issue_index = 0
        self._fit()

    def _load(self, stage_id: int) -> None:
        """指定したステージを読み込む。エラー時は現状の編集を保持する。"""
        try:
            stage = self._repository.load(stage_id)
        except (OSError, ValueError) as exc:
            self._status = f"Load failed: {exc}"
            return
        self._set_document(stage, saved=True)
        self._status = f"Loaded stage {stage_id:02}"

    def _guard(self, action: Callable[[], None]) -> None:
        """未保存なら保存・破棄・中止を選択してから操作を進める。"""
        if self._document is None or not self._document.dirty:
            action()
            return

        def save_then() -> None:
            """保存成功時のみ次の操作へ移行する。"""
            if self._save():
                action()

        self._dialog = ConfirmDialog("UNSAVED CHANGES", "Save your work before leaving?",
                                     (("SAVE", save_then), ("DISCARD", action), ("CANCEL", lambda: None)))

    def _new(self, duplicate: bool = False) -> None:
        """新規/複製用の未使用IDを確保して、未保存ドキュメントを開く。"""
        source = self._document.stage if self._document else None

        def create() -> None:
            """必要に応じて既存の編集内容を複製する。"""
            try:
                stage_id = self._repository.next_id(source.stage_id if source else 0)
                if duplicate and source is not None:
                    stage = replace(source, stage_id=stage_id, name=(source.name + " Copy")[:40], playable=False)
                else:
                    stage = StageData(stage_id, f"Stage {stage_id:02}", 800, playable=False, bgm=STAGE_BGMS[0])
                self._set_document(stage, saved=False)
                self._status = "New draft - Save to add it to the stage list"
            except (ValueError, OSError) as exc:
                self._status = str(exc)

        self._guard(create)

    def _save(self) -> bool:
        """下書きを保存し、成功時だけ未保存マークを解除する。"""
        doc = self._document
        if doc is None:
            return False
        try:
            self._repository.save(doc.stage)
            doc.mark_saved()
            self._refresh()
            for i, entry in enumerate(self._entries):
                if entry.stage_id == doc.stage.stage_id:
                    self._list_scroll = max(0, min(i, max(0, len(self._entries) - LIST_ROWS)))
                    break
            self._status = "Draft saved (published data unchanged)"
            return True
        except (OSError, ValueError) as exc:
            self._status = f"Save failed: {exc}"
            return False

    def _publish(self) -> None:
        """検証後、明示的な確認を経て本編データを更新する。"""
        doc = self._document
        if doc is None or not self._valid():
            return

        def publish() -> None:
            """公開JSONへ保存して一覧を再読み込みする。"""
            try:
                public = self._repository.publish(doc.stage)
                doc.mark_saved(public)
                self._refresh()
                self._status = "Published! Play from normal Stage Select"
            except (OSError, ValueError) as exc:
                self._status = f"Publish failed: {exc}"

        self._dialog = ConfirmDialog("PUBLISH STAGE", "Replace public JSON? Existing scores keep Stage ID.",
                                     (("PUBLISH", publish), ("CANCEL", lambda: None)))

    def _valid(self) -> bool:
        """テスト・公開できる状態かを検証し、問題があれば表示する。"""
        if self._document is None:
            return False
        issues = self._document.issues()
        if issues:
            self._status = f"Fix {len(issues)} issue(s): {issues[0].message}"
            return False
        return True

    def _test(self, single: bool = False) -> None:
        """保存前の不変データを渡し、通常のゲーム画面で試す。"""
        doc = self._document
        if doc is None or (not single and not self._valid()):
            return
        selected = doc.selected
        if single and len(selected) != 1:
            self._status = "Select exactly one gimmick for single test"
            return
        try:
            # テスト初速はステージ本体のパラメータ範囲内に制限する。
            speed = self._test_speed
            if speed is not None:
                speed = max(doc.stage.flight.minimum_speed, min(doc.stage.flight.maximum_speed, speed))
            session = make_test_session(doc.stage, selected[0] if single else None, speed)
            self._on_test(self, session, single)
        except ValueError as exc:
            self._status = str(exc)

    def _simulate(self) -> None:
        """成功入力・無入力の2試行を準備する。"""
        if not self._valid() or self._document is None:
            return
        self._sim_stage = self._document.stage
        self._simulation = Simulation(self._sim_stage)
        self._status = "Simulating perfect timing and no input..."

    def _fit(self) -> None:
        """タイムライン全体が表示される倍率に戻す。"""
        if self._document:
            self._span = max(10.0, min(MAX_DISTANCE, self._document.stage.goal_distance))
        self._offset = 0.0

    def _clamp_view(self) -> None:
        """表示範囲をステージの距離内に収める。"""
        goal = max(10.0, min(MAX_DISTANCE, self._document.stage.goal_distance)) if self._document else 720
        self._span = max(10.0, min(goal, self._span))
        self._offset = max(0.0, min(goal - self._span, self._offset))

    def _zoom(self, factor: float, focus: float | None = None) -> None:
        """カーソルの位置を基準にタイムライン表示範囲を変更する。"""
        anchor = self._offset + self._span / 2 if focus is None else focus
        ratio = (anchor - self._offset) / self._span
        self._span *= factor
        self._clamp_view()
        self._offset = anchor - self._span * ratio
        self._clamp_view()

    def _pan(self, fraction: float) -> None:
        """表示範囲の一定割合ずつ左右に移動する。"""
        self._offset += self._span * fraction
        self._clamp_view()

    def _distance(self, x: int) -> float:
        """タイムライン上のマウスXを飛行距離へ変換する。"""
        return self._offset + (x - PLOT.x) / PLOT.w * self._span

    def _screen_x(self, distance: float) -> int:
        """飛行距離を現在のタイムライン上のX座標へ変換する。"""
        return round(PLOT.x + (distance - self._offset) / self._span * PLOT.w)

    def _snap_distance(self, value: float) -> float:
        """スナップONなら10刻み、OFFなら小数第1位に丸める。"""
        return round(value / 10) * 10.0 if self._snap else round(value, 1)

    def _add(self) -> None:
        """選択トラックとプレイヘッドの位置にギミックを追加する。"""
        doc = self._document
        if not doc:
            return
        distance = max(1, min(doc.stage.goal_distance - 1, self._cursor))
        if doc.add(self._kind, distance):
            self._stage_tab = False
            self._status = "Gimmick added - drag or edit Inspector"
        else:
            self._status = "Gimmick limit reached"

    def _request_text(self, title: str, text: str, apply: Callable[[str], None]) -> None:
        """クリックした入力欄の編集をモーダルで開始する。"""
        self._dialog = TextDialog(title, text, apply)

    def _number_buttons(self, x: int, y: int, label: str, value: float, step: float,
                        lower: float, upper: float, setter: Callable[[float], None]) -> list[Button]:
        """値欄（直接入力）と増減ボタンを生成する。入力値は許容範囲に制限する。"""
        def set_value(text: str) -> None:
            """有限の数値文字列のみ受理する。"""
            number = float(text)
            if not math.isfinite(number) or not lower <= number <= upper:
                raise ValueError(f"Range: {lower:g} to {upper:g}")
            setter(round(number, 3))

        def step_value(delta: float) -> None:
            """マウスで数値を増減する。"""
            setter(round(max(lower, min(upper, value + delta)), 3))

        return [
            Button(Rect(x + 68, y, 16, 13), "-", lambda: step_value(-step)),
            Button(Rect(x + 86, y, 38, 13), f"{value:g}",
                   lambda: self._request_text(label, f"{value:g}", set_value)),
            Button(Rect(x + 126, y, 16, 13), "+", lambda: step_value(step)),
        ]

    def _change_stage(self, **changes) -> None:
        """ステージの一部パラメータをUndo可能な変更として反映する。"""
        if self._document:
            self._document.apply(replace(self._document.stage, **changes))
            self._clamp_view()

    def _change_flight(self, key: str, value: float) -> None:
        """ステージの飛行設定を一項目変更する。"""
        if self._document:
            self._change_stage(flight=replace(self._document.stage.flight, **{key: value}))

    def _change_name(self, name: str) -> None:
        """名前の空文字や長過ぎる値を拒否する。"""
        if not name.strip() or len(name) > 40:
            raise ValueError("Name must be 1-40 characters")
        self._change_stage(name=name.strip())

    def _cycle_bgm(self) -> None:
        """ステージ用の既存BGMを切り替える。"""
        if self._document:
            current = self._document.stage.bgm or STAGE_BGMS[0]
            self._change_stage(bgm=STAGE_BGMS[(STAGE_BGMS.index(current) + 1) % len(STAGE_BGMS)])

    def _cycle_type(self) -> None:
        """選択ギミックの種類を次の候補に変更する。"""
        if self._document and self._document.selected:
            current = self._document.selected[0].obstacle_type
            self._document.edit_selected(obstacle_type=KINDS[(KINDS.index(current) + 1) % len(KINDS)])

    def _set_pattern(self, pattern: InputPattern) -> None:
        """選択中のギミック全てに入力方式を適用する。"""
        if self._document:
            self._document.edit_selected(input_pattern=pattern)

    def _set_rapid_count(self, value: float) -> None:
        """連打回数は整数だけを受け付ける。"""
        if not float(value).is_integer():
            raise ValueError("Press count must be an integer")
        if self._document:
            self._document.edit_selected(rapid_count=int(value))

    def _change_test_speed(self, speed: float | None) -> None:
        """テスト時だけ使う初速を保持する（正式JSONには含めない）。"""
        self._test_speed = speed

    def _field_rows(self) -> list[tuple[str, float, float, float, float, Callable[[float], None]]]:
        """Inspectorに表示する編集可能な数値行を返す。"""
        doc = self._document
        if doc is None:
            return []
        stage = doc.stage
        if self._stage_tab:
            f = stage.flight
            rows = [("Goal", stage.goal_distance, 10, 1, MAX_DISTANCE,
                     lambda v: self._change_stage(goal_distance=v))]
            fields = (
                ("Initial speed", "initial_speed", f.initial_speed, 5, 0.1, MAX_SPEED),
                ("Max speed", "maximum_speed", f.maximum_speed, 5, 0.1, MAX_SPEED),
                ("Min speed", "minimum_speed", f.minimum_speed, 1, 0.1, MAX_SPEED),
                ("Deceleration", "deceleration", f.deceleration, 1, 0, MAX_SPEED),
                ("Default boost", "boost_speed", f.boost_speed, 5, 0, MAX_SPEED),
                ("Distance/day", "distance_per_day", f.distance_per_day, 1, 0.1, MAX_DISTANCE),
            )
            for label, key, value, step, lower, upper in fields:
                rows.append((label, value, step, lower, upper, lambda v, k=key: self._change_flight(k, v)))
            rows.append(("Test speed", self._test_speed if self._test_speed is not None else f.initial_speed,
                         5, 0.1, MAX_SPEED, self._change_test_speed))
            return rows

        selected = doc.selected
        if not selected:
            return []
        item = selected[0]
        timing = item.timing or TIMING
        rows = []
        if len(selected) == 1:
            rows.append(("Distance", item.distance, 10, 1, MAX_DISTANCE,
                         lambda v: doc.edit_selected(distance=v)))
        rows.append(("Boost", item.boost_speed if item.boost_speed is not None else stage.flight.boost_speed,
                     5, 0, MAX_SPEED, lambda v: doc.edit_selected(boost_speed=v)))
        rows.append(("Miss loss", item.miss_penalty, 5, 0, MAX_SPEED,
                     lambda v: doc.edit_selected(miss_penalty=v)))
        if item.input_pattern is InputPattern.RAPID_PRESS:
            rows.append(("Approach", timing.approach_distance, 5, 1, MAX_DISTANCE,
                         lambda v: doc.edit_timing("approach_distance", v)))
            rows.append(("Press count", item.rapid_count, 1, 1, MAX_RAPID_COUNT, self._set_rapid_count))
            return rows

        fields = (
            ("Approach", "approach_distance", timing.approach_distance, 5, 1, MAX_DISTANCE),
            ("Min radius", "min_radius", timing.min_radius, 1, 1, MAX_RADIUS),
            ("Max radius", "max_radius", timing.max_radius, 1, 1, MAX_RADIUS),
            ("Target radius", "target_radius", timing.target_radius, 0.5, 1, MAX_RADIUS),
            ("Tolerance", "tolerance", timing.tolerance, 0.5, 0.1, MAX_RADIUS),
        )
        for label, key, value, step, lower, upper in fields:
            rows.append((label, value, step, lower, upper, lambda v, k=key: doc.edit_timing(k, v)))
        if item.input_pattern is InputPattern.HOLD:
            rows.append(("Hold sec", item.hold_seconds, 0.05, MIN_HOLD_SECONDS, MAX_HOLD_SECONDS,
                         lambda v: doc.edit_selected(hold_seconds=v)))
        return rows

    def _cycle_preset(self) -> None:
        """プリセット候補を順番に切り替える。適用は別ボタンで行う。"""
        self._preset_index = (self._preset_index + 1) % len(PRESETS)

    def _focus_issue(self) -> None:
        """検証エラーを順に選択し、そのギミックの位置・詳細へ移動する。"""
        doc = self._document
        if not doc:
            return
        issues = doc.issues()
        if not issues:
            self._status = "Validation OK - ready to test or publish"
            return

        issue = issues[self._issue_index % len(issues)]
        self._issue_index += 1
        self._status = f"{self._issue_index % len(issues) or len(issues)}/{len(issues)}: {issue.message}"
        item = next((o for o in doc.stage.obstacles if o.gimmick_id == issue.gimmick_id), None)
        if item is not None:
            doc.select(item.gimmick_id)
            self._stage_tab = False
            self._cursor = item.distance
            self._offset = item.distance - self._span / 2
            self._clamp_view()
        else:
            self._stage_tab = True

    def _scroll_thumb(self) -> tuple[float, float, float]:
        """描画と操作共通のつまみ左端・幅・全距離を返す。"""
        goal = max(10.0, min(MAX_DISTANCE, self._document.stage.goal_distance)) if self._document else 10.0
        width = min(SCROLLBAR.w, max(12, SCROLLBAR.w * self._span / goal))
        left = SCROLLBAR.x + (SCROLLBAR.w - width) * self._offset / max(1, goal - self._span)
        return left, width, goal

    def _scroll_to_mouse(self, mouse_x: int) -> None:
        """クリックしたつまみ内の相対位置を維持して横スクロールする。"""
        _, width, goal = self._scroll_thumb()
        ratio = (mouse_x - SCROLLBAR.x - self._scroll_grab) / max(1, SCROLLBAR.w - width)
        self._offset = max(0, min(1, ratio)) * max(0, goal - self._span)

    def _move_cursor(self, mouse_x: int) -> None:
        """黄色いプレイヘッドをマウス位置へスナップさせる。"""
        if self._document:
            self._cursor = max(1, min(self._document.stage.goal_distance - 1,
                                      self._snap_distance(self._distance(mouse_x))))

    def _set_tab(self, stage: bool) -> None:
        """Inspectorでステージ設定またはギミック設定を表示する。"""
        self._stage_tab = stage

    def _scroll_list(self, delta: int) -> None:
        """ステージ一覧をスクロールする。"""
        self._list_scroll = max(0, min(max(0, len(self._entries) - LIST_ROWS), self._list_scroll + delta))

    def _set_snap(self) -> None:
        """10距離刻みのスナップを切り替える。"""
        self._snap = not self._snap

    def _buttons(self) -> list[Button]:
        """現在の状態と共通の矩形定義からクリック可能な部品を作る。"""
        doc = self._document
        has = doc is not None
        selected = bool(doc and doc.selection)
        buttons = [
            Button(Rect(6, 6, 34, 15), "NEW", self._new),
            Button(Rect(42, 6, 38, 15), "COPY", lambda: self._new(True), enabled=has),
            Button(Rect(82, 6, 36, 15), "SAVE", self._save, enabled=has, accent=True),
            Button(Rect(120, 6, 48, 15), "PUBLISH", self._publish, enabled=has),
            Button(Rect(170, 6, 42, 15), "UNDO", lambda: doc.undo(), enabled=bool(doc and doc.can_undo)),
            Button(Rect(214, 6, 42, 15), "REDO", lambda: doc.redo(), enabled=bool(doc and doc.can_redo)),
            Button(Rect(258, 6, 58, 15), "FULL TEST", self._test, enabled=has, accent=True),
            Button(Rect(318, 6, 58, 15), "ONE TEST", lambda: self._test(True), enabled=bool(doc and len(doc.selected) == 1)),
            Button(Rect(378, 6, 58, 15), "SIMULATE", self._simulate, enabled=has),
            Button(Rect(462, 6, 44, 15), "BACK", lambda: self._guard(self._on_back)),
            Button(Rect(11, 135, 21, 12), "^", lambda: self._scroll_list(-1)),
            Button(Rect(34, 135, 21, 12), "v", lambda: self._scroll_list(1)),
            Button(Rect(58, 135, 43, 12), "RELOAD", lambda: self._guard(lambda: self._load(doc.stage.stage_id)), enabled=has),
        ]
        for row, entry in enumerate(self._entries[self._list_scroll:self._list_scroll + LIST_ROWS]):
            buttons.append(Button(Rect(10, 42 + row * 18, 92, 16),
                                  f"{entry.stage_id:02} {short(entry.name, 15)}",
                                  lambda e=entry: self._guard(lambda: self._load(e.stage_id)),
                                  active=bool(doc and doc.stage.stage_id == entry.stage_id), font=self._resources.font))
        buttons.extend([
            Button(Rect(11, 169, 38, 13), "+ADD", self._add, enabled=has, accent=True),
            Button(Rect(51, 169, 27, 13), "DEL", lambda: doc.delete(), enabled=selected),
            Button(Rect(80, 169, 32, 13), "DUP", lambda: doc.duplicate(), enabled=selected),
            Button(Rect(117, 169, 22, 13), "<", lambda: self._pan(-0.25), enabled=has),
            Button(Rect(141, 169, 22, 13), ">", lambda: self._pan(0.25), enabled=has),
            Button(Rect(167, 169, 22, 13), "-", lambda: self._zoom(1.5), enabled=has),
            Button(Rect(191, 169, 22, 13), "+", lambda: self._zoom(0.67), enabled=has),
            Button(Rect(217, 169, 28, 13), "FIT", self._fit, enabled=has),
            Button(Rect(249, 169, 48, 13), "SNAP ON" if self._snap else "SNAP OFF", self._set_snap, active=self._snap),
            Button(Rect(358, 42, 68, 14), "STAGE", lambda: self._set_tab(True), active=self._stage_tab),
            Button(Rect(430, 42, 72, 14), "GIMMICK", lambda: self._set_tab(False), active=not self._stage_tab),
        ])
        if not doc:
            return buttons
        if self._stage_tab:
            buttons.extend([
                Button(Rect(422, 60, 79, 13), short(doc.stage.name, 18), lambda: self._request_text("STAGE NAME", doc.stage.name, self._change_name), font=self._resources.font),
                Button(Rect(422, 75, 79, 13), doc.stage.bgm or STAGE_BGMS[0], self._cycle_bgm),
                Button(Rect(358, 247, 142, 14), "RESET TEST SPEED", lambda: self._change_test_speed(None)),
            ])
        elif selected:
            item = doc.selected[0]
            buttons.extend([
                Button(Rect(422, 60, 79, 13), item.obstacle_type.value, self._cycle_type),
                Button(Rect(358, 229, 68, 14), tuple(PRESETS)[self._preset_index], self._cycle_preset),
                Button(Rect(430, 229, 70, 14), "APPLY PRESET", lambda: doc.apply_preset(tuple(PRESETS)[self._preset_index]), accent=True),
                Button(Rect(358, 246, 68, 14), "DUPLICATE", doc.duplicate),
                Button(Rect(430, 246, 70, 14), "DELETE", doc.delete),
            ])
            for index, (pattern, label) in enumerate(PATTERN_LABELS.items()):
                buttons.append(Button(Rect(359 + index * 48, 75, 46, 13), label,
                                      lambda p=pattern: self._set_pattern(p), active=item.input_pattern is pattern))
        errors = doc.issues()
        buttons.append(Button(Rect(299, 169, 47, 13), f"{len(errors)} ERR" if errors else "VALID", self._focus_issue, active=bool(errors)))
        for index, (label, value, step, low, high, setter) in enumerate(self._field_rows()):
            buttons.extend(self._number_buttons(359, 93 + index * (17 if self._stage_tab else 15), label, value, step, low, high, setter))
        return buttons

    def _click_plot(self, frame: InputFrame) -> None:
        """トラック上のマーカーを選択するか、プレイヘッドを移動する。"""
        doc = self._document
        if doc is None:
            return
        lane = (frame.mouse_y - PLOT.y - 4) // LANE_HEIGHT
        if not 0 <= lane < len(KINDS):
            self._move_cursor(frame.mouse_x)
            self._cursor_drag = True
            return
        self._kind = KINDS[lane]
        candidates = [o for o in doc.stage.obstacles if o.obstacle_type is self._kind
                      and abs(self._screen_x(o.distance) - frame.mouse_x) <= 7]
        if not candidates:
            if not frame.shift:
                doc.selection.clear()
            self._move_cursor(frame.mouse_x)
            self._cursor_drag = True
            self._stage_tab = False
            return

        item = min(candidates, key=lambda o: abs(self._screen_x(o.distance) - frame.mouse_x))
        if frame.shift or item.gimmick_id not in doc.selection:
            doc.select(item.gimmick_id, toggle=frame.shift)
        self._stage_tab = False
        self._cursor = item.distance
        if item.gimmick_id in doc.selection:
            doc.begin_drag()
            self._drag_x = frame.mouse_x
            self._drag_distance = item.distance

    def _click_preview(self, frame: InputFrame) -> None:
        """プレビューのギミックを直接選択するか、カーソルを移動する。"""
        doc = self._document
        if not doc:
            return

        distance = self._offset + (frame.mouse_x - 114) / 231 * self._span
        candidates = [o for o in doc.stage.obstacles if abs(o.distance - distance) <= self._span * 12 / 231]
        if candidates:
            item = min(candidates, key=lambda o: abs(o.distance - distance))
            doc.select(item.gimmick_id, toggle=frame.shift)
            self._kind = item.obstacle_type
            self._cursor = item.distance
            self._stage_tab = False
        else:
            self._cursor = max(1, min(doc.stage.goal_distance - 1, self._snap_distance(distance)))

    def _update_dialog(self, frame: InputFrame) -> None:
        """モーダル表示中は背後のボタンやショートカットを処理しない。"""
        dialog = self._dialog
        if dialog is None:
            return
        if frame.back_pressed:
            self._dialog = None
            return
        if isinstance(dialog, TextDialog):
            if frame.text and not frame.ctrl:
                text = "".join(ch for ch in frame.text if ch.isprintable())
                dialog.text = ((dialog.text if not dialog.replace_on_type else "") + text)[:40]
                dialog.replace_on_type = False
            if frame.backspace_pressed:
                dialog.text = "" if dialog.replace_on_type else dialog.text[:-1]
                dialog.replace_on_type = False
            if frame.enter_pressed or (frame.mouse_pressed and Rect(270, 164, 70, 17).contains(*self._mouse)):
                try:
                    dialog.apply(dialog.text)
                    self._dialog = None
                except (ValueError, OverflowError) as exc:
                    dialog.error = str(exc)
            elif frame.mouse_pressed and Rect(172, 164, 70, 17).contains(*self._mouse):
                self._dialog = None
            return
        for i, (_, action) in enumerate(dialog.actions):
            if frame.mouse_pressed and Rect(139 + i * 79, 164, 75, 17).contains(*self._mouse):
                self._dialog = None
                action()
                return

    def update(self, frame: InputFrame) -> None:
        """マウス、キーボード、テストシミュレーションを1フレーム更新する。"""
        self._mouse = (frame.mouse_x, frame.mouse_y)
        doc = self._document
        if self._simulation and self._sim_stage != (doc.stage if doc else None):
            self._simulation = None
        if self._simulation and not self._simulation.done:
            self._simulation.update()
            if self._simulation.done:
                self._status = "Simulation finished - see results above timeline"

        if self._dialog:
            self._update_dialog(frame)
            return
        if frame.back_pressed or frame.quit_pressed:
            self._guard(self._on_back)
            return
        if self._palette_drag is not None:
            # レーン名をパレットとしてドラッグし、タイムラインへ直接追加する。
            if frame.mouse_released or not frame.mouse_held:
                if PLOT.contains(*self._mouse) and doc:
                    self._kind = self._palette_drag
                    self._cursor = max(1, min(doc.stage.goal_distance - 1, self._snap_distance(self._distance(frame.mouse_x))))
                    self._add()
                self._palette_drag = None
            return
        if self._pan_drag is not None:
            start_x, start_offset = self._pan_drag
            if frame.middle_held or frame.middle_released:
                self._offset = start_offset - (frame.mouse_x - start_x) / PLOT.w * self._span
                self._clamp_view()
            if frame.middle_released or not frame.middle_held:
                self._pan_drag = None
            return
        if self._cursor_drag:
            if frame.mouse_held or frame.mouse_released:
                self._move_cursor(frame.mouse_x)
            if frame.mouse_released or not frame.mouse_held:
                self._cursor_drag = False
            return
        if self._scroll_drag:
            if frame.mouse_held or frame.mouse_released:
                self._scroll_to_mouse(frame.mouse_x)
            if frame.mouse_released or not frame.mouse_held:
                self._scroll_drag = False
            return
        if doc and self._drag_x is not None:
            if frame.mouse_held or frame.mouse_released:
                target = self._snap_distance(self._drag_distance + (frame.mouse_x - self._drag_x) / PLOT.w * self._span)
                if frame.mouse_x != self._drag_x:
                    doc.drag(target - self._drag_distance)
                else:
                    doc.drag(0)
                # ドラッグした先にプレイヘッドも追従する。複数選択時も相対移動を保持。
                self._cursor = max(1, min(doc.stage.goal_distance - 1, target))
            if frame.mouse_released or not frame.mouse_held:
                doc.end_drag()
                self._drag_x = None
            return

        if doc:
            if frame.editor_save:
                self._save()
                return
            if frame.editor_undo:
                doc.undo()
                self._clamp_view()
                return
            if frame.editor_redo:
                doc.redo()
                self._clamp_view()
                return
            if frame.editor_duplicate:
                doc.duplicate()
                return
            if frame.delete_pressed:
                doc.delete()
                return
            if frame.editor_test:
                self._test()
                return
        if frame.mouse_wheel:
            if LIST.contains(*self._mouse):
                self._scroll_list(-frame.mouse_wheel)
            elif TIMELINE.contains(*self._mouse):
                if frame.shift:
                    self._pan(-0.12 * frame.mouse_wheel)
                else:
                    self._zoom(0.8 ** frame.mouse_wheel, self._distance(frame.mouse_x))
            return

        if frame.middle_pressed and PLOT.contains(*self._mouse):
            self._pan_drag = (frame.mouse_x, self._offset)
            return

        if frame.mouse_pressed:
            for button in self._buttons():
                if button.enabled and button.rect.contains(*self._mouse):
                    button.action()
                    return
            if SCROLLBAR.contains(*self._mouse):
                left, width, _ = self._scroll_thumb()
                self._scroll_grab = frame.mouse_x - left if left <= frame.mouse_x <= left + width else width / 2
                self._scroll_drag = True
                self._scroll_to_mouse(frame.mouse_x)
            elif PLOT.contains(*self._mouse):
                self._click_plot(frame)
            elif Rect(111, 41, 238, 76).contains(*self._mouse):
                self._click_preview(frame)
            elif Rect(10, PLOT.y + 4, 53, PLOT.h - 4).contains(*self._mouse):
                lane = min(3, (frame.mouse_y - PLOT.y - 4) // LANE_HEIGHT)
                self._kind = KINDS[lane]
                self._palette_drag = self._kind

    def _draw_preview(self) -> None:
        """現在の表示範囲を横方向の簡易ワールドとしてプレビューする。"""
        doc = self._document
        panel(PREVIEW, "STAGE PREVIEW")
        if not doc:
            pyxel.text(118, 58, "Create or load a stage", 7)
            return
        # 既存のゲーム素材を使い、実際のギミックの種類を視覚的に把握できるようにする。
        pyxel.clip(111, 41, 238, 76)
        pyxel.rect(111, 41, 238, 76, 12)
        self._resources.draw_sprite(SpriteId.CLOUDS, 111, 42)
        self._resources.draw_sprite(SpriteId.DISTANT_CITY, 111, 68)
        self._resources.draw_sprite(SpriteId.NEAR_CITY, 111, 89)
        for obstacle in doc.stage.obstacles:
            x = 114 + (obstacle.distance - self._offset) / self._span * 231
            if 96 < x < 365:
                index = KINDS.index(obstacle.obstacle_type)
                self._resources.draw_sprite(KIND_SPRITES[index], x - 12, 70)
                if obstacle.gimmick_id in doc.selection:
                    pyxel.rectb(x - 14, 68, 28, 34, 10)
                pyxel.text(x - 8, 105, f"{obstacle.distance:g}"[:8], 7)
        x = 114 + (self._cursor - self._offset) / self._span * 231
        pyxel.line(x, 41, x, 116, 10)
        self._resources.draw_sprite(SpriteId.DEADLINE, x - 18, 47, scale=0.8)
        pyxel.clip()
        pyxel.text(115, 119, f"View {self._offset:.0f}-{self._offset + self._span:.0f}  /  GOAL {doc.stage.goal_distance:g}", 6)
        pyxel.text(115, 130, f"Gimmicks: {len(doc.stage.obstacles)}   Selected: {len(doc.selection)}", 7)
        if self._simulation:
            if self._simulation.done:
                perfect, missed = self._simulation.results
                def summary(result: GameResult | None) -> str:
                    """結果を小さな領域に表示する。Noneなら時間制限。"""
                    return ("CLEAR" if result.cleared else "OVER") + f" {result.distance:.0f}m" if result else "LIMIT"
                pyxel.text(115, 140, f"Auto {summary(perfect)} | No input {summary(missed)}", 11 if perfect and perfect.cleared else 10)
            else:
                pyxel.text(115, 140, f"Simulating... {self._simulation.frames} frames", 10)
        else:
            issues = doc.issues()
            tip = "Click lane to set cursor / add; drag markers"
            if issues:
                chosen = next((i for i in issues if i.gimmick_id in doc.selection), issues[0])
                tip = short(chosen.message, 56)
            pyxel.text(115, 140, tip, 8 if issues else 6)

    def _draw_timeline(self) -> None:
        """距離目盛・種類別レーン・受付範囲・マーカーを描く。"""
        panel(TIMELINE, "DISTANCE TIMELINE")
        doc = self._document
        if not doc:
            return
        errors = {issue.gimmick_id for issue in doc.issues() if issue.gimmick_id}
        pyxel.rect(PLOT.x, PLOT.y, PLOT.w, PLOT.h, 0)
        # 目盛は現在のズームに応じて10/20/50/100...刻みに変える。
        target = self._span / 5
        scale = 10 ** math.floor(math.log10(max(1, target)))
        tick = next((n * scale for n in (1, 2, 5, 10) if n * scale >= target), 10 * scale)
        pyxel.clip(PLOT.x, PLOT.y, PLOT.w, PLOT.h)
        start = math.ceil(self._offset / tick) * tick
        for i in range(12):
            distance = start + tick * i
            if distance > self._offset + self._span:
                break
            x = self._screen_x(distance)
            pyxel.line(x, PLOT.y, x, PLOT.y + PLOT.h - 1, 5)
            pyxel.text(x + 1, PLOT.y, f"{distance:g}", 6)
        for index, kind in enumerate(KINDS):
            y = PLOT.y + 4 + index * LANE_HEIGHT
            pyxel.line(PLOT.x, y + LANE_HEIGHT - 1, PLOT.x + PLOT.w - 1, y + LANE_HEIGHT - 1, 1)
            for item in doc.stage.obstacles:
                if item.obstacle_type is not kind:
                    continue
                timing = item.timing or TIMING
                x = self._screen_x(item.distance)
                begin = self._screen_x(item.distance - timing.approach_distance)
                # 灰色: 受付全体。緑: 成功半径に該当する距離区間。
                color = 8 if item.gimmick_id in errors else 5
                pyxel.rect(begin, y + 8, max(1, x - begin), 6, color)
                width = timing.max_radius - timing.min_radius
                if item.gimmick_id in errors:
                    pass  # エラー帯を緑で上書きしない。
                elif item.input_pattern is InputPattern.RAPID_PRESS:
                    pyxel.rect(begin, y + 8, max(1, x - begin), 6, 11)
                elif width > 0:
                    low = max(0, (timing.target_radius - timing.tolerance - timing.min_radius) / width)
                    high = min(1, (timing.target_radius + timing.tolerance - timing.min_radius) / width)
                    hit_start = self._screen_x(item.distance - timing.approach_distance * high)
                    hit_end = self._screen_x(item.distance - timing.approach_distance * low)
                    if hit_end >= hit_start:
                        pyxel.rect(hit_start, y + 8, max(1, hit_end - hit_start), 6, 11)
                pyxel.rect(x - 4, y + 6, 9, 10, KIND_COLORS[index])
                pyxel.rectb(x - 5, y + 5, 11, 12, 10 if item.gimmick_id in doc.selection else 8 if item.gimmick_id in errors else 7)
                tag = PATTERN_LABELS[item.input_pattern][0]
                pyxel.text(x - 2, y + 8, tag, 0)
                if item.gimmick_id in doc.selection:
                    pyxel.text(x - 9, y, f"{item.distance:g}", 10)
        pyxel.line(self._screen_x(self._cursor), PLOT.y + 3, self._screen_x(self._cursor), PLOT.y + PLOT.h - 1, 10)
        pyxel.clip()
        for index, kind in enumerate(KINDS):
            y = PLOT.y + 4 + index * LANE_HEIGHT
            pyxel.rect(11, y + 1, 51, 16, 5 if self._kind is kind else 1)
            pyxel.rect(13, y + 5, 4, 7, KIND_COLORS[index])
            pyxel.text(21, y + 6, kind.value[:10], 10 if self._kind is kind else 7)
        pyxel.text(11, 265, f"Cursor {self._cursor:g} | T/H/R  Gray: range Green: hit", 6)
        left, thumb_width, _ = self._scroll_thumb()
        pyxel.rect(SCROLLBAR.x, SCROLLBAR.y, SCROLLBAR.w, SCROLLBAR.h, 0)
        pyxel.rectb(SCROLLBAR.x, SCROLLBAR.y, SCROLLBAR.w, SCROLLBAR.h, 5)
        pyxel.rect(left, SCROLLBAR.y + 1, thumb_width, SCROLLBAR.h - 2, 10 if self._scroll_drag else 6)

    def _draw_inspector(self) -> None:
        """選択中のステージ・ギミックの編集欄を描画する。"""
        panel(INSPECTOR, "INSPECTOR")
        doc = self._document
        if not doc:
            return
        if self._stage_tab:
            pyxel.text(359, 64, "Name", 6)
            pyxel.text(359, 79, "BGM", 6)
            pyxel.text(359, 239, f"Stage ID: {doc.stage.stage_id} (fixed)", 6)
        elif not doc.selected:
            pyxel.text(359, 65, "Select a timeline marker", 6)
            pyxel.text(359, 78, "Shift: multi-select", 7)
            return
        else:
            pyxel.text(359, 64, "Type", 6)
            if len(doc.selected) > 1:
                pyxel.text(359, 264, "Applies to all selected", 10)
            else:
                pyxel.text(359, 264, short(doc.selected[0].gimmick_id, 32), 6)

        for i, (label, _value, _step, _low, _high, _setter) in enumerate(self._field_rows()):
            pyxel.text(359, 97 + (17 if self._stage_tab else 15) * i, label, 6)

    def _draw_dialog(self) -> None:
        """クリック・入力対象を中央モーダルに限定して描画する。"""
        dialog = self._dialog
        if dialog is None:
            return
        pyxel.rect(126, 90, 264, 103, 0)
        pyxel.rectb(126, 90, 264, 103, 12)
        pyxel.text(137, 99, dialog.title, 10)
        if isinstance(dialog, TextDialog):
            pyxel.rect(137, 113, 242, 22, 1)
            pyxel.rectb(137, 113, 242, 22, 6)
            pyxel.clip(140, 114, 236, 19)
            self._resources.text(141, 119, dialog.text, 7, fallback=dialog.text)
            pyxel.clip()
            pyxel.text(137, 140, short(dialog.error or "Type a value and press Enter", 60), 8 if dialog.error else 6)
            Button(Rect(172, 164, 70, 17), "CANCEL", lambda: None).draw(*self._mouse)
            Button(Rect(270, 164, 70, 17), "APPLY", lambda: None, accent=True).draw(*self._mouse)
            return
        pyxel.text(137, 119, short(dialog.detail, 61), 7)
        for i, (label, _) in enumerate(dialog.actions):
            Button(Rect(139 + i * 79, 164, 75, 17), label, lambda: None, accent=i == 0).draw(*self._mouse)

    def draw(self) -> None:
        """パネル・タイムライン・編集欄・状態表示を描画する。"""
        pyxel.cls(0)
        pyxel.rect(0, 0, EDITOR_WIDTH, 24, 1)
        panel(LIST, "STAGES")
        self._draw_preview()
        self._draw_timeline()
        self._draw_inspector()
        for button in self._buttons():
            button.draw(*self._mouse)

        doc = self._document
        for row, entry in enumerate(self._entries[self._list_scroll:self._list_scroll + LIST_ROWS]):
            pyxel.rect(96, 46 + row * 18, 3, 7, 8 if entry.error else 10 if entry.has_draft else 11 if entry.published else 5)
        if doc:
            pyxel.text(6, 279, short(self._status, 111), 7)
            if doc.dirty:
                pyxel.text(468, 279, "*DIRTY", 10)
        else:
            pyxel.text(6, 279, short(self._status, 111), 6)
        if self._palette_drag is not None:
            # ドラッグ中は対象の種類をカーソル横に表示する。
            index = KINDS.index(self._palette_drag)
            x, y = self._mouse
            pyxel.rect(x + 4, y + 4, 44, 12, 1)
            pyxel.rectb(x + 4, y + 4, 44, 12, KIND_COLORS[index])
            pyxel.text(x + 7, y + 7, self._palette_drag.value, 7)
        self._draw_dialog()
