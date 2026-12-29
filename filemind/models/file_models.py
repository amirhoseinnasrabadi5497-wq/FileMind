"""Dataclasses shared across core engines, database, workers, and UI."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class FileEntry:
    path: str
    name: str
    extension: str
    category: str
    size: int
    modified_ts: float
    created_ts: float
    is_dir: bool = False
    is_symlink: bool = False
    is_hidden: bool = False


@dataclass(slots=True)
class DiskStats:
    mount: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    percent_used: float


@dataclass(slots=True)
class ScanResult:
    root_path: str
    files: list[FileEntry] = field(default_factory=list)
    total_files: int = 0
    total_folders: int = 0
    total_size: int = 0
    category_counts: dict[str, int] = field(default_factory=dict)
    category_sizes: dict[str, int] = field(default_factory=dict)
    extension_sizes: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    skipped_symlinks: int = 0
    skipped_system_dirs: int = 0
    duration_seconds: float = 0.0
    cancelled: bool = False
    disk: DiskStats | None = None


@dataclass(slots=True)
class DuplicateGroup:
    sha256: str
    file_size: int
    files: list[FileEntry] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.files)

    @property
    def reclaimable_bytes(self) -> int:
        return self.file_size * max(0, len(self.files) - 1)


@dataclass(slots=True)
class DuplicateScanResult:
    root_path: str
    groups: list[DuplicateGroup] = field(default_factory=list)
    total_files_scanned: int = 0
    size_candidates: int = 0
    files_hashed: int = 0
    duplicate_copies: int = 0
    reclaimable_bytes: int = 0
    errors: list[str] = field(default_factory=list)
    skipped_symlinks: int = 0
    duration_seconds: float = 0.0
    cancelled: bool = False


@dataclass(slots=True)
class OrganizationPlanItem:
    source_path: str
    destination_path: str
    filename: str
    category: str
    size: int
    collision: bool = False
    selected: bool = True
    already_organized: bool = False


@dataclass(slots=True)
class OrganizationItemResult:
    source_path: str
    destination_path: str
    category: str
    status: str  # "moved", "skipped", "failed", "undone"
    error: str = ""


@dataclass(slots=True)
class OrganizationBatchResult:
    batch_id: int | None
    root_path: str
    moved_count: int = 0
    skipped_count: int = 0
    failed_count: int = 0
    cancelled: bool = False
    items: list[OrganizationItemResult] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@dataclass(slots=True)
class OrganizationBatchSummary:
    batch_id: int
    timestamp: str
    root_path: str
    moved_count: int
    undone: bool


@dataclass(slots=True)
class SearchQuery:
    text: str = ""
    use_wildcard: bool = False
    extensions: tuple[str, ...] = ()
    category: str = ""
    min_size: int | None = None
    max_size: int | None = None
    modified_after: float | None = None
    modified_before: float | None = None


@dataclass(slots=True)
class FileInsights:
    path: str
    name: str
    extension: str
    category: str
    mime_type: str
    size: int
    created_ts: float
    modified_ts: float
    accessed_ts: float
    attributes: list[str] = field(default_factory=list)
    is_dir: bool = False
    is_symlink: bool = False
    sha256: str | None = None
    text_preview: str | None = None
    is_image: bool = False
    error: str | None = None


@dataclass(slots=True)
class ActivityRecord:
    id: int
    timestamp: str
    action: str
    status: str  # "SUCCESS", "WARNING", "FAILED", "CANCELLED", "INFO"
    root_path: str
    summary: str
    details_json: str
