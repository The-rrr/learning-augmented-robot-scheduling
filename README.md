# Multi-Robot Task Scheduling

How quickly can a team finish eight tasks if the fastest robot for each task already has a queue? I built a Python simulator to compare five scheduling methods on the same robot teams and workloads. Each method assigns tasks using estimated durations. The simulator then samples execution times and measures when the last robot finishes.

[Run the simulator](phase-1/03-virtual-factory-simulation/README.md) · [Python source](phase-1/03-virtual-factory-simulation/Project_A_Step3_%E7%AC%AC%E4%B8%89%E6%AD%A5%E5%AE%8C%E6%95%B4%E7%A8%8B%E5%BA%8F.py) · [Results by scenario](phase-1/03-virtual-factory-simulation/example/summary.csv) · [中文学习笔记](phase-1/03-virtual-factory-simulation/Project_A_Step3_Learning_Notes.md)

## What happens when task durations vary?

In the default experiment, three robots share eight tasks. Each of ten generated workloads is evaluated under five timing scenarios with five methods, giving **250 simulated runs**. In the scenario where variability depends on the robot and task, the mean time to finish all eight tasks was **202.52 s** for both exhaustive search and CP-SAT, compared with **355.11 s** for the fastest-per-task rule. The latter ignores work already queued on each robot.

![Three robots execute eight tasks in parallel. R3 finishes last at about 202 seconds.](phase-1/03-virtual-factory-simulation/example/gantt_optimizer.png)

*One CP-SAT schedule from the first workload in `medium_hetero`. Each row shows one robot. The right edge of the last bar gives the team's completion time for this run.*

## Phase 1 roadmap

| Step | Work package | Repository contents |
| --- | --- | --- |
| 01 | [Basic scheduling simulator](phase-1/01-basic-scheduling-simulator/) | 2 task allocation examples |
| 02 | [Traditional scheduling and mathematical optimisation](phase-1/02-traditional-scheduling-and-optimisation/) | 6 scripts and [多机器人任务分配与 Makespan 优化](phase-1/02-traditional-scheduling-and-optimisation/Project_A_Task_Allocation_Notes_v2.md) (Chinese) |
| 03 | [Virtual factory simulation](phase-1/03-virtual-factory-simulation/) | [Runnable simulator](phase-1/03-virtual-factory-simulation/Project_A_Step3_%E7%AC%AC%E4%B8%89%E6%AD%A5%E5%AE%8C%E6%95%B4%E7%A8%8B%E5%BA%8F.py), [25 method and scenario combinations](phase-1/03-virtual-factory-simulation/example/summary.csv) and [Chinese notes](phase-1/03-virtual-factory-simulation/Project_A_Step3_Learning_Notes.md) |
| 04 | [Machine learning dataset generation](phase-1/04-ml-dataset-generation/) | Planned |
| 05 | [Task duration prediction](phase-1/05-task-duration-prediction/) | Planned |
| 06 | [Prediction model evaluation](phase-1/06-prediction-model-evaluation/) | Planned |
| 07 | [Prediction + optimisation](phase-1/07-prediction-and-optimisation/) | Planned |
| 08 | [Decision quality evaluation](phase-1/08-decision-quality-evaluation/) | Planned |
| 09 | [Uncertainty modelling](phase-1/09-uncertainty-modelling/) | Planned |
| 10 | [Robust optimisation](phase-1/10-robust-optimisation/) | Planned |
| 11 | [Comparative research experiments](phase-1/11-comparative-research-experiments/) | Planned |
| 12 | [UROP research deliverables](phase-1/12-urop-research-deliverables/) | Planned |

## Steps 01–02 · Introductory examples and exhaustive solver

| File | What it does |
| --- | --- |
| [基础任务分配程序.py](phase-1/01-basic-scheduling-simulator/%E5%9F%BA%E7%A1%80%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Assigns each task to the faster robot using a fixed duration table. This introductory fixture is separate and uses minutes. |
| [进阶任务分配程序.py](phase-1/01-basic-scheduling-simulator/%E8%BF%9B%E9%98%B6%E4%BB%BB%E5%8A%A1%E5%88%86%E9%85%8D%E7%A8%8B%E5%BA%8F.py) | Checks robot capabilities, estimates travel time as distance divided by speed, and assigns each task to its fastest eligible robot. This fixture uses seconds. |
| [基础优化求解器.py](phase-1/02-traditional-scheduling-and-optimisation/%E5%9F%BA%E7%A1%80%E4%BC%98%E5%8C%96%E6%B1%82%E8%A7%A3%E5%99%A8.py) | Uses the same four-task fixture as the capability-aware script. B and C have one eligible robot each; the solver tries all four assignments for A and D and keeps the schedule with the shortest makespan. |

### Run the introductory examples and solver

Use **Python 3.12 or newer** to run the three introductory scripts. They use Python's standard library and embedded example data.

Open a script in Thonny and press **F5**, or run it from the repository directory:

```bash
python "phase-1/01-basic-scheduling-simulator/基础任务分配程序.py"
python "phase-1/01-basic-scheduling-simulator/进阶任务分配程序.py"
python "phase-1/02-traditional-scheduling-and-optimisation/基础优化求解器.py"
```

### Check the outputs

- **Basic assignment** reaches a makespan of 18 minutes on its own fixture.
- **Capability-aware assignment:** R1 takes A, B and D (100 s, 9 items); R2 takes C (60 s, 1 item). The makespan is **100 s** because the robots work in parallel.
- **Exhaustive solver:** prints candidate makespans of **100, 135, 105 and 180 s** and selects **100 s**, with the same assignment as the capability-aware baseline. The baseline is therefore already optimal on this particular fixture.

See the [V0.2 benchmark notes](docs/v0.2-benchmark.md) for the full enumeration and a second fixture. In that fixture, changing only D's distance to 84 m gives expected makespans of **120 s** for the baseline and **105 s** for the exhaustive optimum.

## Step 02 · Compare five methods on a fixed processing-time table

The five scripts below use the same fixed processing-time table for tasks A–D and robots R1–R2. The robots work in parallel, and each robot processes its assigned tasks one at a time. The makespan is the largest sum of processing times assigned to any one robot. The values below are in example time units.

| Method | Script | Assignment rule | Makespan |
| --- | --- | --- | ---: |
| Random | [Random algorithm（随机算法）.py](phase-1/02-traditional-scheduling-and-optimisation/Random%20algorithm%EF%BC%88%E9%9A%8F%E6%9C%BA%E7%AE%97%E6%B3%95%EF%BC%89.py) | Chooses a robot at random for each task using seed `42`. | 13 |
| Round robin | [Round Robin（轮询算法）.py](phase-1/02-traditional-scheduling-and-optimisation/Round%20Robin%EF%BC%88%E8%BD%AE%E8%AF%A2%E7%AE%97%E6%B3%95%EF%BC%89.py) | Cycles through the robots in task order. | 11 |
| Greedy (earliest finish) | [Greedy algorithm(贪心算法).py](phase-1/02-traditional-scheduling-and-optimisation/Greedy%20algorithm%28%E8%B4%AA%E5%BF%83%E7%AE%97%E6%B3%95%29.py) | Assigns each task to the robot with the lowest sum of current workload and task duration. | 10 |
| Exhaustive search | [Exhaustive Search（穷举算法）.py](phase-1/02-traditional-scheduling-and-optimisation/Exhaustive%20Search%EF%BC%88%E7%A9%B7%E4%B8%BE%E7%AE%97%E6%B3%95%EF%BC%89.py) | Evaluates all 16 possible assignments and keeps one with the lowest makespan. | 7 |
| Constraint optimisation (CP-SAT) | [constraints optimization（限制优化）.py](phase-1/02-traditional-scheduling-and-optimisation/constraints%20optimization%EF%BC%88%E9%99%90%E5%88%B6%E4%BC%98%E5%8C%96%EF%BC%89.py) | Assigns every task to exactly one robot and minimises the largest workload with OR-Tools. | 7 |

Install OR-Tools with the same Python interpreter you use to run the scripts. All five import OR-Tools, and the constraint optimisation script uses its CP-SAT solver.

```bash
python -m pip install ortools
python "phase-1/02-traditional-scheduling-and-optimisation/Random algorithm（随机算法）.py"
python "phase-1/02-traditional-scheduling-and-optimisation/Round Robin（轮询算法）.py"
python "phase-1/02-traditional-scheduling-and-optimisation/Greedy algorithm(贪心算法).py"
python "phase-1/02-traditional-scheduling-and-optimisation/Exhaustive Search（穷举算法）.py"
python "phase-1/02-traditional-scheduling-and-optimisation/constraints optimization（限制优化）.py"
```

Tested with Python 3.12 and OR-Tools 9.15. Each script prints its task assignment, per-robot workloads and makespan. Exhaustive search and CP-SAT both reach **7** on this example. In their solution, R1 takes B and C (7 time units) and R2 takes A and D (5 time units). CP-SAT also reports its solver status.

## Step 03 · Run the stochastic simulator

[Python source](phase-1/03-virtual-factory-simulation/Project_A_Step3_%E7%AC%AC%E4%B8%89%E6%AD%A5%E5%AE%8C%E6%95%B4%E7%A8%8B%E5%BA%8F.py) · [Bilingual guide](phase-1/03-virtual-factory-simulation/README.md) · [Learning notes in Chinese](phase-1/03-virtual-factory-simulation/Project_A_Step3_Learning_Notes.md)

The simulator uses three robots and eight tasks by default. Each robot can only take tasks that match its capabilities. All tasks arrive at time zero. The simulator builds the schedules first, then samples task durations and records the order in which tasks start and finish.

**The greedy rule changes between experiments.** Step 02 accounts for work already in each queue. Step 03 picks the eligible robot with the shortest estimated duration for the current task. The two experiments also use different workloads and units, so their makespans cannot be compared directly.

### Run from the repository root

The commands below install the dependencies, run the self-tests and launch the full experiment. The example results were generated with Python 3.14.5, Matplotlib 3.11.2 and OR-Tools 9.15.6755.

```bash
python -m pip install matplotlib ortools
python "phase-1/03-virtual-factory-simulation/Project_A_Step3_第三步完整程序.py" --test-only
python "phase-1/03-virtual-factory-simulation/Project_A_Step3_第三步完整程序.py"
```

The self-tests include a hand-calculated 30-second schedule. With the default seed of 42, the full experiment evaluates 10 workloads × 5 timing scenarios × 5 methods. Look for **Completed simulations: 250** and the results folder path in the terminal.

### Read the results

The table shows the mean time until the last robot finishes, in seconds. Each value averages 10 workloads. In the final column, timing variability depends on both the robot and the task.

| Method | No timing noise | Variable noise by robot and task |
| --- | ---: | ---: |
| Random | 310.10 | 316.84 |
| Round robin | 259.52 | 261.66 |
| Greedy, fastest eligible robot | 353.32 | 355.11 |
| Exhaustive search | 183.22 | 202.52 |
| OR-Tools CP-SAT | 183.22 | 202.52 |

Both exact methods reached the same mean completion time in these runs. CP-SAT's `OPTIMAL` status applies to the schedule calculated from estimated durations rounded up to hundredths of a second. Actual execution times can still vary.

Open `results_step3` in the directory where you ran the command. The program adds a numeric suffix if the folder already contains results.

| Output | What to look for |
| --- | --- |
| [summary.csv](phase-1/03-virtual-factory-simulation/example/summary.csv) | Compare mean and 95th-percentile makespan across all 25 method and scenario combinations. |
| `run_metrics.csv` | Inspect individual runs, including delay rate and robot utilisation. |
| `execution_log.csv` and `event_log.csv` | Trace when each robot started and finished a task. |
| [Example Gantt chart](phase-1/03-virtual-factory-simulation/example/gantt_optimizer.png) | Follow the first CP-SAT run under `medium_hetero` and see which robot finished last. |

## Step 04 · Planned dataset for duration prediction

The next milestone is to build a training dataset from the Step 03 execution logs. Each example will pair information available at assignment time with the duration observed after execution. The observed duration will be the prediction target.

Two scheduling questions remain open for later experiments. How does filtering out unavailable robots change the assignments? How much does the queue-aware rule from Step 02 improve completion time on the same Step 03 workloads?
