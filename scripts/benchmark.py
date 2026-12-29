"""Benchmark FileMind scanner and duplicate finder on synthetic datasets stored on D:."""

from __future__ import annotations

import os
import shutil
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from filemind.core.duplicates import find_duplicates
from filemind.core.scanner import scan_directory
from filemind.utils.formatting import format_bytes


def generate_dataset(base: Path, total_files: int, dup_groups: int) -> None:
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)

    exts = [".png", ".jpg", ".pdf", ".docx", ".mp4", ".mp3", ".zip", ".py", ".exe", ".bin"]
    num_dirs = max(4, total_files // 200)
    dirs = [base / f"folder_{i:02d}" for i in range(num_dirs)]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)

    # Create exact duplicate groups (realistic 256 KB - 512 KB payloads to exercise partial hashing)
    created = 0
    for g in range(dup_groups):
        payload = (f"DUP_GROUP_{g:04d}_".encode("ascii") * 25000)[:300_000]
        for copy_idx in range(3):
            target_dir = dirs[(g + copy_idx) % num_dirs]
            (target_dir / f"dup_{g:03d}_copy{copy_idx}.dat").write_bytes(payload)
            created += 1

    # Fill remaining with unique small/medium files across categories
    for idx in range(created, total_files):
        ext = exts[idx % len(exts)]
        d = dirs[idx % num_dirs]
        size = 512 + (idx % 32) * 1024
        tag = f"FILE_{idx:06d}_".encode("ascii")
        buf = (tag * ((size // len(tag)) + 1))[:size]
        (d / f"item_{idx:05d}{ext}").write_bytes(buf)


def run_benchmark(label: str, total_files: int, dup_groups: int) -> dict:
    bench_dir = ROOT / ".benchmark_tmp" / label
    print(f"Generating dataset '{label}' ({total_files:,} files, {dup_groups} duplicate groups)...")
    generate_dataset(bench_dir, total_files, dup_groups)

    tracemalloc.start()
    t0 = time.perf_counter()
    scan = scan_directory(bench_dir)
    scan_ms = (time.perf_counter() - t0) * 1000.0
    _, scan_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    tracemalloc.start()
    t1 = time.perf_counter()
    dups = find_duplicates(bench_dir, files=scan.files)
    dup_ms = (time.perf_counter() - t1) * 1000.0
    _, dup_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    # Clean up generated synthetic dataset immediately
    shutil.rmtree(bench_dir, ignore_errors=True)

    stats = {
        "label": label,
        "files": scan.total_files,
        "folders": scan.total_folders,
        "total_size": format_bytes(scan.total_size),
        "scan_ms": round(scan_ms, 2),
        "scan_fps": round(scan.total_files / max(0.001, scan_ms / 1000.0), 0),
        "scan_peak_mb": round(scan_peak / (1024 * 1024), 2),
        "dup_groups_found": len(dups.groups),
        "dup_files_hashed": dups.files_hashed,
        "dup_reclaimable": format_bytes(dups.reclaimable_bytes),
        "dup_ms": round(dup_ms, 2),
        "dup_peak_mb": round(dup_peak / (1024 * 1024), 2),
    }
    print(f"  Result: {stats}")
    return stats


def main() -> None:
    results = [
        run_benchmark("small_500", 500, 10),
        run_benchmark("medium_2500", 2500, 20),
        run_benchmark("large_10000", 10000, 30),
    ]
    tmp_root = ROOT / ".benchmark_tmp"
    if tmp_root.exists():
        shutil.rmtree(tmp_root, ignore_errors=True)

    print("\n=== SUMMARY ===")
    for r in results:
        print(
            f"{r['label']:12s} | {r['files']:5d} files | {r['total_size']:>9s} | "
            f"scan {r['scan_ms']:7.1f} ms ({r['scan_fps']:,.0f} files/s, peak {r['scan_peak_mb']:.2f} MB) | "
            f"dup {r['dup_ms']:7.1f} ms (groups={r['dup_groups_found']}, hashed={r['dup_files_hashed']}, peak {r['dup_peak_mb']:.2f} MB)"
        )


if __name__ == "__main__":
    main()
