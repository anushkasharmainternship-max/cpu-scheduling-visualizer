"""OS Resource Management Simulator - integrated menu application.

Usage:
  python main.py                            interactive menu
  python main.py --dataset data/server_load.json   menu, starting with another dataset
  python main.py --demo data/textbook.json  run every module on a dataset, save evidence, exit
"""
import argparse
import os
import subprocess
import sys

from osim import analysis, deadlock, disk, memory, scheduling
from osim.logger import LOG_FILE, get_logger, tail
from osim.validation import ValidationError, load_workload
from osim import validation as v

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "output")
log = get_logger()


# ----------------------------------------------------------------- helpers
def ask(prompt, default=None):
    text = input(f"{prompt}{f' [{default}]' if default is not None else ''}: ").strip()
    return text if text else ("" if default is None else str(default))


def ask_valid(prompt, parse, default=None):
    """Ask until the parser accepts the answer (invalid input never crashes)."""
    while True:
        raw = ask(prompt, default)
        try:
            return parse(raw)
        except ValidationError as e:
            print(f"  ! {e}")
            log.warning("Invalid input for '%s': %s", prompt, e)


def choose(title, options):
    print(f"\n--- {title} ---")
    for key, label in options:
        print(f"  {key}. {label}")
    keys = [k for k, _ in options]
    while True:
        c = input("Choose: ").strip()
        if c in keys:
            return c
        print(f"  ! Enter one of: {', '.join(keys)}")


def save_trace(name, text):
    os.makedirs(os.path.join(OUT, "traces"), exist_ok=True)
    path = os.path.join(OUT, "traces", f"manual_{name}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\n(trace saved to {os.path.relpath(path, ROOT)})")
    log.info("Trace saved: %s", os.path.relpath(path, ROOT))


# ------------------------------------------------------------- module 1: CPU
def menu_cpu(state):
    src = choose("CPU scheduling - input", [("1", f"Use dataset: {state['w']['name']}"),
                                             ("2", "Enter processes manually"), ("3", "Load a CSV file")])
    if src == "1":
        procs, q = state["w"]["processes"], state["w"]["quantum"]
    elif src == "2":
        n = ask_valid("Number of processes", lambda s: v.to_int(s, "Number of processes", 1, 20))
        rows = []
        for i in range(n):
            while True:
                pid = ask(f"P{i + 1} id", f"P{i + 1}")
                at = ask(f"  {pid} arrival time", 0)
                bt = ask(f"  {pid} burst time")
                pr = ask(f"  {pid} priority (lower = higher)", 0)
                try:
                    v.processes(rows + [(pid, at, bt, pr)])
                    rows.append((pid, at, bt, pr))
                    break
                except ValidationError as e:
                    print(f"  ! {e}")
                    log.warning("Invalid process row: %s", e)
        procs = v.processes(rows)
        q = ask_valid("Round Robin time quantum", v.quantum, 2)
    else:
        procs = ask_valid("CSV path", v.load_processes_csv, "data/processes.csv")
        q = ask_valid("Round Robin time quantum", v.quantum, 2)
    log.info("CPU scheduling run: %d processes, quantum %d", len(procs), q)
    results = scheduling.run_all(procs, q)
    text = analysis.cpu_trace(results)
    print("\n" + text)
    save_trace("cpu", text)


# ---------------------------------------------------------- module 2: memory
def menu_memory(state):
    w = state["w"]
    c = choose("Memory management", [("1", "Page replacement (FIFO, LRU, Optimal)"),
                                      ("2", "Contiguous allocation (First, Best, Worst Fit)")])
    use = choose("Input", [("1", f"Use dataset: {w['name']}"), ("2", "Enter manually")])
    if c == "1":
        if use == "1":
            refs, n = w["reference_string"], w["frames"]
        else:
            refs = ask_valid("Reference string (e.g. 7 0 1 2 0 3)", v.reference_string)
            n = ask_valid("Number of frames", v.frames, 3)
        log.info("Page replacement run: %d references, %d frames", len(refs), n)
        out = ["Reference string: " + " ".join(map(str, refs)), ""]
        for fn in memory.PAGE_ALGORITHMS.values():
            out += [analysis.page_trace(fn(refs, n)), ""]
        curve = memory.faults_by_frames(refs, max(n + 2, len(set(refs))))
        bel = memory.belady_anomaly(curve["fifo"])
        out.append("FIFO faults for 1.." + str(len(curve["fifo"])) + " frames: " + str(curve["fifo"]))
        out.append("Belady's anomaly: " + (f"yes, at {bel} frames" if bel else "not observed"))
        text = "\n".join(out)
        print("\n" + text)
        save_trace("paging", text)
    else:
        if use == "1":
            blocks, sizes = w["blocks"], w["requests"]
        else:
            blocks = ask_valid("Memory block sizes (e.g. 100 500 200)", lambda s: v.int_list(s, "Memory blocks", 1))
            sizes = ask_valid("Process sizes (e.g. 212 417 112)", lambda s: v.int_list(s, "Process sizes", 1))
        log.info("Allocation run: %d blocks, %d processes", len(blocks), len(sizes))
        text = "\n\n".join(analysis.alloc_trace(fn(blocks, sizes)) for fn in memory.ALLOC_ALGORITHMS.values())
        print("\n" + text)
        save_trace("allocation", text)


# -------------------------------------------------------- module 3: deadlock
def _read_matrix(name, n, m):
    rows = []
    for i in range(n):
        rows.append(ask_valid(f"  {name} for P{i} ({m} values)",
                              lambda s, i=i: _row(s, f"{name} P{i}", m)))
    return rows


def _row(s, field, m):
    r = v.int_list(s, field, 0)
    if len(r) != m:
        raise ValidationError(f"{field} needs exactly {m} values, got {len(r)}.")
    return r


def menu_deadlock(state):
    use = choose("Deadlock - input", [("1", f"Use dataset: {state['w']['name']}"), ("2", "Enter manually")])
    if use == "1":
        st = state["w"]["bankers"]
    else:
        n = ask_valid("Number of processes", lambda s: v.to_int(s, "Processes", 1, 10))
        m = ask_valid("Number of resource types", lambda s: v.to_int(s, "Resource types", 1, 6))
        av = ask_valid(f"Available ({m} values)", lambda s: _row(s, "Available", m))
        mx = _read_matrix("Max", n, m)
        al = _read_matrix("Allocation", n, m)
        try:
            st = v.bankers({"available": av, "max": mx, "allocation": al})
        except ValidationError as e:
            print(f"  ! {e}")
            log.warning("Invalid Banker's state: %s", e)
            return
    c = choose("Deadlock", [("1", "Safety check + detection (full trace)"), ("2", "Resource request by a process")])
    if c == "1":
        text, _, _ = analysis.deadlock_trace(st)
        log.info("Banker's safety/detection run on %d processes", len(st["max"]))
    else:
        n, m = len(st["max"]), len(st["available"])
        pid = ask_valid(f"Process number (0-{n - 1})", lambda s: v.to_int(s, "Process", 0, n - 1))
        req = ask_valid(f"Request ({m} values)", lambda s: _row(s, "Request", m))
        r = deadlock.request(st["available"], st["max"], st["allocation"], pid, req)
        text = f"Request by P{pid} for {req}: {r.reason}"
        log.info("Resource request P%d %s -> %s", pid, req, "granted" if r.granted else "not granted")
    print("\n" + text)
    save_trace("deadlock", text)


# ------------------------------------------------------------ module 4: disk
def menu_disk(state):
    w = state["w"]
    use = choose("Disk scheduling - input", [("1", f"Use dataset: {w['name']}"), ("2", "Enter manually")])
    if use == "1":
        reqs, head, size, direction = w["disk_requests"], w["head"], w["disk_size"], w["direction"]
    else:
        size = ask_valid("Disk size in cylinders", lambda s: v.to_int(s, "Disk size", 2), 200)
        head = ask_valid("Head position", lambda s: v.to_int(s, "Head position", 0, size - 1), 53)
        reqs = ask_valid("Requests (e.g. 98 183 37 122)", lambda s: v.int_list(s, "Disk requests", 0, size - 1))

        def parse_dir(s):
            if s not in ("up", "down"):
                raise ValidationError("Direction must be 'up' or 'down'.")
            return s
        direction = ask_valid("Direction (up/down)", parse_dir, "up")
    log.info("Disk scheduling run: %d requests, head %d", len(reqs), head)
    text, _, _ = analysis.disk_trace(reqs, head, size, direction)
    print("\n" + text)
    save_trace("disk", text)


# -------------------------------------------------- 5: full integrated run
def run_demo(workload, charts=True):
    log.info("Full analysis started: %s", workload["name"])
    summary, files = analysis.run_full(workload, OUT, charts)
    print(f"\n=== Integrated analysis: {summary['dataset']} ===")
    for module in ("cpu", "memory", "deadlock", "disk"):
        print(f"\n[{module.upper()}]")
        for o in summary[module]:
            print(f"  - {o}")
    print("\nFiles written:")
    for p in files.values():
        print("  " + os.path.relpath(p, ROOT))
    log.info("Full analysis finished: %d files written", len(files))


def menu_load(state):
    path = ask_valid("Dataset JSON path", load_workload, "data/server_load.json")
    state["w"] = path
    log.info("Dataset loaded: %s", path["name"])
    print(f"Loaded: {path['name']}")


# ----------------------------------------------------- 6: Bash integration
def menu_snapshot(_state):
    script = os.path.join(ROOT, "scripts", "sysinfo.sh")
    try:
        r = subprocess.run(["bash", script, os.path.join(OUT, "system_snapshot.txt")],
                           capture_output=True, text=True, timeout=30)
        print(r.stdout or r.stderr)
        log.info("Bash system snapshot run (exit %d)", r.returncode)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        print(f"  ! Could not run bash: {e}. This option needs Linux/WSL/Git Bash.")
        log.error("Bash snapshot failed: %s", e)


def menu_log(_state):
    lines = tail(20)
    print(f"\nLast {len(lines)} log entries ({os.path.relpath(LOG_FILE, ROOT)}):")
    print("".join(lines) if lines else "(log is empty)")


# --------------------------------------------------------------------- main
MENU = [("1", "CPU scheduling", menu_cpu),
        ("2", "Memory management", menu_memory),
        ("3", "Deadlock (Banker's algorithm)", menu_deadlock),
        ("4", "Storage - disk scheduling", menu_disk),
        ("5", "Run ALL modules on the current dataset (tables, charts, report)",
         lambda s: run_demo(s["w"])),
        ("6", "Live Linux system snapshot (Bash)", menu_snapshot),
        ("7", "Load another dataset", menu_load),
        ("8", "View activity log", menu_log),
        ("0", "Exit", None)]


def interactive(workload):
    state = {"w": workload}
    print("=" * 62)
    print("   OS RESOURCE MANAGEMENT SIMULATOR")
    print("   CPU | Memory | Deadlock | Storage | Reporting")
    print("=" * 62)
    while True:
        print(f"\nCurrent dataset: {state['w']['name']}")
        c = choose("Main menu", [(k, label) for k, label, _ in MENU])
        if c == "0":
            log.info("Session ended")
            print("Goodbye.")
            return 0
        handler = next(fn for k, _, fn in MENU if k == c)
        log.info("Menu option %s selected", c)
        try:
            handler(state)
        except ValidationError as e:
            print(f"  ! {e}")
            log.warning("Validation error: %s", e)
        except (KeyboardInterrupt, EOFError):
            raise
        except Exception as e:  # keep the menu alive whatever happens
            print(f"  ! Unexpected error: {e} (details in the activity log)")
            log.exception("Unexpected error in option %s", c)


def main(argv=None):
    ap = argparse.ArgumentParser(description="OS Resource Management Simulator")
    ap.add_argument("--dataset", default=os.path.join("data", "textbook.json"),
                    help="dataset used by the menu (default: data/textbook.json)")
    ap.add_argument("--demo", metavar="DATASET", help="run every module on DATASET, save evidence and exit")
    ap.add_argument("--no-charts", action="store_true", help="skip PNG charts in --demo")
    args = ap.parse_args(argv)
    try:
        if args.demo:
            log.info("Demo mode: %s", args.demo)
            run_demo(load_workload(args.demo), not args.no_charts)
            return 0
        log.info("Session started with dataset %s", args.dataset)
        return interactive(load_workload(args.dataset))
    except ValidationError as e:
        print(f"Error: {e}")
        log.error("Rejected input: %s", e)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nExiting.")
        log.info("Session interrupted by user")
        return 0


if __name__ == "__main__":
    sys.exit(main())
