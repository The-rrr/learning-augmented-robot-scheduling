# Multi-Robot Task Scheduling

A small Python project exploring a scheduling question: **does assigning every task to the fastest eligible robot produce the best overall schedule?** The current scripts establish a baseline on four simulated warehouse tasks and two robots.

## 1. Choose a script

| File | What it does |
| --- | --- |
| [基础任务分配程序.py](%E5%9F%BA%E7%A1%80%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Uses a fixed table of estimated durations and assigns each task independently to the faster robot. |
| [进阶任务分配程序.py](%E8%BF%9B%E9%98%B6%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Filters tasks by robot capability, estimates travel time as distance divided by speed, and assigns each shared task to the fastest eligible robot. |

## 2. Run it

Use Python 3.12 or newer to run both scripts as written. No third-party packages or external data files are needed.

In Thonny, open either file and press **F5**. Or run the scripts from the repository directory:

```bash
python "基础任务分配程序.py"
python "进阶任务分配程序.py"
```

## 3. Check the result

The basic example uses fixed durations in minutes: the expected makespan is **18 minutes**. The capability-aware example uses a separate dataset and measures time in seconds:

| Robot | Assigned tasks | Items | Estimated time |
| --- | --- | ---: | ---: |
| R1 | A, B, D | 9 | 100 s |
| R2 | C | 1 | 60 s |

The robots work in parallel, so the **makespan** (time until all tasks finish) is **100 seconds**, the larger of the two robot totals. This output was checked in Thonny. The scripts use different fixtures and units, so their numbers are not a performance comparison.

## 4. Next step

Compare this baseline with an **earliest-finish** rule that includes each robot's already assigned work, using the same inputs for both. The current two-robot example does not account for return trips, loading time or congestion. Item count is recorded but does not change the estimated duration, and the availability flag is not yet applied.
