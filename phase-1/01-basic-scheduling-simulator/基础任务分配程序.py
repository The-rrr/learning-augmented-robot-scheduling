task_times = {
    "A": {"R1": 3, "R2": 5},
    "B": {"R1": 4, "R2": 6},
    "C": {"R1": 5, "R2": 7},
    "D": {"R1": 6, "R2": 7},
}

assignment = {"R1": [], "R2": []}
loads = {}
loads["R1"] = 0
loads["R2"] = 0
for tasks in task_times:
    time_of_robots = task_times[tasks]
    R_1_time = time_of_robots["R1"]
    R_2_time = time_of_robots["R2"]
    if R_1_time < R_2_time:
        print(f"{tasks} task we choose R1")
        loads["R1"] += R_1_time
        assignment["R1"].append(tasks)
    else:
        print(f"{tasks} task we choose R2")
        loads["R2"] += R_2_time
        assignment["R2"].append(tasks)

print(f"the loads of R1 is {loads["R1"]}")
print(f"the loads of R2 is {loads["R2"]}")
print(f"the makespan of the system is {max(loads.values())}")