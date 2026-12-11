# 机器人数据：速度单位为米/秒，capabilities 是能做的任务类型。
# available 先保留，这一版还没有用它筛选机器人。
robots = {
    "R1": {
        "speed": 1.2,
        "capabilities": ["transport", "pallet"],
        "available": True,
    },
    "R2": {
        "speed": 0.8,
        "capabilities": ["transport", "heavy_transport"],
        "available": True,
    },
}

# 任务数据：distance 是单程距离（米），workload 是要搬的件数。
task_info = {
    "A": {"distance": 36, "type": "transport", "workload": 3},  # 原料送到分拣台
    "B": {"distance": 24, "type": "pallet", "workload": 2},  # 空托盘送回仓库
    "C": {"distance": 48, "type": "heavy_transport", "workload": 1},  # 重型零件送到装配台
    "D": {"distance": 60, "type": "transport", "workload": 4},  # 成品送到出货区
}

# 记录每台机器人能做的所有任务编号。
robot_cando_list = {}
for robot in robots:
    robot_cando_list[robot] = []

for robot in robots:
    capability_list = robots[robot]["capabilities"]
    for capability in capability_list:
        for task in task_info:
            type_of_work = task_info[task]["type"]
            if capability == type_of_work:
                robot_cando_list[robot].append(task)
                # 这里不能 break：同一种能力可能匹配多个任务，比如 A 和 D。

print("what can they do:", robot_cando_list)

# 取交集，找出两台机器人都能做的任务。
set_R1 = set(robot_cando_list["R1"])
set_R2 = set(robot_cando_list["R2"])
both_can_do_list = list(set_R1 & set_R2)

# 对每个共同任务，记录两台机器人各自的耗时。
# robot_time_list["A"]["R1"] 就是 R1 做 A 所需的秒数。
robot_time_list = {}
for task in both_can_do_list:
    robot_time_list[task] = {}

for task in both_can_do_list:
    distance = task_info[task]["distance"]
    for robot in robots:
        time_of_task = distance / robots[robot]["speed"]
        robot_time_list[task][robot] = time_of_task

# assignment 累计每台机器人的耗时（秒），loads 累计件数。
assignment = {}
for robot in robots:
    assignment[robot] = 0
loads = {}
for robot in robots:
    loads[robot] = 0

print("Both they can do:", both_can_do_list)

# 两台都能做的任务：只比较当前任务的耗时，交给最快的那台。
for task in both_can_do_list:
    minimum_time = min(robot_time_list[task].values())
    for robot in robot_time_list[task]:
        if minimum_time == robot_time_list[task][robot]:
            print(f"we choose {robot} to handle the {task} task.")
            loads[robot] += task_info[task]["workload"]
            assignment[robot] += minimum_time
            break  # 找到一台就停；即使耗时相同，也不会重复分配。
        else:
            continue

# 从各自的候选任务中减去共同任务，剩下的直接交给这台机器人。
for robot in robots:
    only_this_do = set(robot_cando_list[robot]) - set(both_can_do_list)
    for task in only_this_do:
        time = task_info[task]["distance"] / robots[robot]["speed"]
        loads[robot] += task_info[task]["workload"]
        assignment[robot] += time

print("Workload (items):", loads)
print("Robot time (seconds):", assignment)
# 两台机器人并行工作，所以等累计耗时较长的那台做完就结束。
print("Makespan (seconds):", max(assignment.values()))