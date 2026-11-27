"""Input parsing and validation."""
import csv

from .algorithms import Process


class InputError(ValueError):
    """Raised for any invalid user input, with a readable message."""


def _to_int(value, field, row, minimum):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        raise InputError(f"Row {row}: {field} must be a whole number, got '{value}'.")
    if n < minimum:
        raise InputError(f"Row {row}: {field} must be >= {minimum}, got {n}.")
    return n


def validate(rows):
    """rows: iterable of (pid, arrival, burst, priority). Returns list[Process]."""
    processes, seen = [], set()
    for i, row in enumerate(rows, start=1):
        if len(row) < 3:
            raise InputError(f"Row {i}: need at least PID, Arrival, Burst.")
        pid = str(row[0]).strip()
        if not pid:
            raise InputError(f"Row {i}: PID cannot be empty.")
        if pid.upper() == "IDLE":
            raise InputError(f"Row {i}: 'IDLE' is reserved and cannot be a PID.")
        if pid in seen:
            raise InputError(f"Row {i}: duplicate PID '{pid}'.")
        seen.add(pid)
        arrival = _to_int(row[1], "Arrival time", i, 0)
        burst = _to_int(row[2], "Burst time", i, 1)
        priority = _to_int(row[3], "Priority", i, 0) if len(row) > 3 and str(row[3]).strip() else 0
        processes.append(Process(pid, arrival, burst, priority))
    if not processes:
        raise InputError("At least one process is required.")
    return processes


def load_csv(path):
    """CSV with header: pid,arrival,burst,priority (priority optional)."""
    try:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = [r for r in reader if any(c.strip() for c in r)]
    except FileNotFoundError:
        raise InputError(f"File not found: {path}")
    if rows and not rows[0][1].strip().lstrip("-").isdigit():
        rows = rows[1:]  # skip header
    return validate(rows)


def read_interactive():
    print("Enter processes. Leave PID empty to finish.")
    print("Format per prompt: PID, then Arrival, Burst, Priority (lower = higher).")
    rows = []
    while True:
        pid = input(f"\nProcess {len(rows) + 1} PID: ").strip()
        if not pid:
            break
        while True:
            try:
                a = input("  Arrival time: ")
                b = input("  Burst time  : ")
                pr = input("  Priority (Enter = 0): ") or "0"
                validate(rows + [(pid, a, b, pr)])
                rows.append((pid, a, b, pr))
                break
            except InputError as e:
                print(f"  ! {e}  Try again.")
    return validate(rows)
