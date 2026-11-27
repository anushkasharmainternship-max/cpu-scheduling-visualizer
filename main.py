"""CPU Scheduling Visualizer & Performance Analyzer.

Usage:
  python main.py                              # interactive input
  python main.py -f samples/sample1.csv       # input from CSV
  python main.py -f samples/sample1.csv -q 3  # Round Robin quantum = 3
  python main.py -f samples/sample1.csv -a fcfs rr   # only some algorithms
"""
import argparse
import os
import sys

from scheduler.algorithms import ALGORITHMS
from scheduler.io_utils import InputError, load_csv, read_interactive
from scheduler import report


def main(argv=None):
    ap = argparse.ArgumentParser(description="CPU Scheduling Visualizer & Performance Analyzer")
    ap.add_argument("-f", "--file", help="CSV file: pid,arrival,burst,priority")
    ap.add_argument("-q", "--quantum", type=int, default=2, help="Round Robin time quantum (default 2)")
    ap.add_argument("-a", "--algorithms", nargs="+", choices=list(ALGORITHMS), default=list(ALGORITHMS),
                    help="algorithms to run (default: all)")
    ap.add_argument("-o", "--out", default="output", help="folder for charts (default: output)")
    ap.add_argument("--no-charts", action="store_true", help="skip saving PNG charts")
    args = ap.parse_args(argv)

    try:
        if args.quantum <= 0:
            raise InputError("Time quantum must be a positive integer.")
        processes = load_csv(args.file) if args.file else read_interactive()
    except InputError as e:
        print(f"Error: {e}")
        return 1

    results = []
    for name in args.algorithms:
        fn = ALGORITHMS[name]
        r = fn(processes, args.quantum) if name == "rr" else fn(processes)
        results.append(r)
        print("\n" + "=" * 64)
        print(f" {r.algorithm}")
        print("=" * 64)
        print(report.text_gantt(r))
        print()
        print(report.text_table(r))

    print("\n" + "=" * 64)
    print(" COMPARISON")
    print("=" * 64)
    print(report.comparison_table(results))
    print("\nRECOMMENDATION (based on calculated values)")
    print(report.recommendation(results))

    if not args.no_charts:
        g = report.save_gantt_charts(results, args.out)
        c = report.save_comparison_graph(results, args.out)
        print(f"\nCharts saved: {os.path.abspath(g)}\n              {os.path.abspath(c)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
