# Project A · Step 3 | 多机器人任务调度与随机执行仿真
# Project A · Step 3 | Multi-robot task scheduling with stochastic execution times
# 在 VS Code 直接点运行。首次安装依赖：python -m pip install matplotlib ortools
# Click Run in VS Code. First install the dependencies with python -m pip install matplotlib ortools
# 所有时间均以秒为单位。数据由模拟生成，任务都在 0 秒到达。
# All times are in seconds. The data are simulated, and all tasks arrive at time zero.
# 学习顺序：先看 3.1–3.4，再看 3.5 中的 greedy，最后看 3.6–3.10。
# Read sections 3.1–3.4 first, then the greedy algorithm in 3.5, followed by 3.6–3.10.
# 只想看一轮时，把 repeats 改成 1。想看每个事件，把 show_events 改成 True。
# Set repeats to 1 for a single run. Set show_events to True to print the event sequence.

n_robots = 3
n_tasks = 8
repeats = 10
seed = 42
output_folder = "results_step3"
show_events = False
test_only = False
brute_limit = 100_000
time_limit = 10

import random
import math
import statistics
import itertools
import heapq
import time
import csv
from pathlib import Path
import argparse

# 可选的终端参数。直接点运行时沿用上方设置。
# Optional command-line arguments override the settings above.
parser = argparse.ArgumentParser(description="Project A Step 3")
parser.add_argument("--robots", type=int)
parser.add_argument("--tasks", type=int)
parser.add_argument("--repeats", type=int)
parser.add_argument("--seed", type=int)
parser.add_argument("--output")
parser.add_argument("--test-only", action="store_true")
args, extra_args = parser.parse_known_args()
if args.robots is not None:
    n_robots = args.robots
if args.tasks is not None:
    n_tasks = args.tasks
if args.repeats is not None:
    repeats = args.repeats
if args.seed is not None:
    seed = args.seed
if args.output is not None:
    output_folder = args.output
if args.test_only:
    test_only = True

if min(n_robots, n_tasks, repeats) < 1:
    raise ValueError("机器人数量、任务数量和重复次数都必须至少为 1。\n"
                     "The robot count, task count and number of repetitions must each be at least 1.")

# 优先使用 OR-Tools。只有未安装时才尝试备用求解器。
# Use OR-Tools first. Try the backup solver only if OR-Tools is unavailable.
backend = "OR-Tools"
try:
    from ortools.sat.python import cp_model
except ImportError:
    try:
        import numpy as np
        from scipy.optimize import milp, LinearConstraint, Bounds
        from scipy.sparse import lil_matrix
        backend = "SciPy"
    except ImportError:
        backend = "none"
        print("未找到 OR-Tools 或 SciPy，跳过优化器，继续运行其他算法。\n"
              "Neither OR-Tools nor SciPy is available. Skipping the optimizer and running the other algorithms.")

if test_only:
    # 第一轮做小规模随机测试，第二轮做 A、B、C、D 的 30 秒手算测试。
    # Run a small random test first, then check the 30-second example with tasks A, B, C and D.
    n_robots, n_tasks, repeats, seed = 3, 7, 2, 42
else:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    # 每次运行保留前一次结果，避免实验数据被覆盖。
    # Keep previous results by choosing a new output folder when needed.
    output = Path(output_folder)
    number = 1
    while output.exists() and (not output.is_dir() or any(output.iterdir())):
        output = Path(output_folder + "_" + str(number))
        number += 1
    output.mkdir(parents=True, exist_ok=True)

TASK_TYPES = ("transport", "pallet", "heavy_transport")
ALGORITHMS = ("random", "round_robin", "greedy", "brute_force", "optimizer")
SCENARIOS = {
    "deterministic": ("homoscedastic", 0.0),
    "low_homo": ("homoscedastic", 0.05),
    "medium_homo": ("homoscedastic", 0.15),
    "high_homo": ("homoscedastic", 0.30),
    "medium_hetero": ("heteroscedastic", 0.15),
}

# 下列列表收集所有轮次的数据。每个元素都是 CSV 里的一行。
# These lists collect data across runs. Each entry represents one CSV row.
robot_rows = []
task_rows = []
pair_rows = []
executions = []
events = []
metrics = []
skipped = []

for rep in range(repeats):

    # 三个种子分别决定输入、执行波动和随机分配，便于复现。
    # Separate seeds make the input data, execution noise and random assignments reproducible.
    scene_seed = seed + rep * 1009
    noise_seed = scene_seed + 100_000_000
    schedule_seed = scene_seed + 200_000_000
    rng = random.Random(scene_seed)

    # 3.1 生成机器人。每台机器人的能力列表单独抽取。
    # 3.1 Generate robots. Sample each robot’s capabilities separately.
    robots = {}
    for i in range(n_robots):
        rid = "R" + str(i + 1)
        speed = round(rng.uniform(0.6, 1.6), 2)
        processing_rate = round(rng.uniform(0.5, 2.0), 2)
        count = rng.randint(1, len(TASK_TYPES))
        capabilities = rng.sample(TASK_TYPES, count)
        variability = round(rng.uniform(0.6, 1.4), 2)
        robots[rid] = {
            "speed": speed,
            "processing_rate": processing_rate,
            "capabilities": capabilities,
            "variability": variability,
        }

    # 若所有机器人都缺少某种能力，随机挑一台补上。
    # If no robot has a required capability, give it to one randomly selected robot.
    for kind in TASK_TYPES:
        found = False
        for rid in robots:
            if kind in robots[rid]["capabilities"]:
                found = True
                break
        if not found:
            rid = rng.choice(list(robots))
            robots[rid]["capabilities"].append(kind)

    # 3.2 生成任务。字典的插入顺序就是后续各算法的任务遍历顺序。
    # 3.2 Generate tasks. Each algorithm visits tasks in dictionary insertion order.
    tasks = {}
    for i in range(n_tasks):
        tid = "T" + str(i + 1)
        tasks[tid] = {
            "type": rng.choice(TASK_TYPES),
            "distance": rng.randint(10, 100),
            "workload": rng.randint(1, 10),
            "release_time": 0,
        }

    # 仅在自检的第二轮替换为固定样例。正常实验直接跳过这一段。
    # Use the fixed example only for the second self-test. Skip it during regular experiments.
    hand_check = test_only and rep == 1
    if hand_check:
        robots = {
            "R1": {"speed": 1, "processing_rate": 1, "capabilities": ["transport"], "variability": 1},
            "R2": {"speed": 1, "processing_rate": 1, "capabilities": ["pallet"], "variability": 1},
        }
        tasks = {}
        for tid, kind, distance in [("A","transport",11), ("B","pallet",13),
                                    ("C","transport",17), ("D","pallet",12)]:
            tasks[tid] = {"type": kind, "distance": distance, "workload": 1, "release_time": 0}

    # 3.3 预计耗时矩阵。顺便记录每项任务有哪些机器人可以选择。
    # 3.3 Build the expected duration matrix and list the eligible robots for each task.
    expected = {}
    candidates = {}
    for tid, task in tasks.items():
        if task["release_time"] != 0:
            raise ValueError("当前版本只处理在 0 秒到达的任务。 / This version only supports tasks that arrive at time zero.")
        candidates[tid] = []
        for rid, robot in robots.items():
            if task["type"] in robot["capabilities"]:
                travel_time = task["distance"] / robot["speed"]
                processing_time = task["workload"] / robot["processing_rate"]
                expected[rid, tid] = travel_time + processing_time
                candidates[tid].append(rid)
        if not candidates[tid]:
            raise ValueError("没有机器人能执行任务 " + tid + " / No robot can perform task " + tid)

    # 3.4 按统一规则设置截止时间。期限只用于评估，不影响五种算法选人。
    # 3.4 Set deadlines consistently. All five algorithms use them only for evaluation.
    fastest = {}
    for tid in tasks:
        time_list = []
        for rid in candidates[tid]:
            time_list.append(expected[rid, tid])
        fastest[tid] = min(time_list)

    longest_task = max(fastest.values())
    average_work = sum(fastest.values()) / len(robots)
    lower_bound = max(longest_task, average_work)
    for tid in tasks:
        tasks[tid]["deadline"] = 1.2 * lower_bound + 0.5 * fastest[tid]

    for rid, robot in robots.items():
        row = {"rep": rep, "scene_seed": scene_seed, "robot": rid}
        row.update(robot)
        row["capabilities"] = ";".join(robot["capabilities"])
        robot_rows.append(row)
    for tid, task in tasks.items():
        row = {"rep": rep, "scene_seed": scene_seed, "task": tid}
        row.update(task)
        task_rows.append(row)

    # 3.5 五种调度算法。先排计划，后面才抽取实际耗时。
    # 3.5 Build all five schedules before sampling actual durations.
    plans = {}
    robot_ids = list(robots)
    task_ids = list(tasks)
    planned_scores = {}

    for algorithm in ALGORITHMS:
        begin = time.perf_counter()
        assignment = {}
        for rid in robots:
            assignment[rid] = []
        solver = "heuristic"

        # ① 随机：每项任务从能执行它的机器人中抽取一个。
        # ① Random. For each task, choose one eligible robot at random.
        if algorithm == "random":
            schedule_rng = random.Random(schedule_seed)
            for tid in tasks:
                rid = schedule_rng.choice(candidates[tid])
                assignment[rid].append(tid)

        # ② 轮询：每试一台就移动指针，走到末尾后回到第一台。
        # ② Round robin. Advance after each attempt and wrap back to the first robot.
        elif algorithm == "round_robin":
            pointer = 0
            for tid in tasks:
                for attempt in range(len(robots)):
                    rid = robot_ids[pointer]
                    pointer = (pointer + 1) % len(robots)
                    if rid in candidates[tid]:
                        assignment[rid].append(tid)
                        break

        # ③ 贪心：只比较这项任务本身的用时，不计已有排队时间。
        # ③ Greedy. Choose the shortest task duration without accounting for queued work.
        elif algorithm == "greedy":
            for tid in tasks:
                best_time = float("inf")
                best_robot = None
                for rid in candidates[tid]:
                    if expected[rid, tid] < best_time:
                        best_time = expected[rid, tid]
                        best_robot = rid
                assignment[best_robot].append(tid)

        # ④ 穷举：从每个候选列表各取一台，比较完整分配的最大负载。
        # ④ Exhaustive search. Pick one robot per task and compare the maximum loads of all assignments.
        elif algorithm == "brute_force":
            options = []
            combinations = 1
            for tid in task_ids:
                options.append(candidates[tid])
                combinations *= len(candidates[tid])
            if combinations > brute_limit:
                skipped.append({"rep": rep, "algorithm": algorithm,
                                "reason": "skipped: too many combinations"})
                continue

            best_score = float("inf")
            # 星号把多个候选列表依次交给 product，等价于多层循环。
            # The asterisk unpacks the candidate lists into product, which acts like nested loops.
            for choice in itertools.product(*options):
                trial_loads = {}
                for rid in robots:
                    trial_loads[rid] = 0.0
                for i in range(len(task_ids)):
                    rid = choice[i]
                    tid = task_ids[i]
                    trial_loads[rid] += expected[rid, tid]
                score = max(trial_loads.values())
                if score < best_score:
                    best_score = score
                    best_choice = choice
            for i in range(len(task_ids)):
                rid = best_choice[i]
                assignment[rid].append(task_ids[i])
            solver = "exact enumeration"

        # ⑤ 优化器：决策变量 x[rid,tid] 为 1 表示选中这一对。
        # ⑤ Optimizer. A value of 1 for x[rid, tid] selects that robot–task pair.
        elif algorithm == "optimizer":
            ticks = {}
            for pair, duration in expected.items():
                ticks[pair] = math.ceil(duration * 100)  # 以 0.01 秒为一格 / One tick equals 0.01 s.
            upper = sum(ticks.values())
            if backend == "OR-Tools":
                model = cp_model.CpModel()
                x = {}
                for rid, tid in ticks:
                    x[rid, tid] = model.NewBoolVar("x_" + rid + "_" + tid)
                cmax = model.NewIntVar(0, upper, "makespan_ticks")

                # 每个任务恰好分配给一台兼容的机器人。
                # Assign each task to exactly one eligible robot.
                for tid in tasks:
                    terms = []
                    for rid in candidates[tid]:
                        terms.append(x[rid, tid])
                    model.Add(sum(terms) == 1)

                # 每台机器人的负载都不能超过总工期，再把总工期压到最小。
                # Bound each robot’s load by the makespan, then minimize the makespan.
                for rid in robots:
                    terms = []
                    for tid in tasks:
                        if (rid, tid) in x:
                            terms.append(ticks[rid, tid] * x[rid, tid])
                    model.Add(sum(terms) <= cmax)
                model.Minimize(cmax)
                engine = cp_model.CpSolver()
                engine.parameters.max_time_in_seconds = time_limit
                engine.parameters.num_search_workers = 1
                engine.parameters.random_seed = 0
                status = engine.Solve(model)
                solver = "OR-Tools: " + engine.StatusName(status)
                if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                    skipped.append({"rep": rep, "algorithm": algorithm, "reason": solver})
                    continue
                for rid, tid in x:
                    if engine.Value(x[rid, tid]) == 1:
                        assignment[rid].append(tid)

            elif backend == "SciPy":
                # 备用分支：把相同的约束写成矩阵，最后一列是总工期。
                # The backup solver uses the same constraints in matrix form. The last column is the makespan.
                pairs = list(ticks)
                n = len(pairs) + 1
                a = lil_matrix((len(tasks) + len(robots), n))
                for k, (rid, tid) in enumerate(pairs):
                    a[task_ids.index(tid), k] = 1
                    a[len(tasks) + robot_ids.index(rid), k] = ticks[rid, tid]
                for i in range(len(robots)):
                    a[len(tasks) + i, -1] = -1
                lb = np.r_[np.ones(len(tasks)), np.full(len(robots), -np.inf)]
                ub = np.r_[np.ones(len(tasks)), np.zeros(len(robots))]
                objective = np.zeros(n)
                objective[-1] = 1
                result = milp(objective, integrality=np.ones(n),
                              bounds=Bounds(np.zeros(n), np.r_[np.ones(n-1), upper]),
                              constraints=LinearConstraint(a.tocsr(), lb, ub),
                              options={"time_limit": time_limit, "mip_rel_gap": 0.0})
                if result.x is None or result.status not in (0, 1):
                    skipped.append({"rep": rep, "algorithm": algorithm,
                                    "reason": "SciPy MILP: no solution (status " + str(result.status) + ")"})
                    continue
                for k, (rid, tid) in enumerate(pairs):
                    if result.x[k] > 0.5:
                        assignment[rid].append(tid)
                solver = "SciPy MILP: OPTIMAL"
                if result.status == 1:
                    solver = "SciPy MILP: FEASIBLE (time limit)"
            else:
                skipped.append({"rep": rep, "algorithm": algorithm,
                                "reason": "skipped: install ortools or scipy"})
                continue

        elapsed = time.perf_counter() - begin
        # 验证每项任务只出现一次，保存各自计划，避免下一种算法覆盖它。
        # Check that each task appears once. Save each plan separately so the next algorithm cannot overwrite it.
        assigned = []
        loads = {}
        for rid, queue in assignment.items():
            times = []
            for tid in queue:
                if (rid, tid) not in expected:
                    raise ValueError("有任务分给了不兼容的机器人。 / A task was assigned to an incompatible robot.")
                assigned.append(tid)
                times.append(expected[rid, tid])
            loads[rid] = sum(times)
        if set(assigned) != set(tasks) or len(assigned) != len(tasks):
            raise ValueError("有遗漏或重复的任务。 / One or more tasks are missing or duplicated.")
        planned_scores[algorithm] = max(loads.values())
        plans[algorithm] = (assignment, solver, elapsed)

    # 穷举可用时，它给出了浮点耗时下的最小预计工期。
    # Exhaustive search gives the minimum predicted makespan using unrounded durations when available.
    if "brute_force" in plans:
        for name, score in planned_scores.items():
            assert score + 1e-8 >= planned_scores["brute_force"]
        if "optimizer" in plans and "OPTIMAL" in plans["optimizer"][1]:
            assert planned_scores["optimizer"] <= planned_scores["brute_force"] + len(tasks)*0.01 + 1e-8

    # 3.6 每轮实验使用五种波动设置。所有算法共用同一张实际耗时表。
    # 3.6 Test five uncertainty settings per run. All algorithms share the same sampled durations in each setting.
    for scenario in SCENARIOS:
        mode, level = SCENARIOS[scenario]
        common_sd = level * statistics.median(expected.values())
        noise_rng = random.Random(noise_seed)
        sd = {}
        actual = {}
        for pair, mu in expected.items():
            rid, tid = pair
            if mode == "homoscedastic":
                sd[pair] = common_sd
            else:
                task_factor = 0.8 + 0.04 * tasks[tid]["workload"]
                sd[pair] = level * mu * robots[rid]["variability"] * task_factor

            # 对数正态抽样：保证耗时大于零，理论均值仍为 mu。
            # Lognormal sampling keeps durations positive and preserves the theoretical mean mu.
            z = noise_rng.gauss(0, 1)
            ratio = sd[pair] / mu
            sigma2 = math.log1p(ratio ** 2)
            exponent = math.sqrt(sigma2) * z - 0.5 * sigma2
            actual[pair] = mu * math.exp(exponent)
            assert actual[pair] > 0
            pair_rows.append({"rep": rep, "scenario": scenario, "robot": rid, "task": tid,
                              "expected": mu, "target_sd": sd[pair], "actual_private": actual[pair]})

        if level == 0:
            assert actual == expected
        if mode == "homoscedastic":
            assert len(set(sd.values())) == 1
        if test_only and mode == "heteroscedastic":
            assert len(set(sd.values())) > 1

        # 3.7 每个算法从时刻 0 独立开始。机器人之间并行，每台内部串行。
        # 3.7 Start each algorithm at time zero. Robots run in parallel, each processing one task at a time.
        for algorithm in plans:
            assignment, solver, elapsed = plans[algorithm]
            meta = {"rep": rep, "scene_seed": scene_seed, "noise_seed": noise_seed,
                    "schedule_seed": schedule_seed, "scenario": scenario,
                    "algorithm": algorithm, "solver": solver}

            # 先算计划起止时间，留给后面计算误差。
            # Compute planned start and finish times first so we can measure errors later.
            planned = {}
            for rid, queue in assignment.items():
                planned_clock = 0.0
                for tid in queue:
                    planned_finish = planned_clock + expected[rid, tid]
                    planned[rid, tid] = (planned_clock, planned_finish)
                    planned_clock = planned_finish

            clock = 0.0
            event_queue = []
            event_log = []
            execution_log = []
            robot_state = {}
            task_state = {}
            for tid in tasks:
                task_state[tid] = "pending"

            # 启动每台机器人的第一项任务。堆中四项分别为完成时刻、机器人、任务、队列下标。
            # Start each robot’s first task. Heap entries contain finish time, robot ID, task ID and queue index.
            for rid, queue in assignment.items():
                robot_state[rid] = "idle"
                if queue:
                    tid = queue[0]
                    finish = clock + actual[rid, tid]
                    heapq.heappush(event_queue, (finish, rid, tid, 0))
                    robot_state[rid] = "busy"
                    task_state[tid] = "running"
                    event_log.append({"time": clock, "event": "start", "robot": rid,
                                      "task": tid, "robot_status": "busy", "task_status": "running"})

            # 每次取出最早完成的一项，让刚空闲的机器人立即接下一项。
            # Process the earliest completion, then immediately start the freed robot’s next task.
            start_times = {}
            for rid in robots:
                start_times[rid] = 0.0

            while event_queue:
                finish, rid, tid, index = heapq.heappop(event_queue)
                start = start_times[rid]
                assert clock <= finish and start <= finish
                assert robot_state[rid] == "busy" and task_state[tid] == "running"
                clock = finish
                robot_state[rid] = "idle"
                task_state[tid] = "completed"
                event_log.append({"time": clock, "event": "finish", "robot": rid,
                                  "task": tid, "robot_status": "idle", "task_status": "completed"})

                # 3.8 每次完成时写一行。超过计划完成时刻和超过期限分开计算。
                # 3.8 Log each completion. Track deviation from the planned finish separately from missed deadlines.
                expected_start, expected_finish = planned[rid, tid]
                execution_log.append({
                    "robot": rid, "task": tid, "type": tasks[tid]["type"],
                    "distance": tasks[tid]["distance"], "workload": tasks[tid]["workload"],
                    "speed": robots[rid]["speed"], "processing_rate": robots[rid]["processing_rate"],
                    "robot_variability": robots[rid]["variability"], "target_sd": sd[rid, tid],
                    "expected_duration": expected[rid, tid], "actual_duration": actual[rid, tid],
                    "expected_start": expected_start, "expected_finish": expected_finish,
                    "start": start, "finish": clock, "completion_error": clock - expected_finish,
                    "deadline": tasks[tid]["deadline"],
                    "late": int(clock > tasks[tid]["deadline"]),
                })

                next_index = index + 1
                if next_index < len(assignment[rid]):
                    next_task = assignment[rid][next_index]
                    start_times[rid] = clock
                    next_finish = clock + actual[rid, next_task]
                    heapq.heappush(event_queue, (next_finish, rid, next_task, next_index))
                    robot_state[rid] = "busy"
                    task_state[next_task] = "running"
                    event_log.append({"time": clock, "event": "start", "robot": rid,
                                      "task": next_task, "robot_status": "busy", "task_status": "running"})

            assert len(execution_log) == len(tasks)
            assert len(event_log) == 2 * len(tasks)
            assert set(robot_state.values()) == {"idle"}
            assert set(task_state.values()) == {"completed"}

            # 只展示第一轮中等异方差场景的事件，避免终端打印过多内容。
            # Limit console output to events from the first run under medium heteroscedastic noise.
            if show_events and rep == 0 and scenario == "medium_hetero":
                print(algorithm, assignment)
                for event in event_log:
                    print(round(event["time"], 2), event["robot"], event["task"], event["event"])

            # 3.9 评分。实际工期是最晚完成时刻，所有机器人的忙碌时间可以重叠。
            # 3.9 Evaluate each plan. The last finish time gives the actual makespan. Robots can work simultaneously.
            duration_errors = []
            completion_errors = []
            late_flags = []
            busy_times = []
            finish_times = []
            for row in execution_log:
                duration_errors.append(abs(row["actual_duration"] - row["expected_duration"]))
                completion_errors.append(abs(row["completion_error"]))
                late_flags.append(row["late"])
                busy_times.append(row["actual_duration"])
                finish_times.append(row["finish"])
                record = meta.copy()
                record.update(row)
                executions.append(record)

            event_times = []
            for event in event_log:
                event_times.append(event["time"])
                record = meta.copy()
                record.update(event)
                events.append(record)

            predicted = planned_scores[algorithm]
            realised = max(finish_times)
            utilisation = sum(busy_times) / (len(robots) * realised)
            assert 0 < utilisation <= 1 + 1e-12
            if level == 0:
                assert math.isclose(predicted, realised)
                if hand_check:
                    assert realised == 30
                    assert event_times == [0, 0, 12, 12, 14, 14, 27, 30]

            score = meta.copy()
            score["expected_makespan"] = predicted
            score["actual_makespan"] = realised
            score["makespan_error"] = realised - predicted
            score["duration_mae"] = statistics.mean(duration_errors)
            score["completion_mae"] = statistics.mean(completion_errors)
            score["delay_rate"] = statistics.mean(late_flags)
            score["utilisation"] = utilisation
            score["mean_completion_time"] = statistics.mean(finish_times)
            score["scheduler_seconds"] = elapsed
            metrics.append(score)

            # 把实际执行过程画成甘特图，横条左端表示开始时刻，宽度表示持续时间。
            # Plot actual execution on a Gantt chart. Each bar starts at the task’s start time and spans its duration.
            if not test_only and rep == 0 and scenario == "medium_hetero":
                palette = {"transport": "#377eb8", "pallet": "#4daf4a", "heavy_transport": "#ff9f40"}
                fig, ax = plt.subplots(figsize=(11, max(3, len(robots)*0.55 + 2)))
                for row in execution_log:
                    y = robot_ids.index(row["robot"])
                    ax.barh(y, row["actual_duration"], left=row["start"], height=0.55,
                            color=palette[row["type"]], edgecolor="white")
                    if len(execution_log) <= 35:
                        centre = row["start"] + row["actual_duration"]/2
                        ax.text(centre, y, row["task"], ha="center", va="center", fontsize=8)
                ax.set_yticks(list(range(len(robots))), labels=robot_ids)
                ax.invert_yaxis()
                ax.set_xlabel("Virtual time (seconds)")
                ax.set_title(algorithm + " | medium heteroscedastic | rep 0")
                ax.grid(axis="x", alpha=0.25)
                legend = []
                for kind, colour in palette.items():
                    legend.append(Patch(color=colour, label=kind))
                ax.legend(handles=legend, loc="upper center", bbox_to_anchor=(0.5,-0.17),
                          ncol=3, frameon=False)
                fig.tight_layout()
                fig.savefig(output / ("gantt_" + algorithm + ".png"), dpi=170, bbox_inches="tight")
                plt.close(fig)

# 3.10 所有实验结束后再汇总。同一算法在不同求解状态下分别统计。
# 3.10 Summarize all runs, grouping results by algorithm and solver status within each scenario.
groups = {}
for row in metrics:
    key = (row["scenario"], row["algorithm"], row["solver"])
    if key not in groups:
        groups[key] = []
    groups[key].append(row)

summary = []
for key, group in groups.items():
    scenario, algorithm, solver = key
    result = {"scenario": scenario, "algorithm": algorithm, "solver": solver, "runs": len(group)}

    # 求每个指标在多轮实验中的平均值。
    # Average each metric across runs.
    for field in ["expected_makespan", "actual_makespan", "delay_rate", "utilisation",
                  "duration_mae", "completion_mae", "scheduler_seconds"]:
        values = []
        for row in group:
            values.append(row[field])
        result["mean_" + field] = statistics.mean(values)

        # 从小到大排序，在相邻两个观测之间插值，得到工期的第 95 百分位。
        # Sort the makespans and interpolate between adjacent observations to estimate the 95th percentile.
        if field == "actual_makespan":
            values.sort()
            position = (len(values) - 1) * 0.95
            lo = math.floor(position)
            hi = math.ceil(position)
            result["p95_actual_makespan"] = values[lo] + (position-lo)*(values[hi]-values[lo])
    summary.append(result)

if test_only:
    assert "brute_force" in plans
    if backend != "none":
        assert "optimizer" in plans
    print("自检通过：随机场景、零波动、能力约束、事件顺序与 30 秒手算案例。\n"
          "Self-tests passed for the random scenario, zero noise, capability constraints, event order and the 30-second example.")
else:
    # 每个列表写入一份表格。跳过算法时会另存 skipped.csv。
    # Write each list to a CSV file. Record any skipped algorithms in skipped.csv.
    tables = {"robots": robot_rows, "tasks": task_rows, "private_pair_times": pair_rows,
              "execution_log": executions, "event_log": events, "run_metrics": metrics,
              "summary": summary, "skipped": skipped}
    for name, rows in tables.items():
        if rows:
            path = output / (name + ".csv")
            with path.open("w", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)

    print("完成仿真次数 / Completed simulations:", len(metrics))
    print("结果目录 / Results folder:", output.resolve())
    print("中等异方差场景的平均实际工期（秒） / Mean actual makespan under medium heteroscedastic noise (seconds)")
    for row in summary:
        if row["scenario"] == "medium_hetero":
            print(row["algorithm"], round(row["mean_actual_makespan"], 2), row["solver"])
    if skipped:
        print("部分算法已跳过，原因见 skipped.csv。 / Some algorithms were skipped. See skipped.csv for details.")
