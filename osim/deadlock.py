"""Deadlock handling: Banker's safety algorithm, resource-request
algorithm (avoidance) and the deadlock detection algorithm."""
from dataclasses import dataclass, field


def need_matrix(mx, alloc):
    return [[m - a for m, a in zip(mr, ar)] for mr, ar in zip(mx, alloc)]


@dataclass
class SafetyResult:
    safe: bool
    sequence: list                       # process indices in the order they finish
    trace: list = field(default_factory=list)  # (pid, work_before, need_or_request, work_after)
    blocked: list = field(default_factory=list)  # processes that could never finish


def _le(a, b):
    return all(x <= y for x, y in zip(a, b))


def _scan(available, alloc, demand):
    """Shared core of safety and detection: repeatedly find a process whose
    demand <= work, let it finish and release its allocation."""
    n = len(alloc)
    work, finish, seq, trace = list(available), [False] * n, [], []
    progress = True
    while progress:
        progress = False
        for i in range(n):
            if not finish[i] and _le(demand[i], work):
                before = list(work)
                work = [w + a for w, a in zip(work, alloc[i])]
                finish[i] = True
                seq.append(i)
                trace.append((i, before, list(demand[i]), list(work)))
                progress = True
    blocked = [i for i in range(n) if not finish[i]]
    return SafetyResult(not blocked, seq, trace, blocked)


def safety(available, mx, alloc):
    """Banker's safety algorithm. Safe if every process can finish in some order."""
    return _scan(available, alloc, need_matrix(mx, alloc))


@dataclass
class RequestResult:
    granted: bool
    reason: str
    new_available: list = None
    new_allocation: list = None
    safety: SafetyResult = None


def request(available, mx, alloc, pid, req):
    """Resource-request algorithm: grant only if the resulting state is safe."""
    need = need_matrix(mx, alloc)
    if not 0 <= pid < len(alloc):
        return RequestResult(False, f"P{pid} does not exist.")
    if len(req) != len(available):
        return RequestResult(False, f"Request must have {len(available)} values.")
    if any(r < 0 for r in req):
        return RequestResult(False, "Request values cannot be negative.")
    if not _le(req, need[pid]):
        return RequestResult(False, f"P{pid} asked for more than its remaining need {need[pid]}: error.")
    if not _le(req, available):
        return RequestResult(False, f"Not enough resources available {available}: P{pid} must wait.")
    new_av = [a - r for a, r in zip(available, req)]
    new_alloc = [list(row) for row in alloc]
    new_alloc[pid] = [a + r for a, r in zip(alloc[pid], req)]
    s = safety(new_av, mx, new_alloc)
    if s.safe:
        seq = " -> ".join(f"P{i}" for i in s.sequence)
        return RequestResult(True, f"Granted: new state is safe ({seq}).", new_av, new_alloc, s)
    return RequestResult(False, f"Denied: granting would leave an unsafe state; P{pid} must wait.",
                         new_av, new_alloc, s)


def detect(available, alloc, req):
    """Deadlock detection algorithm (uses current Request, not Need).
    A process holding nothing is treated as already finished."""
    n = len(alloc)
    demand = [req[i] if any(alloc[i]) else [0] * len(available) for i in range(n)]
    return _scan(available, alloc, demand)


def recover(available, alloc, req):
    """Recovery by process termination: abort the deadlocked process holding the
    most resources, release them, and re-run detection until no deadlock remains."""
    alloc = [list(r) for r in alloc]
    req = [list(r) for r in req]
    available = list(available)
    aborted = []
    result = detect(available, alloc, req)
    while not result.safe:
        victim = max(result.blocked, key=lambda i: (sum(alloc[i]), -i))
        available = [a + x for a, x in zip(available, alloc[victim])]
        alloc[victim] = [0] * len(available)
        req[victim] = [0] * len(available)
        aborted.append(victim)
        result = detect(available, alloc, req)
    return aborted, result
