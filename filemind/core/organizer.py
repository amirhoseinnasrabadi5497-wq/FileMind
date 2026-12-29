"""Smart Organizer preview planner, collision-safe executor, and undo handler."""

from __future__ import annotations

import os
import shutil
import threading
from collections.abc import Callable
from pathlib import Path

from filemind.constants import CATEGORIES
from filemind.core.classifier import classify_filename
from filemind.models.file_models import (
    OrganizationBatchResult,
    OrganizationItemResult,
    OrganizationPlanItem,
)
from filemind.utils.safety import (
    SafetyError,
    is_protected_system_path,
    is_symlink_or_junction,
    is_within_root,
    make_unique_path,
    normalize_key,
    validate_safe_move,
)

_CATEGORY_FOLDER_SET = frozenset(c.lower() for c in CATEGORIES)


def build_organization_plan(
    root_path: Path | str,
    *,
    recursive: bool = False,
    include_hidden: bool = False,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> tuple[list[OrganizationPlanItem], list[str]]:
    """Build a collision-safe organization preview without moving any files."""
    root = Path(root_path).resolve()
    errors: list[str] = []

    if not root.exists() or not root.is_dir():
        return [], [f"Invalid directory: {root}"]

    protected, reason = is_protected_system_path(root)
    if protected:
        return [], [reason]

    discovered: list[Path] = []
    if recursive:
        stack = [root]
        while stack:
            if cancel_event and cancel_event.is_set():
                return [], ["Preview cancelled."]
            cur = stack.pop()
            try:
                with os.scandir(cur) as it:
                    for entry in it:
                        try:
                            if is_symlink_or_junction(entry.path):
                                continue
                            if not include_hidden and entry.name.startswith("."):
                                continue
                            if entry.is_dir(follow_symlinks=False):
                                # Never recurse into already-created top-level category buckets
                                if cur == root and entry.name.lower() in _CATEGORY_FOLDER_SET:
                                    continue
                                stack.append(Path(entry.path))
                            elif entry.is_file(follow_symlinks=False):
                                discovered.append(Path(entry.path))
                        except OSError as exc:
                            errors.append(f"{entry.path}: {exc}")
            except OSError as exc:
                errors.append(f"{cur}: {exc}")
    else:
        try:
            with os.scandir(root) as it:
                for entry in it:
                    if cancel_event and cancel_event.is_set():
                        return [], ["Preview cancelled."]
                    try:
                        if is_symlink_or_junction(entry.path):
                            continue
                        if not include_hidden and entry.name.startswith("."):
                            continue
                        if entry.is_file(follow_symlinks=False):
                            discovered.append(Path(entry.path))
                    except OSError as exc:
                        errors.append(f"{entry.path}: {exc}")
        except OSError as exc:
            errors.append(f"{root}: {exc}")

    discovered.sort(key=lambda p: str(p).lower())
    plan: list[OrganizationPlanItem] = []
    reserved: set[str] = set()
    total = len(discovered)

    for idx, src in enumerate(discovered, start=1):
        if cancel_event and cancel_event.is_set():
            return [], ["Preview cancelled."]
        if progress_cb and (idx % 50 == 0 or idx == total):
            progress_cb(idx, total, f"Planning: {src.name}")

        try:
            size = src.stat().st_size
        except OSError as exc:
            errors.append(f"{src}: {exc}")
            continue

        category = classify_filename(src.name)
        target_dir = root / category
        desired_dest = target_dir / src.name

        if normalize_key(src.parent) == normalize_key(target_dir):
            plan.append(
                OrganizationPlanItem(
                    source_path=str(src),
                    destination_path=str(src),
                    filename=src.name,
                    category=category,
                    size=size,
                    collision=False,
                    selected=False,
                    already_organized=True,
                )
            )
            continue

        unique_dest, collided = make_unique_path(desired_dest, reserved=reserved)
        plan.append(
            OrganizationPlanItem(
                source_path=str(src),
                destination_path=str(unique_dest),
                filename=src.name,
                category=category,
                size=size,
                collision=collided,
                selected=True,
                already_organized=False,
            )
        )

    return plan, errors


def execute_organization_plan(
    root_path: Path | str,
    plan_items: list[OrganizationPlanItem],
    *,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> OrganizationBatchResult:
    """Execute confirmed moves without overwriting any existing file."""
    root = Path(root_path).resolve()
    result = OrganizationBatchResult(batch_id=None, root_path=str(root))

    protected, reason = is_protected_system_path(root)
    if protected:
        result.errors.append(reason)
        return result

    selected = [item for item in plan_items if item.selected and not item.already_organized]
    total = len(selected)

    for idx, item in enumerate(selected, start=1):
        if cancel_event and cancel_event.is_set():
            result.cancelled = True
            break

        src = Path(item.source_path)
        dst = Path(item.destination_path)
        if progress_cb:
            progress_cb(idx, total, f"Moving: {src.name}")

        try:
            # Re-resolve destination right before moving to handle races cleanly
            if dst.exists():
                dst, _ = make_unique_path(dst)
            validate_safe_move(src, dst, root)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
            result.moved_count += 1
            result.items.append(
                OrganizationItemResult(
                    source_path=str(src),
                    destination_path=str(dst),
                    category=item.category,
                    status="moved",
                )
            )
        except (SafetyError, OSError) as exc:
            msg = f"{src.name}: {exc}"
            result.failed_count += 1
            result.errors.append(msg)
            result.items.append(
                OrganizationItemResult(
                    source_path=str(src),
                    destination_path=str(dst),
                    category=item.category,
                    status="failed",
                    error=str(exc),
                )
            )

    result.skipped_count = len(plan_items) - total
    return result


def undo_organization_items(
    root_path: Path | str,
    moved_items: list[OrganizationItemResult],
    *,
    cancel_event: threading.Event | None = None,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> OrganizationBatchResult:
    """Safely restore moved files back to their original paths without overwriting."""
    root = Path(root_path).resolve()
    result = OrganizationBatchResult(batch_id=None, root_path=str(root))
    total = len(moved_items)
    touched_parents: set[Path] = set()

    for idx, item in enumerate(moved_items, start=1):
        if cancel_event and cancel_event.is_set():
            result.cancelled = True
            break
        current = Path(item.destination_path)
        original = Path(item.source_path)
        if progress_cb:
            progress_cb(idx, total, f"Restoring: {current.name}")

        if not current.exists():
            result.failed_count += 1
            err = f"File not found at organized path: {current}"
            result.errors.append(err)
            continue

        if not is_within_root(current, root) or not is_within_root(original, root):
            result.failed_count += 1
            result.errors.append(f"Refused path outside root: {original}")
            continue

        target = original
        if target.exists():
            target, _ = make_unique_path(target)

        try:
            validate_safe_move(current, target, root)
            target.parent.mkdir(parents=True, exist_ok=True)
            touched_parents.add(current.parent)
            shutil.move(str(current), str(target))
            result.moved_count += 1
            result.items.append(
                OrganizationItemResult(
                    source_path=str(current),
                    destination_path=str(target),
                    category=item.category,
                    status="undone",
                )
            )
        except (SafetyError, OSError) as exc:
            result.failed_count += 1
            result.errors.append(f"{current.name}: {exc}")

    # Clean up empty category directories created during organize
    for folder in touched_parents:
        try:
            if folder.exists() and folder != root and not any(folder.iterdir()):
                folder.rmdir()
        except OSError:
            pass

    return result
