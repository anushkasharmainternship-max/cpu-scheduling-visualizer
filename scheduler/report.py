"""Text tables, Gantt charts (text + image) and the comparison graph."""
import os

from .algorithms import IDLE


def text_gantt(result):
    bar, ticks = "|", "0"
    for pid, s, e in result.timeline:
        label = "--" if pid == IDLE else pid
        width = max(len(label) + 2, (e - s) * 2)
        bar += label.center(width) + "|"
        ticks += str(e).rjust(width + 1)
    return bar + "\n" + ticks


def text_table(result):
    head = f"{'PID':<6}{'AT':>5}{'BT':>5}{'PR':>5}{'CT':>6}{'TAT':>6}{'WT':>6}{'RT':>6}"
    lines = [head, "-" * len(head)]
    for m in result.metrics:
        lines.append(f"{m.pid:<6}{m.arrival:>5}{m.burst:>5}{m.priority:>5}"
                     f"{m.completion:>6}{m.turnaround:>6}{m.waiting:>6}{m.response:>6}")
    lines.append("-" * len(head))
    lines.append(f"Avg WT = {result.avg_waiting:.2f}   Avg TAT = {result.avg_turnaround:.2f}   "
                 f"Avg RT = {result.avg_response:.2f}")
    lines.append(f"CPU utilization = {result.cpu_utilization:.1f}%   "
                 f"Throughput = {result.throughput:.3f} proc/unit   "
                 f"Context switches = {result.context_switches}")
    return "\n".join(lines)


def comparison_table(results):
    head = f"{'Algorithm':<14}{'Avg WT':>9}{'Avg TAT':>9}{'Avg RT':>9}{'CPU %':>8}{'Switches':>10}"
    lines = [head, "-" * len(head)]
    for r in results:
        lines.append(f"{r.algorithm:<14}{r.avg_waiting:>9.2f}{r.avg_turnaround:>9.2f}"
                     f"{r.avg_response:>9.2f}{r.cpu_utilization:>8.1f}{r.context_switches:>10}")
    best_wt = min(results, key=lambda r: r.avg_waiting)
    best_rt = min(results, key=lambda r: r.avg_response)
    lines.append("")
    lines.append(f"Lowest average waiting time : {best_wt.algorithm} ({best_wt.avg_waiting:.2f})")
    lines.append(f"Lowest average response time: {best_rt.algorithm} ({best_rt.avg_response:.2f})")
    return "\n".join(lines)


def recommendation(results):
    """Recommendation based only on the calculated values."""
    best_wt = min(results, key=lambda r: r.avg_waiting)
    best_rt = min(results, key=lambda r: r.avg_response)
    lines = [f"- For batch workloads (minimise waiting): {best_wt.algorithm}, "
             f"avg WT {best_wt.avg_waiting:.2f}."]
    lines.append(f"- For interactive workloads (minimise response): {best_rt.algorithm}, "
                 f"avg RT {best_rt.avg_response:.2f}.")
    worst = max(results, key=lambda r: max(m.waiting for m in r.metrics))
    longest = max(worst.metrics, key=lambda m: m.waiting)
    lines.append(f"- Highest single wait: {longest.pid} waits {longest.waiting} units under "
                 f"{worst.algorithm} (starvation risk).")
    return "\n".join(lines)


# ---- images (matplotlib) --------------------------------------------------
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def save_gantt_charts(results, out_dir):
    plt = _plt()
    os.makedirs(out_dir, exist_ok=True)
    pids = sorted({p for r in results for p, _, _ in r.timeline if p != IDLE})
    cmap = plt.get_cmap("tab20")
    colors = {pid: cmap(i % 20) for i, pid in enumerate(pids)}
    fig, axes = plt.subplots(len(results), 1, figsize=(12, 1.4 * len(results) + 1), squeeze=False)
    end = max(r.total_time for r in results)
    for ax, r in zip(axes[:, 0], results):
        for pid, s, e in r.timeline:
            ax.barh(0, e - s, left=s, height=0.6, edgecolor="black",
                    color="#dddddd" if pid == IDLE else colors[pid],
                    hatch="//" if pid == IDLE else None)
            if e - s >= 1:
                ax.text((s + e) / 2, 0, "idle" if pid == IDLE else pid,
                        ha="center", va="center", fontsize=8)
        ax.set_yticks([0])
        ax.set_yticklabels([r.algorithm])
        ax.set_xlim(0, end)
        ax.set_xticks(range(0, end + 1, max(1, end // 25)))
        ax.grid(axis="x", linestyle=":", alpha=0.5)
    axes[-1, 0].set_xlabel("Time")
    fig.suptitle("Gantt charts")
    fig.tight_layout()
    path = os.path.join(out_dir, "gantt_charts.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def save_comparison_graph(results, out_dir):
    plt = _plt()
    os.makedirs(out_dir, exist_ok=True)
    names = [r.algorithm for r in results]
    series = [("Avg waiting", [r.avg_waiting for r in results]),
              ("Avg turnaround", [r.avg_turnaround for r in results]),
              ("Avg response", [r.avg_response for r in results])]
    x = range(len(names))
    w = 0.27
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, (label, vals) in enumerate(series):
        bars = ax.bar([xi + (i - 1) * w for xi in x], vals, w, label=label)
        ax.bar_label(bars, fmt="%.1f", fontsize=7)
    ax.set_xticks(list(x))
    ax.set_xticklabels(names)
    ax.set_ylabel("Time units")
    ax.set_title("Algorithm comparison (lower is better)")
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    path = os.path.join(out_dir, "comparison.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
