"""公開ステージと作業中JSONの読み書き。GUIやスコアAPIから独立。"""

from dataclasses import dataclass, replace
import json
from pathlib import Path
import re

from ..config import PROJECT_ROOT
from .stage_data import StageData
from .stage_json import MAX_STAGE_ID, stage_from_json, stage_to_json
from .stage_validation import validate_stage

MAX_FILE_SIZE = 2_000_000
FILE_PATTERN = re.compile(r"stage_(\d+)\.json$")


@dataclass(frozen=True)
class StageEntry:
    """一覧に表示するステージ。破損したファイルも問題として表示する。"""

    stage_id: int
    name: str
    has_draft: bool
    published: bool
    error: str = ""


class StageRepository:
    """公開用 assets/stages と Git管理外の runtime_data/stages を分離する。"""

    def __init__(self, official_dir: Path | None = None, draft_dir: Path | None = None) -> None:
        """保存場所を指定する。テストでは一時ディレクトリを注入できる。"""
        self.official_dir = official_dir or PROJECT_ROOT / "assets" / "stages"
        self.draft_dir = draft_dir or PROJECT_ROOT / "runtime_data" / "stages"

    def _path(self, stage_id: int, *, draft: bool) -> Path:
        """安全なファイル名を生成する。IDは正の整数に限定する。"""
        if type(stage_id) is not int or not 1 <= stage_id <= MAX_STAGE_ID:
            raise ValueError("Invalid stage ID")
        return (self.draft_dir if draft else self.official_dir) / f"stage_{stage_id:02}.json"

    def _ids(self, directory: Path) -> set[int]:
        """規約に沿うJSONのID一覧を返す。バックアップは除外する。"""
        ids = set()
        for path in directory.glob("stage_*.json"):
            match = FILE_PATTERN.fullmatch(path.name)
            if match:
                number = int(match.group(1))
                if 1 <= number <= MAX_STAGE_ID and path.name == f"stage_{number:02}.json":
                    ids.add(number)
        return ids

    def _read(self, path: Path, stage_id: int) -> StageData:
        """ファイルサイズ・JSON・IDを検証し、StageDataを返す。"""
        if path.stat().st_size > MAX_FILE_SIZE:
            raise ValueError("Stage file is too large")
        stage = stage_from_json(json.loads(path.read_text(encoding="utf-8")))
        if stage.stage_id != stage_id:
            raise ValueError("stage_id does not match filename")
        return stage

    def entries(self) -> tuple[StageEntry, ...]:
        """公開と下書きの両方を合成した一覧を取得する。"""
        official = self._ids(self.official_dir)
        drafts = self._ids(self.draft_dir)
        entries = []
        for stage_id in sorted(official | drafts):
            try:
                stage = self.load(stage_id)
                published = False
                if stage_id in official:
                    try:
                        public = self._read(self._path(stage_id, draft=False), stage_id)
                        published = public.playable and not validate_stage(public)
                    except (OSError, ValueError):
                        pass
                entries.append(StageEntry(stage_id, stage.name, stage_id in drafts, published))
            except (OSError, ValueError) as exc:
                entries.append(StageEntry(stage_id, f"Stage {stage_id}", stage_id in drafts, False, str(exc)))
        return tuple(entries)

    def load(self, stage_id: int, *, draft_first: bool = True) -> StageData:
        """下書き優先（エディタ）または公開版（本編）のデータを読み込む。"""
        draft = self._path(stage_id, draft=True)
        path = draft if draft_first and draft.exists() else self._path(stage_id, draft=False)
        return self._read(path, stage_id)

    def game_stages(self) -> tuple[StageData, ...]:
        """本編一覧を返す。不正データは開始不可とし、下書きは読まない。"""
        result = []
        for stage_id in sorted(self._ids(self.official_dir)):
            try:
                stage = self.load(stage_id, draft_first=False)
                if stage.playable and validate_stage(stage):
                    stage = replace(stage, playable=False)
                result.append(stage)
            except (OSError, ValueError):
                result.append(StageData(stage_id, f"Stage {stage_id} (invalid)", 0, playable=False))
        return tuple(result)

    def next_id(self, reserved: int = 0) -> int:
        """未使用のIDを返す。未保存の編集中IDも衝突させない。"""
        used = self._ids(self.official_dir) | self._ids(self.draft_dir) | {reserved}
        for stage_id in range(1, MAX_STAGE_ID + 1):
            if stage_id not in used:
                return stage_id
        raise ValueError("No free stage ID")

    def _write(self, path: Path, stage: StageData, tag: str) -> None:
        """一時ファイルで安全に保存し、元ファイルのバックアップを1世代保持する。"""
        path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps(stage_to_json(stage), ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if len(content.encode("utf-8")) > MAX_FILE_SIZE:
            raise ValueError("Stage file is too large")
        # 保存後に読み戻せる構造かを確認してからファイルを置換する。
        stage_from_json(json.loads(content))
        if path.exists():
            backup = self.draft_dir / "backups" / f"{tag}_{path.name}.bak"
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(path.read_bytes())
        temporary = path.with_suffix(".tmp")
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(path)

    def save(self, stage: StageData) -> None:
        """編集用JSONを保存する。配置エラーのある下書きも保存できる。"""
        self._write(self._path(stage.stage_id, draft=True), stage, "draft")

    def publish(self, stage: StageData) -> StageData:
        """検証済みの編集内容を公開用JSONへ反映し、公開版を返す。"""
        errors = validate_stage(stage)
        if errors:
            raise ValueError(errors[0].message)
        public = replace(stage, playable=True)
        # 公開するデータと下書きを一致させる。
        self.save(public)
        self._write(self._path(stage.stage_id, draft=False), public, "public")
        return public
