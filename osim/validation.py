"""Input parsing and validation shared by every module.

All bad input raises ValidationError with a message that says exactly
what is wrong, so the menu can show it and the log can record it.
"""
import csv
import json

from .scheduling import Process


class ValidationError(ValueError):
    """Raised for any invalid user or file input."""


# ---- primitives -----------------------------------------------------------
def to_int(value, field, minimum=None, maximum=None):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a whole number, got '{value}'.")
    if minimum is not None and n < minimum:
        raise ValidationError(f"{field} must be >= {minimum}, got {n}.")
    if maximum is not None and n > maximum:
        raise ValidationError(f"{field} must be <= {maximum}, got {n}.")
    return n


def int_list(value, field, minimum=None, maximum=None, allow_empty=False):
    """Accepts '1 2 3', '1,2,3' or a list."""
    if isinstance(value, str):
        parts = value.replace(",", " ").split()
    elif isinstance(value, (list, tuple)):
        parts = list(value)
    else:
        raise ValidationError(f"{field} must be a list of whole numbers.")
    if not parts and not allow_empty:
        raise ValidationError(f"{field} cannot be empty.")
    return [to_int(p, f"{field} value #{i + 1}", minimum, maximum) for i, p in enumerate(parts)]


def matrix(value, field, rows, cols):
    if not isinstance(value, list) or len(value) != rows:
        raise ValidationError(f"{field} must have {rows} rows.")
    out = []
    for i, row in enumerate(value):
        r = int_list(row, f"{field} row {i + 1}", minimum=0)
        if len(r) != cols:
            raise ValidationError(f"{field} row {i + 1} must have {cols} values, got {len(r)}.")
        out.append(r)
    return out


# ---- CPU scheduling ---------------------------------------------------------
def processes(rows):
    """rows: iterable of (pid, arrival, burst[, priority]) -> list[Process]."""
    result, seen = [], set()
    for i, row in enumerate(rows, start=1):
        if isinstance(row, dict):
            row = (row.get("pid"), row.get("arrival"), row.get("burst"), row.get("priority", 0))
        if len(row) < 3:
            raise ValidationError(f"Process row {i}: need at least PID, Arrival, Burst.")
        pid = str(row[0] if row[0] is not None else "").strip()
        if not pid:
            raise ValidationError(f"Process row {i}: PID cannot be empty.")
        if pid.upper() == "IDLE":
            raise ValidationError(f"Process row {i}: 'IDLE' is reserved and cannot be a PID.")
        if pid in seen:
            raise ValidationError(f"Process row {i}: duplicate PID '{pid}'.")
        seen.add(pid)
        arrival = to_int(row[1], f"Process row {i} arrival time", 0)
        burst = to_int(row[2], f"Process row {i} burst time", 1)
        pr = row[3] if len(row) > 3 and str(row[3]).strip() != "" else 0
        priority = to_int(pr, f"Process row {i} priority", 0)
        result.append(Process(pid, arrival, burst, priority))
    if not result:
        raise ValidationError("At least one process is required.")
    return result


def quantum(value):
    return to_int(value, "Time quantum", 1)


def load_processes_csv(path):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    except FileNotFoundError:
        raise ValidationError(f"File not found: {path}")
    if rows and not rows[0][1].strip().lstrip("-").isdigit():
        rows = rows[1:]
    return processes(rows)


# ---- memory ---------------------------------------------------------------
def reference_string(value):
    return int_list(value, "Reference string", minimum=0)


def frames(value):
    return to_int(value, "Number of frames", 1, 50)


def partitions(blocks, requests):
    return (int_list(blocks, "Memory blocks", minimum=1),
            int_list(requests, "Process sizes", minimum=1))


# ---- deadlock -------------------------------------------------------------
def bankers(state):
    """state: dict with available, max, allocation (lists). Returns validated dict."""
    for key in ("available", "max", "allocation"):
        if key not in state:
            raise ValidationError(f"Banker's input is missing '{key}'.")
    try:
        available = int_list(state["available"], "Available", minimum=0)
        n = len(state["max"])
    except KeyError as e:
        raise ValidationError(f"Banker's input is missing '{e.args[0]}'.")
    except TypeError:
        raise ValidationError("Banker's 'max' must be a list of rows.")
    if n == 0:
        raise ValidationError("Banker's input needs at least one process.")
    m = len(available)
    mx = matrix(state["max"], "Max", n, m)
    alloc = matrix(state.get("allocation"), "Allocation", n, m)
    for i in range(n):
        for j in range(m):
            if alloc[i][j] > mx[i][j]:
                raise ValidationError(
                    f"P{i} allocation of resource {j} ({alloc[i][j]}) exceeds its max ({mx[i][j]}).")
    out = {"available": available, "max": mx, "allocation": alloc}
    if state.get("request") is not None:
        out["request"] = matrix(state["request"], "Request", n, m)
    return out


# ---- disk -----------------------------------------------------------------
def disk(requests, head, size):
    size = to_int(size, "Disk size (cylinders)", 2)
    head = to_int(head, "Head position", 0, size - 1)
    reqs = int_list(requests, "Disk requests", 0, size - 1)
    return reqs, head, size


# ---- whole workload file ----------------------------------------------------
def load_workload(path):
    """One JSON file feeds every module (the common dataset)."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValidationError(f"File not found: {path}")
    except json.JSONDecodeError as e:
        raise ValidationError(f"{path} is not valid JSON (line {e.lineno}): {e.msg}")
    if not isinstance(data, dict):
        raise ValidationError("Workload file must be a JSON object.")
    w = {"name": str(data.get("name", path))}
    try:
        cpu = data["cpu"]
        w["processes"] = processes(cpu["processes"])
        w["quantum"] = quantum(cpu.get("quantum", 2))
        mem = data["memory"]
        w["reference_string"] = reference_string(mem["reference_string"])
        w["frames"] = frames(mem["frames"])
        w["blocks"], w["requests"] = partitions(mem["blocks"], mem["process_sizes"])
        w["bankers"] = bankers(data["deadlock"])
        d = data["disk"]
        w["disk_requests"], w["head"], w["disk_size"] = disk(d["requests"], d["head"], d["size"])
        w["direction"] = d.get("direction", "up")
        if w["direction"] not in ("up", "down"):
            raise ValidationError("Disk direction must be 'up' or 'down'.")
    except KeyError as e:
        raise ValidationError(f"Workload file is missing section or key '{e.args[0]}'.")
    return w
