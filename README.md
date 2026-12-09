# Multi-Robot Task Scheduling

Does assigning each warehouse task to its fastest robot also finish the whole workload fastest? This Python project starts with two robots and four simulated tasks. It uses an exhaustive solver to check whether the simple assignment rule finds the best schedule on the same inputs.

## 1. Choose a script

| File | What it does |
| --- | --- |
| [基础任务分配程序.py](%E5%9F%BA%E7%A1%80%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Assigns each task to the faster robot using a fixed duration table. This introductory fixture is separate and uses minutes. |
| [进阶任务分配程序.py](%E8%BF%9B%E9%98%B6%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Checks robot capabilities, estimates travel time as distance divided by speed, and assigns each task to its fastest eligible robot. This fixture uses seconds. |
| [基础优化求解器.py](%E5%9F%BA%E7%A1%80%E4%BC%98%E5%8C%96%E6%B1%82%E8%A7%A3%E5%99%A8.py) | Uses the same four-task fixture as the capability-aware script. B and C have one eligible robot each; the solver tries all four assignments for A and D and keeps the schedule with the shortest makespan. |

## 2. Run the scripts

Use **Python 3.12 or newer** to run all three scripts as written. No third-party packages or external data files are needed.

Open a script in Thonny and press **F5**, or run it from the repository directory:

```bash
python "基础任务分配程序.py"
python "进阶任务分配程序.py"
python "基础优化求解器.py"
```

## 3. Check the outputs

- **Basic assignment:** 18 minutes on its own fixture. Do not compare this number with the seconds-based fixture.
- **Capability-aware assignment:** R1 takes A, B and D (100 s, 9 items); R2 takes C (60 s, 1 item). The makespan is **100 s** because the robots work in parallel.
- **Exhaustive solver:** prints candidate makespans of **100, 135, 105 and 180 s** and selects **100 s**, with the same assignment as the capability-aware baseline. The baseline is therefore already optimal on this particular fixture.

See the [V0.2 benchmark notes](docs/v0.2-benchmark.md) for the full enumeration and a second fixture. In that fixture, changing only D's distance to 84 m gives expected makespans of **120 s** for the baseline and **105 s** for the exhaustive optimum.

## 4. Current scope and next steps

The simulation assumes all tasks are available at the start. Each robot does one task at a time. Travel time excludes loading, return trips and congestion. Item count is recorded but does not affect duration. The capability-aware script defines an availability flag but does not apply it yet; the solver is specific to this fixture.

Next, apply availability filtering, report infeasible tasks, and add an **earliest-finish** baseline that accounts for each robot's queued work. Compare it with fastest-per-task and exhaustive search on the same fixtures.
