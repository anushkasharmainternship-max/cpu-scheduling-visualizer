# OS Resource Management Simulator

Operating Systems Capstone Project. **Anushka Sharma**, Roll no. 2401410050, B.Tech CSE (Cyber Security).

One integrated, menu-driven Python application that simulates how an operating system manages its four
main resources and compares the algorithms for each one:

| Module | Algorithms | Measures |
|---|---|---|
| **CPU scheduling** | FCFS, SJF, SRTF, Priority (non-preemptive and preemptive), Round Robin | CT, TAT, WT, RT, CPU utilization, throughput, context switches |
| **Memory management** | Page replacement: FIFO, LRU, Optimal · Allocation: First, Best, Worst Fit | Page faults, hit ratio, Belady's anomaly, memory used, external fragmentation |
| **Deadlock** | Banker's safety algorithm, resource-request algorithm, detection, recovery | Safe/unsafe state, safe sequence, deadlocked set |
| **Storage** | Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK | Total head movement, average seek |
| **Reporting** | Traces, comparison tables, 6 charts per dataset, auto-written summary | |

Supporting features: **Bash integration** (live Linux snapshot, one-command demo), **input validation** in every
module, **exception handling** that keeps the menu running, and an **activity log** of every action and error.

---

## 1. Quick start

```bash
pip install -r requirements.txt
python main.py                              # interactive menu
```

One command that runs everything (tests, both datasets, invalid-input check, system snapshot) and collects evidence:

```bash
bash scripts/run_demo.sh
```

Other ways to run:

```bash
python main.py --dataset data/server_load.json   # start the menu with another dataset
python main.py --demo data/textbook.json         # run all modules on a dataset and exit
python -m pytest -v                              # 80 automated tests
```

Requirements: Python 3.9+, matplotlib, pytest, Pillow (screenshots only). Menu option 6 and `scripts/*.sh`
need Bash (Linux, macOS, WSL or Git Bash). Everything else also runs on Windows.

## 2. Menu

```
==============================================================
   OS RESOURCE MANAGEMENT SIMULATOR
   CPU | Memory | Deadlock | Storage | Reporting
==============================================================
  1. CPU scheduling
  2. Memory management
  3. Deadlock (Banker's algorithm)
  4. Storage - disk scheduling
  5. Run ALL modules on the current dataset (tables, charts, report)
  6. Live Linux system snapshot (Bash)
  7. Load another dataset
  8. View activity log
  0. Exit
```

Options 1 to 4 let you use the loaded dataset or type input manually. Invalid values are explained and asked
again; they never crash the program. Every run saves a trace in `output/traces/`.

## 3. Architecture

```
            data/*.json  (one common dataset feeds every module)
                 │
main.py ──► osim/validation.py ──► osim/scheduling.py ─┐
 menu,           rejects bad      osim/memory.py      ├─► osim/analysis.py ──► output/traces/*.txt
 CLI             input with       osim/deadlock.py    │    tables, charts,     output/charts/*.png
   │             a clear message  osim/disk.py       ─┘    observations        output/*_summary.md
   │
   ├─► scripts/sysinfo.sh (Bash: real CPU, memory, disk, processes)
   └─► osim/logger.py ──► logs/activity.log
```

| File | Purpose |
|---|---|
| `main.py` | Menu, command-line options, exception handling |
| `osim/scheduling.py` | `Process`, `Result`; six CPU scheduling algorithms; metrics |
| `osim/memory.py` | `PageResult`, `AllocResult`; FIFO/LRU/Optimal; First/Best/Worst Fit; Belady check |
| `osim/deadlock.py` | Banker's safety, request, detection and recovery |
| `osim/disk.py` | `DiskResult`; six disk scheduling algorithms |
| `osim/validation.py` | `ValidationError`; checks every input and the dataset file |
| `osim/analysis.py` | Text traces, comparison tables, observations, matplotlib charts, summary report |
| `osim/logger.py` | Activity log |
| `scripts/run_demo.sh` | Bash: install, test, run both datasets, snapshot, list evidence |
| `scripts/sysinfo.sh` | Bash: live system snapshot (`nproc`, `/proc/loadavg`, `free`, `df`, `ps`) |
| `scripts/replay.py` | Replays recorded menu sessions (`sessions/*.in`) for reproducible evidence |
| `scripts/make_screenshots.py` | Turns recorded sessions into the PNG screenshots in `docs/screenshots/` |
| `tests/` | 80 pytest cases |

**Key data structures:** a CPU result is a timeline of `(pid, start, end)` slices; a paging result is a list of
steps `(page, frames, hit, replaced)`; an allocation result keeps the remaining hole sizes; the Banker's state is
`available` (vector) + `max`, `allocation`, `need` (matrices); a disk result is the path of cylinders visited.

## 4. Datasets (sample input)

| File | What it shows |
|---|---|
| `data/textbook.json` | The standard Silberschatz examples. All results match the textbook answers. |
| `data/server_load.json` | Short web jobs vs long database/backup jobs, a CPU idle gap, Belady's anomaly, an unsafe state and a deadlock. |
| `data/processes.csv` | CPU processes in CSV form (menu option 1 → 3) |
| `data/invalid_processes.csv`, `data/invalid_workload.json` | Deliberately invalid input, for testing error handling |

## 5. Results (from `output/*_summary.md`)

**Textbook dataset**

| Module | Best | Numbers |
|---|---|---|
| CPU | SRTF (waiting), Round Robin (response) | Avg WT 6.50 vs 8.75 FCFS; RR avg RT 2.00 but 12 context switches |
| Paging (3 frames) | Optimal, then LRU | Faults: FIFO 15, LRU 12, Optimal 9 |
| Allocation | Best Fit | 4/4 placed (68.6% used); First and Worst Fit cannot place the 426 KB process although 959 KB is free |
| Deadlock | Safe | Safe sequence P1 → P3 → P4 → P0 → P2 |
| Disk | SSTF | 236 cylinders vs 640 FCFS (63% less) |

**Server load dataset:** SJF/SRTF wait least (3.50); FIFO shows Belady's anomaly (9 faults with 3 frames,
10 with 4); the Banker's state is unsafe and detection finds a deadlock among P1 to P4, which aborting P2 resolves;
SSTF moves the disk head 60% less than FCFS.

| | |
|---|---|
| ![CPU comparison](output/charts/textbook_dataset_cpu_comparison.png) | ![Page faults](output/charts/server_load_dataset_page_faults.png) |
| ![Disk movement](output/charts/textbook_dataset_disk_movement.png) | ![Allocation](output/charts/textbook_dataset_allocation.png) |

## 6. Execution evidence

| Evidence | Where |
|---|---|
| Output traces (every module, both datasets) | `output/traces/` |
| Charts (6 per dataset) | `output/charts/` |
| Auto-generated summaries | `output/textbook_dataset_summary.md`, `output/server_load_dataset_summary.md` |
| Recorded menu sessions | `output/sessions/` (inputs in `sessions/`) |
| Screenshots | `docs/screenshots/` |
| Test run | `output/test_results.txt` |
| Live system snapshot | `output/system_snapshot.txt` |
| Activity log | `logs/activity.log` |

| | |
|---|---|
| ![Menu](docs/screenshots/01_main_menu.png) | ![Invalid input](docs/screenshots/02_cpu_invalid_input.png) |
| ![Banker's](docs/screenshots/07_bankers_safety.png) | ![Disk](docs/screenshots/09_disk.png) |
| ![Bash snapshot](docs/screenshots/11_bash_snapshot.png) | ![Log](docs/screenshots/12_activity_log.png) |

The screenshots are rendered from real recorded runs (`python scripts/replay.py sessions/<file>.in`,
then `python scripts/make_screenshots.py`).

## 7. Testing and reliability

80 automated tests, all passing:

| File | Tests | Covers |
|---|---|---|
| `test_scheduling.py` | 22 | Textbook answers for all six algorithms, metric formulas, idle gaps, ties, quantum edge cases, invalid processes |
| `test_memory.py` | 10 | Textbook fault counts, Belady's anomaly, allocation placements, fragmentation, 1 frame, exact fit |
| `test_deadlock.py` | 11 | Safe sequence, granted/denied/error requests, detection, recovery, unsafe state |
| `test_disk.py` | 13 | Textbook head movement for all six algorithms (both directions), edge cylinders, single request |
| `test_validation_and_integration.py` | 24 | Invalid input for every module, bad files and JSON, full runs on both datasets, CLI and menu end-to-end |

Reliability features: every input goes through `osim/validation.py`; the menu catches `ValidationError` (shown
and logged as WARNING) and any unexpected exception (logged with its traceback, menu keeps running); Ctrl+C and
end of input exit cleanly; the Bash call has a timeout and reports when Bash is missing.

## 8. Conventions

- CPU ties: earlier arrival, then input order. Round Robin: a process arriving when a quantum ends is queued before the preempted one.
- Optimal page replacement ties: the page loaded earliest is replaced.
- Allocation uses variable partitions: a block's leftover space can take another process.
- SCAN/C-SCAN go to the disk edge; LOOK/C-LOOK turn at the last request; C-SCAN/C-LOOK count the return sweep.
- Deadlock recovery terminates the deadlocked process holding the most resources, then detects again.

## 9. Limitations and future work

Single CPU, no I/O bursts, integer time units, no context-switch cost; paging is per single process.
Future work: multilevel feedback queues, aging, a working-set model for thrashing, a GUI.
