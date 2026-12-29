# Performance Report

Measured directly on the host machine (13th Gen Intel Core i5-13400F, 15.84 GB RAM, `D:\` NTFS volume) using `scripts/benchmark.py` with Python `3.14.3` and `tracemalloc` peak Python heap tracking.

## Synthetic Benchmark Results

All datasets were generated locally inside `D:\anitgraviti\file_anti\projects\FileMind\.benchmark_tmp\` and deleted immediately after each run.

| Dataset | Files | Folders | Total Size | Scan Time | Scan Throughput | Scan Peak Heap | Dup Groups Found | Files Hashed | Dup Time | Dup Peak Heap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `small_500` | 500 | 4 | 15.8 MB | 27.17 ms | 18,404 files/s | 0.21 MB | 10 | 500 | 3,015.17 ms | 1.43 MB |
| `medium_2500` | 2,500 | 12 | 55.3 MB | 115.82 ms | 21,586 files/s | 1.04 MB | 20 | 2,500 | 14,309.07 ms | 1.45 MB |
| `large_10000` | 10,000 | 50 | 180.5 MB | 1,096.74 ms | 9,118 files/s | 4.15 MB | 30 | 10,000 | 54,442.45 ms | 1.52 MB |

## Analysis

- **Directory Scanning (`os.scandir` iterative DFS)**: Scales efficiently at ~9,100–21,600 files/sec on warm/local NTFS with linear metadata memory footprint (4.15 MB for 10,000 `FileEntry` records).
- **Streaming Duplicate Hashing (1 MiB chunked reads)**: Python heap stayed virtually constant across a 20× jump in file count (**1.43 MB → 1.45 MB → 1.52 MB**), confirming files are never buffered wholly into RAM.
- **Note on Worst-Case Duplicate Benchmark**: The synthetic generator used only 32 distinct filler file sizes (`512 + (idx % 32) * 1024`), deliberately forcing 100% size collisions across every filler file (so all 10,000 files were opened and SHA-256 hashed sequentially). On real folders where most files have unique sizes, Stage 1 size grouping eliminates the majority of files before any disk read occurs. Sequential open overhead on Windows (~5 ms/file under real-time OS filesystem hooks) dominates when hashing thousands of small files.

## UI Responsiveness

- Scanning, duplicate hashing, organization preview/execution/undo, large-file ranking, search, and on-demand File Insights hashing execute on `QThreadPool` workers (`BaseWorker`) with throttled progress signals and cancellation events.
