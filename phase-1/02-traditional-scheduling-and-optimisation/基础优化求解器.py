task_times = {
    "A": {"R1": 30, "R2": 45},
    "D": {"R1": 50, "R2": 75},
}

best_makespan = float("inf")  # 初始设为无穷大，让第一组方案能更新它
best_assignment = {}

for robot_for_A in ["R1", "R2"]:
    for robot_for_D in ["R1", "R2"]:
        # 每个方案重新计算，不能把上一组的时间累加进来
        total_time = {"R1": 20, "R2": 60}
        total_time[robot_for_A] += task_times["A"][robot_for_A]
        total_time[robot_for_D] += task_times["D"][robot_for_D]
        makespan = max(total_time.values())
        print(robot_for_A, robot_for_D, makespan)

        if makespan < best_makespan:
            best_makespan = makespan
            best_assignment = {
                "A": robot_for_A, "B": "R1",
                "C": "R2", "D": robot_for_D,
            }

print("Best assignment:", best_assignment)
print("Best makespan:", best_makespan, "seconds")