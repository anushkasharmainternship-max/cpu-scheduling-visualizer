"""OS Resource Management Simulator.

Modules:
  scheduling  - CPU scheduling (FCFS, SJF, SRTF, Priority, Priority-P, Round Robin)
  memory      - page replacement (FIFO, LRU, Optimal) and allocation (First/Best/Worst Fit)
  deadlock    - Banker's safety, resource request, detection and recovery
  disk        - disk scheduling (FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK)
  validation  - input checking shared by all modules
  analysis    - runs modules on a common dataset, builds tables, traces and charts
  logger      - activity log (logs/activity.log)
"""
__version__ = "2.0.0"
