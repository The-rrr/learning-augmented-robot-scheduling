# Project A｜多机器人任务分配与 Makespan 优化

> 学习阶段：Deterministic Task Allocation（确定性任务分配）  
> 目标：理解五种任务分配算法，独立建立数学优化模型，并使用 Python / OR-Tools 对比结果。

## 1. 问题定义

假设所有任务在时刻 0 到达，每个任务必须且只能由一个机器人执行，每个机器人一次只能执行一个任务；机器人之间可并行执行，不考虑移动时间、任务依赖、等待时间和耗时预测误差。所有执行时间均为非负整数。

| Task | R1 | R2 |
|---|---:|---:|
| A | 2 | 3 |
| B | 3 | 9 |
| C | 4 | 8 |
| D | 8 | 2 |

### Makespan（最大完工时间）

设机器人 $j$ 的累计工作量为 $L_j$，则在上述假设下：

$$C_{\max}=\max_j L_j$$

例如 R1 执行 B、C，R2 执行 A、D：

```text
时间  0   1   2   3   4   5   6   7
R1    |-----B-----|-------C-------|
R2    |-----A-----|---D---|
                                  ↑ Makespan = 7
```

$$L_1=3+4=7,\qquad L_2=3+2=5$$

$$C_{\max}=\max(7,5)=7$$

**注意：** Makespan 不是所有机器人执行时间的总和（这里总和为 12），也不是平均工作量。它衡量整个系统何时完成所有任务。

## 2. 五种算法的决策逻辑

### 2.1 Random Assignment（随机分配）

每个任务独立、均匀地随机选择一个机器人，不考虑执行时间和当前负载。

核心代码：

```python
robot = random.choice(robots)
assignment[task] = robot
total_time[robot] += processing_time[task][robot]
```

`random.seed(42)` 固定随机数序列，便于复现实验。随机分配是无信息基准（random baseline），没有针对 makespan 优化。正式实验应使用多个随机种子并报告平均值和波动，而非仅展示一次结果。

### 2.2 Round Robin（轮询分配）

按机器人列表顺序循环分配任务，使任务数量尽可能均衡，而不保证实际工作量均衡。

```python
for i, task in enumerate(tasks):
    robot = robots[i % len(robots)]
```

| i | i % 2 | Robot | Task |
|---:|---:|---|---|
| 0 | 0 | R1 | A |
| 1 | 1 | R2 | B |
| 2 | 0 | R1 | C |
| 3 | 1 | R2 | D |

结果：R1 = 6，R2 = 11，Makespan = 11。

`enumerate()` 同时提供索引和元素；`%` 取余，使索引循环。轮询是规则基准（rule-based baseline）；当所有机器人和任务耗时完全相同时，它可以实现最优 makespan。

### 2.3 Greedy Assignment（贪心分配）

这里采用 Earliest Completion Time（ECT）规则：对当前任务，选择预计最早完成它的机器人，不回头调整此前的分配。

$$ECT_{ij}=L_j+p_{ij}$$

$$j^*=\arg\min_j(L_j+p_{ij})$$

其中 $p_{ij}$ 是机器人 $j$ 执行任务 $i$ 的耗时；$\arg\min$ 返回使表达式最小的机器人，而非最小的时间值。

| 当前任务 | R1 的 ECT | R2 的 ECT | 选择 | 更新后的负载 (R1,R2) |
|---|---:|---:|---|---|
| A | 0+2=2 | 0+3=3 | R1 | (2,0) |
| B | 2+3=5 | 0+9=9 | R1 | (5,0) |
| C | 5+4=9 | 0+8=8 | R2 | (5,8) |
| D | 5+8=13 | 8+2=10 | R2 | (5,10) |

Makespan = 10。

核心代码：

```python
for task in tasks:
    best_robot = None
    best_completion_time = float("inf")

    for robot in robots:
        completion_time = total_time[robot] + processing_time[task][robot]
        if completion_time < best_completion_time:
            best_completion_time = completion_time
            best_robot = robot

    assignment[task] = best_robot
    total_time[best_robot] += processing_time[task][best_robot]
```

**容易出错的地方：** 每一个新任务都要重新初始化 `best_robot` 和 `best_completion_time`；内层循环只是比较候选机器人，必须在其结束后才正式更新负载。若 ECT 相同，这段代码选择列表中先出现的机器人。结果依赖任务输入顺序。

为什么不是全局最优？例如 A 给 R1 单独看更快（2 vs 3），但把 A 给 R2 可以释放 R1 的工作量，让 R1 执行 B、C，最终得到 makespan = 7。贪心是启发式基准（heuristic baseline），当前决策最优不代表整个分配组合最优。

### 2.4 Exhaustive Search（穷举搜索）

遍历所有合法任务分配组合，逐一计算 makespan，保存最小值对应的方案。

$n$ 个任务、$m$ 个机器人，每个任务可分配给任意机器人，则组合数为：

$$m^n$$

例如 4 个任务、2 个机器人，总共 $2^4=16$ 种组合。

```python
for combination in product(robots, repeat=len(tasks)):
    # e.g. ('R1', 'R1', 'R2', 'R1')
    assignment = dict(zip(tasks, combination))
    # Calculate makespan and compare with the best result.
```

`product()` 生成笛卡尔积，`zip()` 将任务与对应机器人配对。穷举可以保证找到全局最优解，但规模增长非常快。适合小规模实验和验证求解器。

### 2.5 Constraint Optimisation（约束优化）

不指定逐个任务的分配规则，而是建立数学模型，由求解器搜索满足所有约束且目标值最小的组合。

## 3. 数学优化模型（重点）

### 3.1 符号表

| 符号 | 含义 |
|---|---|
| $i$ | 任务索引，$i=1,\ldots,n$ |
| $j$ | 机器人索引，$j=1,\ldots,m$ |
| $n,m$ | 任务总数、机器人总数 |
| $p_{ij}$ | 已知参数：机器人 $j$ 执行任务 $i$ 的耗时 |
| $x_{ij}$ | 二元决策变量：任务 $i$ 是否分配给机器人 $j$ |
| $L_j$ | 机器人 $j$ 的累计工作量 |
| $C_{\max}$ | 最大完工时间（makespan） |

### 3.2 Decision Variables（决策变量）

$$x_{ij}=\begin{cases}1 & \text{if task }i\text{ is assigned to robot }j\\0 & \text{otherwise}\end{cases}$$

例如最优方案的决策变量矩阵：

| Task | R1 ($j=1$) | R2 ($j=2$) | 行和 |
|---|---:|---:|---:|
| A ($i=1$) | 0 | 1 | 1 |
| B ($i=2$) | 1 | 0 | 1 |
| C ($i=3$) | 1 | 0 | 1 |
| D ($i=4$) | 0 | 1 | 1 |

$x_{12}=1$ 表示 A 分给 R2；$x_{11}=0$ 表示 A 不分给 R1。$i,j$ 只是索引，真正的未知量是 $x_{ij}$，不是任务耗时。

### 3.3 Constraint 1：每个任务必须且只能分配一次

$$\boxed{\sum_{j=1}^{m}x_{ij}=1,\quad\forall i}$$

固定任务 $i$，横向遍历所有机器人 $j$。若有两台机器人：

$$x_{i1}+x_{i2}=1$$

对于 A，可以是 $0+1=1$ 或 $1+0=1$，不能是 $0+0$ 或 $1+1$。**j 可以等于 2，但等于 1 的是所有 x 的和，而不是每一个 x，也不是 j 本身。**

$\forall i$ 表示对每一个任务都必须成立，对应 Python 外层循环。

```python
for task in tasks:
    model.add(sum(x[task, robot] for robot in robots) == 1)
```

### 3.4 Constraint 2：计算每台机器人的工作量

$$\boxed{L_j=\sum_{i=1}^{n}p_{ij}x_{ij}}$$

固定机器人 $j$，纵向遍历所有任务 $i$。0/1 决策变量相当于开关，只有分配给该机器人的任务才计入负载。

$$L_1=2x_{11}+3x_{21}+4x_{31}+8x_{41}=0+3+4+0=7$$

$$L_2=3x_{12}+9x_{22}+8x_{32}+2x_{42}=3+0+0+2=5$$

### 3.5 Constraint 3：Makespan 不小于任何机器人的工作量

$$\boxed{C_{\max}\geq L_j,\quad\forall j}$$

上面的例子要求 $C_{\max}\geq7$ 且 $C_{\max}\geq5$。这个约束只规定下界；目标函数会将 $C_{\max}$ 压缩到允许的最小值 7。

### 3.6 Objective Function（目标函数）

$$\boxed{\min C_{\max}}$$

完整模型：

$$
\begin{aligned}
\min_{x,C_{\max}}\quad & C_{\max}\\
\text{subject to}\quad & \sum_{j=1}^{m}x_{ij}=1 && \forall i\\
& \sum_{i=1}^{n}p_{ij}x_{ij}\leq C_{\max} && \forall j\\
& x_{ij}\in\{0,1\} && \forall i,j\\
& C_{\max}\geq0
\end{aligned}
$$

这是混合整数线性优化形式；整数耗时下可以使用 CP-SAT。

### 3.7 为什么是全局优化？

等价地，在合法的分配集合 $X=\{x:\sum_j x_{ij}=1,\ x_{ij}\in\{0,1\}\}$ 上：

$$\boxed{\min_{x\in X}\max_j\left(\sum_{i=1}^{n}p_{ij}x_{ij}\right)}$$

从内向外读：计算每个机器人负载 → 取最大负载 → 在全部合法分配组合中最小化这个最大值。

数学模型没有要求按 A、B、C、D 顺序锁定分配，因此允许为了全局目标改变早期决策。求解器可以通过搜索、约束传播、界等技术减少需要检查的组合。例如已经有 makespan 7 的方案时，若某个固定的部分分配使一个机器人负载超过 7，且耗时非负，那么该分支不可能产生更优解。这是分支定界思想的简化解释，不是 CP-SAT 完整内部机制。

- `OPTIMAL`：求解器已经证明全局最优（相对于当前模型）。
- `FEASIBLE`：找到了可行解，但未证明最优。

## 4. OR-Tools / CP-SAT 使用教程（从数学公式到 Python）

### 4.1 OR-Tools 是什么？

OR-Tools 是 Google 的开源优化工具库，CP-SAT 是其中适合整数与布尔决策问题的求解器。对于 Project A，我们用它来求解任务分配，而不是用它预测任务耗时。

| 对象 | 职责 |
|---|---|
| `cp_model` | 提供建模和求解所需的 Python 接口 |
| `model` | 保存未知变量、约束条件与目标函数 |
| `solver` | 搜索可行解、优化目标并尝试证明最优性 |
| `status` | 告诉我们此次求解得到了什么结果 |

```mermaid
flowchart TD
    A[输入任务耗时矩阵] --> B[创建 CpModel]
    B --> C[定义决策变量 x 和 makespan]
    C --> D[添加任务分配与负载约束]
    D --> E[最小化 makespan]
    E --> F[CpSolver.solve]
    F --> G{是否找到解}
    G -->|OPTIMAL 或 FEASIBLE| H[读取变量值并计算真实负载]
    G -->|其他状态| I[检查状态与模型]
```

**关键区别：** 普通 Python 代码直接决定变量的数值，OR-Tools 中的决策变量先保持未知，直到求解器完成搜索后才可以读取其解中的数值。`model.add()` 不是立即执行一次判断，而是向模型登记一个必须满足的数学条件。

### 4.2 安装与导入（VS Code / Jupyter）

在 VS Code 的 Terminal 中运行：

```bash
python -m pip install ortools
```

在 Jupyter Notebook 中可以使用：

```python
%pip install ortools
```

若安装后无法导入，确认 VS Code 选中的 Python Interpreter 或 Jupyter Kernel 与安装使用的环境一致，必要时重启 kernel。

```python
import ortools
from ortools.sat.python import cp_model

print(ortools.__version__)
```

能够打印版本号即表示导入成功。本笔记使用 snake_case 方法名，例如 `new_bool_var()`、`add()` 和 `solve()`。

### 4.3 最小入门例子：先理解求解器如何工作

假设有两个未知整数 $a,b$，满足 $0\leq a,b\leq5$，且 $a+b\geq4$。要求最小化 $2a+3b$。

```python
from ortools.sat.python import cp_model

model = cp_model.CpModel()
a = model.new_int_var(0, 5, "a")
b = model.new_int_var(0, 5, "b")

model.add(a + b >= 4)
model.minimize(2 * a + 3 * b)

solver = cp_model.CpSolver()
status = solver.solve(model)

if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    print("a =", solver.value(a))
    print("b =", solver.value(b))
    print("Objective =", solver.objective_value)
print("Status:", solver.status_name(status))
```

理论最优结果：`a = 4, b = 0, Objective = 8`。因为 a 每增加一个单位的代价更低，只用 a 就可以满足约束。

这个例子虽然与机器人无关，但已经展示了完整的 OR-Tools 使用流程：创建模型 → 创建变量 → 添加约束 → 指定目标 → 求解 → 读取结果。

### 4.4 Project A：逐步建立任务分配模型

以下代码按照顺序执行，沿用第 1 节的 4 个任务、2 个机器人及耗时矩阵。不使用 `def`；第 4.5 节提供完整独立程序。

#### Step 1 — Create model（创建模型）

```python
from ortools.sat.python import cp_model
model = cp_model.CpModel()
```

现在 `model` 是一个空的数学模型。你还没有告诉求解器需要决定什么、允许什么、优化什么。

#### Step 2 — Decision variables（建立决策变量）

数学表达式：$x_{ij}\in\{0,1\}$。

先单独观察一个变量的创建方式（这一行只是语法演示，不需要额外加入正式模型）：

```python
# x_A_R1 = model.new_bool_var("x_A_R1")
```

它创建一个只能取 0 或 1 的未知变量。括号内的字符串是变量名称，用于识别和调试，不是给变量赋值。

正式代码使用字典保存所有任务和机器人组合：

```python
x = {}
for task in tasks:
    for robot in robots:
        x[task, robot] = model.new_bool_var(f"x_{task}_{robot}")
```

例如 `x["A", "R1"]` 等价于 `x[("A", "R1")]`，即使用 tuple（元组）作为字典键。双层循环会创建 8 个未知变量，而不是把 8 个变量都设为 0 或 1。

| Task | R1 | R2 |
|---|---|---|
| A | x_A_R1 | x_A_R2 |
| B | x_B_R1 | x_B_R2 |
| C | x_C_R1 | x_C_R2 |
| D | x_D_R1 | x_D_R2 |

不要写 `x[task, robot] = 0` 来代替 `new_bool_var()`，否则你是在提前固定一个普通 Python 数字，而不是创建未知变量。

#### Step 3 — Assignment constraint（任务分配约束）

$$\sum_{j=1}^{m}x_{ij}=1,\quad\forall i$$

先用最容易理解的写法表示任务 A 的约束（仅作示例）：

```python
# model.add(x["A", "R1"] + x["A", "R2"] == 1)
```

实际代码需要对每个任务都添加同样的条件：

```python
for task in tasks:
    variables = []
    for robot in robots:
        variables.append(x[task, robot])
    model.add(sum(variables) == 1)
```

等价简写（两种写法选一种）：

```python
for task in tasks:
    model.add(sum(x[task, robot] for robot in robots) == 1)
```

外层循环对应 $\forall i$，内层循环对应 $\sum_j$。每个任务的列表都要重新初始化。这里的 `==` 构造相等约束，`model.add()` 将其加入模型。不是在检查当前变量值是否等于 1。

也可以使用专门的布尔约束 `model.add_exactly_one(x[task, robot] for robot in robots)`，效果与这里的求和等于 1 相同。

#### Step 4 — Makespan variable（最大完工时间变量）

$$0\leq C_{\max}\leq U$$

```python
upper_bound = 0
for task in tasks:
    upper_bound += max(processing_time[task].values())

makespan = model.new_int_var(0, upper_bound, "makespan")
```

`new_int_var(lower_bound, upper_bound, name)` 创建指定范围内的整数未知量。

本例 $U=3+9+8+8=28$。因为每个任务最多被计入一次，且所有时间非负，所以任何机器人负载都不超过这个上界。它不是最优值，只是安全的搜索范围。不要随意把上界设成 5，否则可能把真实最优解也排除掉。

#### Step 5 — Workload constraints（机器人负载约束）

$$L_j=\sum_{i=1}^{n}p_{ij}x_{ij},\qquad L_j\leq C_{\max},\quad\forall j$$

对 R1，表达式就是 $2x_{A,R1}+3x_{B,R1}+4x_{C,R1}+8x_{D,R1}$。

```python
for robot in robots:
    terms = []
    for task in tasks:
        term = processing_time[task][robot] * x[task, robot]
        terms.append(term)
    workload = sum(terms)
    model.add(workload <= makespan)
```

此处 `workload` 是包含未知变量的线性表达式，不是已经计算完的数字。无需额外建立一个负载变量，因为求解器可以直接使用表达式。

与 Step 3 的区别：这里固定 robot，遍历 task；Step 3 固定 task，遍历 robot。

#### Step 6 — Objective function（目标函数）

$$\min C_{\max}$$

```python
model.minimize(makespan)
```

假设某个方案的两个机器人负载为 7、5，则约束允许 makespan 为 7 到 28 中的任意整数。最小化目标会让它取 7。求解器还会比较不同分配方案，寻找更小的目标值。

注意：`model.minimize(sum(...))` 若写成所有机器人的负载之和，就变成另一个优化问题（最小化总工作量），不再是最小化 makespan。

#### Step 7 — Solve（求解）

```python
solver = cp_model.CpSolver()
status = solver.solve(model)
print(solver.status_name(status))
```

到这一步才真正执行搜索。模型只是问题的描述；求解器负责计算。求解前不可以使用 `solver.value()` 来获取解。

#### Step 8 — Extract solution（提取结果）

```python
if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    assignment = {}
    total_time = {robot: 0 for robot in robots}

    for task in tasks:
        for robot in robots:
            if solver.value(x[task, robot]) == 1:
                assignment[task] = robot
                total_time[robot] += processing_time[task][robot]

    print("Assignment:", assignment)
    print("Workload:", total_time)
    print("Actual makespan:", max(total_time.values()))
    print("Model makespan:", solver.value(makespan))
else:
    print("No solution returned:", solver.status_name(status))
```

`solver.value(x[task, robot])` 才是读取求解结果中的 0 或 1。重新计算实际负载可以检查模型的结果；对于本模型的 `OPTIMAL` 解，两种 makespan 必须相等。对于只达到 `FEASIBLE` 的解，辅助变量 makespan 可能仍有松弛，因此建议报告从分配方案重新计算的最大负载，并单独记录求解器目标值。

### 4.5 独立可运行的 OR-Tools 程序（无 def）

只想练习优化求解器时，可直接复制下面的完整程序运行，无须运行其他四种算法。替换顶部输入即可测试不同数量的任务和机器人。

```python
from ortools.sat.python import cp_model

# 1. Input data
tasks = ["A", "B", "C", "D"]
robots = ["R1", "R2"]
processing_time = {
    "A": {"R1": 2, "R2": 3},
    "B": {"R1": 3, "R2": 9},
    "C": {"R1": 4, "R2": 8},
    "D": {"R1": 8, "R2": 2}
}

# 2. Model and decision variables
model = cp_model.CpModel()
x = {}
for task in tasks:
    for robot in robots:
        x[task, robot] = model.new_bool_var(f"x_{task}_{robot}")

# 3. Assignment constraints
for task in tasks:
    model.add(sum(x[task, robot] for robot in robots) == 1)

# 4. Makespan and workload constraints
upper_bound = sum(max(processing_time[task].values()) for task in tasks)
makespan = model.new_int_var(0, upper_bound, "makespan")
for robot in robots:
    workload = sum(processing_time[task][robot] * x[task, robot]
                   for task in tasks)
    model.add(workload <= makespan)

# 5. Objective and solver
model.minimize(makespan)
solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 10.0
status = solver.solve(model)
print("Status:", solver.status_name(status))

# 6. Read the solution
if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    assignment = {}
    total_time = {robot: 0 for robot in robots}
    for task in tasks:
        for robot in robots:
            if solver.value(x[task, robot]) == 1:
                assignment[task] = robot
                total_time[robot] += processing_time[task][robot]

    actual_makespan = max(total_time.values())
    print("Assignment:", assignment)
    print("Workload:", total_time)
    print("Actual makespan:", actual_makespan)
    print("Objective:", solver.objective_value)
    print("Best bound:", solver.best_objective_bound)
    print("Solver wall time (s):", solver.wall_time)

    # Check that every task is assigned exactly once.
    for task in tasks:
        assert sum(solver.value(x[task, robot]) for robot in robots) == 1
    assert actual_makespan <= solver.value(makespan)
    if status == cp_model.OPTIMAL:
        assert actual_makespan == solver.value(makespan)
else:
    print("No solution returned")
```

预期最优结果（运行时间依机器而异，以下不是实测 CP-SAT 输出）：

```text
Status: OPTIMAL
Assignment: {'A': 'R2', 'B': 'R1', 'C': 'R1', 'D': 'R2'}
Workload: {'R1': 7, 'R2': 5}
Actual makespan: 7
Objective: 7.0
Best bound: 7.0
```

### 4.6 数学公式与 OR-Tools 代码速查表

| 数学含义 | Python / CP-SAT |
|---|---|
| 创建优化模型 | `cp_model.CpModel()` |
| $x_{ij}\in\{0,1\}$ | `model.new_bool_var(name)` |
| 有界整数变量 | `model.new_int_var(lb, ub, name)` |
| $\sum_j x_{ij}=1$ | `model.add(sum(...) == 1)` |
| $L_j=\sum_i p_{ij}x_{ij}$ | `workload = sum(...)` |
| $L_j\leq C_{\max}$ | `model.add(workload <= makespan)` |
| $\min C_{\max}$ | `model.minimize(makespan)` |
| 求解 | `solver.solve(model)` |
| 获取变量的值 | `solver.value(x[task, robot])` |
| 获取状态名称 | `solver.status_name(status)` |
| 当前解目标值 | `solver.objective_value` |
| 最优目标值的下界（最小化问题） | `solver.best_objective_bound` |
| 求解时间 | `solver.wall_time` |

### 4.7 如何判断求解结果是否可靠？

| Status | 含义 | 在实验中如何处理 |
|---|---|---|
| `OPTIMAL` | 已证明最优（本模型默认精确停止条件下） | 可作为全局最优基准 |
| `FEASIBLE` | 有可行解，未证明最优 | 报告目标值、下界和 gap，不称作精确最优 |
| `INFEASIBLE` | 已证明不存在满足所有约束的解 | 检查约束是否冲突 |
| `MODEL_INVALID` | 模型未通过合法性检查 | 检查变量、系数、范围等 |
| `UNKNOWN` | 停止时未得到可行解或不可行证明 | 不读取解，检查时间限制及模型 |

在后续批量实验中，建议明确设置求解时间上限，例如：

```python
solver.parameters.max_time_in_seconds = 10.0
```

必须在 `solver.solve(model)` 之前设置。10 秒只是教学示例，正式比较需要记录并统一实验预算。对最小化问题，可行解的目标值提供上界，求解器给出的 best bound 提供下界。

例如得到目标值 100，best bound 为 80，则真实最优目标值位于 $[80,100]$。若两者均为 7，就证明目标值不能再降低（不设置提前接受非零 gap 的停止条件）。

一个可用于报告的相对 gap 定义是：

$$\mathrm{gap}=\frac{z_{\mathrm{feasible}}-z_{\mathrm{bound}}}{\max(1,|z_{\mathrm{feasible}}|)}\times100\%$$

```python
if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    objective = solver.objective_value
    bound = solver.best_objective_bound
    gap = max(0, objective - bound) / max(1, abs(objective)) * 100
    print("Relative gap (%):", gap)
```

上例 gap = 20%。这是本笔记选用的报告口径，并不等同于所有论文或求解器的 gap 定义。正式研究须写明分母定义。`solver.wall_time` 测量求解器的耗时，不包含前面 Python 建模的全部耗时；与 Greedy 等算法公平比较端到端耗时时，应使用统一的 `time.perf_counter()` 测量范围。

### 4.8 怎样修改模型以适应新的任务要求？

以下都是对第 4.5 节模型的独立扩展示例，在调用 `solver.solve(model)` 前添加或替换。不要把它们理解成当前实验已经具有的功能。

**例 1：机器人 R2 无法执行任务 B。**

$$x_{B,R2}=0$$

```python
model.add(x["B", "R2"] == 0)
```

更一般的做法是用 eligibility 数据记录能力限制，并对不具备能力的任务-机器人组合添加变量等于零的约束。

**例 2：R1 最多只能执行两个任务。**

$$\sum_i x_{i,R1}\leq2$$

```python
model.add(sum(x[task, "R1"] for task in tasks) <= 2)
```

**例 3：任务耗时包含小数。**

CP-SAT 的线性约束要求整数系数。若耗时为 2.5、3.7 分钟，可先转换成十分之一分钟的整数单位 25、37。实际项目中应在创建模型前统一转换整个输入矩阵，例如：

```python
scale = 10
scaled_time = {}
for task in tasks:
    scaled_time[task] = {}
    for robot in robots:
        scaled_time[task][robot] = int(round(processing_time[task][robot] * scale))
```

用 `scaled_time` 替换建模和负载计算中的 `processing_time`，输出结果再除以 `scale`。若数据不能精确表示到该单位，四舍五入会引入近似误差，应根据所需精度选尺度，且注意不要使整数范围过大。

**例 4：任务有开始时间、前后依赖或移动时间。**

此时仅有总负载约束可能不够。未来需要学习 `new_interval_var()` / `new_optional_interval_var()`、`add_no_overlap()`、开始与结束时间变量等。当前模型只处理静态任务分配，不是带时间窗口和任务依赖的完整调度模型。

### 4.9 常见错误与调试

| 现象 | 可能原因与解决方法 |
|---|---|
| `ModuleNotFoundError` | 当前 Python 环境未安装 OR-Tools；检查 Interpreter / Kernel |
| `KeyError: ('A', 'R1')` | 没创建对应决策变量，或字典键形式不一致 |
| 添加负载约束时报类型错误 | 耗时可能是 float；先转换到整数时间单位 |
| `INFEASIBLE` | 检查 makespan 上界是否过小、是否限制过多、是否有任务没有可用机器人 |
| `MODEL_INVALID` | 可先运行 `print(model.validate())` 查看验证信息 |
| 想读取变量却没有有效解 | 先检查 `status` 是否为 OPTIMAL 或 FEASIBLE |
| 结果看起来不是最优 | 检查 status、best bound、约束及目标函数是否正确 |
| 求解结果与穷举不一致 | 确认输入、约束、目标相同；先比较小规模实例，并区分 FEASIBLE 与 OPTIMAL |

### 4.10 自测与下一阶段的使用方式

- [ ] 不看答案写出 `CpModel()` → 变量 → 约束 → 目标 → `CpSolver()` → 读取结果的完整流程。
- [ ] 能解释普通 Python 变量和 OR-Tools 决策变量的区别。
- [ ] 能将 `sum(...)` 展开为普通双层循环，并说明每次循环固定哪个索引。
- [ ] 用本例验证最优 makespan = 7，并与 Exhaustive Search 对比。
- [ ] 把 Task B 禁止分配给 R1，预测新的最优值，再用求解器验证。（理论最优值：11。）
- [ ] 能解释 OPTIMAL、FEASIBLE、best bound 与 gap，并设置求解时间上限。

后续 Project A 做 Benchmarking 时，应记录每次 CP-SAT 的目标值、实际 makespan、状态、下界及耗时。进入 ML Prediction 后，预测耗时将作为模型输入，而最终性能应使用真实耗时评估；进入 Robust Optimisation 后，再修改约束或目标处理不确定性。

**官方参考资料（新增教程依据）：** [CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver) · [Solving an Optimization Problem](https://developers.google.com/optimization/cp/cp_example) · [Assignment with Task Sizes](https://developers.google.com/optimization/assignment/assignment_cp) · [Setting solver limits](https://developers.google.com/optimization/cp/cp_tasks)。以上 Project A 模型、示例及 gap 口径为本笔记结合项目场景所作的教学扩展；并非官方示例原文。

## 5. 完整可复制程序（无 def）

先在终端安装 `python -m pip install ortools`。下面的代码只需要修改开头的输入数据。穷举超过 100 万种组合时自动跳过（教学用保护阈值，可自行调整）。

```python
import random
from itertools import product
from ortools.sat.python import cp_model

# 0. Input data
# Replace this section with your own non-negative integer durations.
tasks = ["A", "B", "C", "D"]
robots = ["R1", "R2"]
processing_time = {
    "A": {"R1": 2, "R2": 3},
    "B": {"R1": 3, "R2": 9},
    "C": {"R1": 4, "R2": 8},
    "D": {"R1": 8, "R2": 2}
}
random.seed(42)
results = {}

# 1. Random Assignment
assignment = {}
total_time = {}
for robot in robots:
    total_time[robot] = 0
for task in tasks:
    robot = random.choice(robots)
    assignment[task] = robot
    total_time[robot] += processing_time[task][robot]
makespan = max(total_time.values())
results["Random"] = makespan
print("\n===== Random =====")
print("Assignment:", assignment)
print("Workload:", total_time)
print("Makespan:", makespan)

# 2. Round Robin
assignment = {}
total_time = {}
for robot in robots:
    total_time[robot] = 0
for i, task in enumerate(tasks):
    robot = robots[i % len(robots)]
    assignment[task] = robot
    total_time[robot] += processing_time[task][robot]
makespan = max(total_time.values())
results["Round Robin"] = makespan
print("\n===== Round Robin =====")
print("Assignment:", assignment)
print("Workload:", total_time)
print("Makespan:", makespan)

# 3. Greedy Assignment (Earliest Completion Time)
assignment = {}
total_time = {}
for robot in robots:
    total_time[robot] = 0
for task in tasks:
    best_robot = None
    best_completion_time = float("inf")
    for robot in robots:
        completion_time = total_time[robot] + processing_time[task][robot]
        if completion_time < best_completion_time:
            best_completion_time = completion_time
            best_robot = robot
    assignment[task] = best_robot
    total_time[best_robot] += processing_time[task][best_robot]
makespan = max(total_time.values())
results["Greedy"] = makespan
print("\n===== Greedy =====")
print("Assignment:", assignment)
print("Workload:", total_time)
print("Makespan:", makespan)

# 4. Exhaustive Search (small instances only)
combination_count = len(robots) ** len(tasks)
print("\n===== Exhaustive Search =====")
if combination_count <= 1_000_000:
    best_makespan = float("inf")
    best_assignment = None
    best_total_time = None
    for combination in product(robots, repeat=len(tasks)):
        assignment = {}
        total_time = {}
        for robot in robots:
            total_time[robot] = 0
        for i, task in enumerate(tasks):
            robot = combination[i]
            assignment[task] = robot
            total_time[robot] += processing_time[task][robot]
        makespan = max(total_time.values())
        if makespan < best_makespan:
            best_makespan = makespan
            best_assignment = assignment.copy()
            best_total_time = total_time.copy()
    results["Exhaustive Search"] = best_makespan
    print("Assignment:", best_assignment)
    print("Workload:", best_total_time)
    print("Makespan:", best_makespan)
else:
    print("Skipped:", combination_count, "combinations")

# 5. Constraint Optimisation (CP-SAT)
model = cp_model.CpModel()
x = {}
for task in tasks:
    for robot in robots:
        x[task, robot] = model.new_bool_var(f"x_{task}_{robot}")

# Every task is assigned to exactly one robot.
for task in tasks:
    model.add(sum(x[task, robot] for robot in robots) == 1)

# Makespan variable and safe upper bound.
upper_bound = 0
for task in tasks:
    upper_bound += max(processing_time[task].values())
makespan = model.new_int_var(0, upper_bound, "makespan")

# Every robot's workload must not exceed makespan.
for robot in robots:
    workload = sum(processing_time[task][robot] * x[task, robot]
                   for task in tasks)
    model.add(workload <= makespan)

model.minimize(makespan)
solver = cp_model.CpSolver()
status = solver.solve(model)
print("\n===== Constraint Optimisation =====")
print("Status:", solver.status_name(status))
if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    assignment = {}
    total_time = {}
    for robot in robots:
        total_time[robot] = 0
    for task in tasks:
        for robot in robots:
            if solver.value(x[task, robot]) == 1:
                assignment[task] = robot
                total_time[robot] += processing_time[task][robot]
    final_makespan = max(total_time.values())
    results["Constraint Optimisation"] = final_makespan
    print("Assignment:", assignment)
    print("Workload:", total_time)
    print("Makespan:", final_makespan)
    print("Best bound:", solver.best_objective_bound)
else:
    print("No solution returned")

# 6. Comparison
print("\n===== Algorithm Comparison =====")
for algorithm, value in results.items():
    print(f"{algorithm}: {value}")
```

## 6. 实验结果与性能比较

| 算法 | R1 任务 | R2 任务 | R1 负载 | R2 负载 | Makespan |
|---|---|---|---:|---:|---:|
| Random (seed=42) | A,B,D | C | 13 | 8 | 13 |
| Round Robin | A,C | B,D | 6 | 11 | 11 |
| Greedy (ECT) | A,B | C,D | 5 | 10 | 10 |
| Exhaustive Search | B,C | A,D | 7 | 5 | **7** |
| Constraint Optimisation（理论最优） | B,C | A,D | 7 | 5 | **7** |

```text
Random          █████████████  13
Round Robin     ███████████    11
Greedy          ██████████     10
Exhaustive      ███████         7
Optimisation    ███████         7
```

本例优化相对贪心降低 $(10-7)/10=30\%$。这只是单个教学案例，不能据此断定所有实例都有相同的性能排序或改进幅度。

| 算法 | 考虑耗时 | 考虑负载 | 全局最优保证 | 时间复杂度（含负载计算） | 研究定位 |
|---|---|---|---|---|---|
| Random | 否 | 否 | 否 | $O(n+m)$ | 无信息基准 |
| Round Robin | 否 | 否 | 否 | $O(n+m)$ | 规则基准 |
| Greedy ECT | 是 | 是 | 否 | $O(nm)$ | 启发式基准 |
| Exhaustive | 是 | 是 | 是 | $O((n+m)m^n)$ | 小规模正确性验证 |
| CP-SAT | 是 | 是 | OPTIMAL 时是 | 最坏情况可能呈指数增长 | 精确优化基准 |

随机和轮询在计算最终 makespan 时仍然使用耗时，但不使用它做分配决策。

## 7. Python 语法与常见错误

| 语法 | 用途 |
|---|---|
| `assignment[task] = robot` | 保存任务分配结果 |
| `total_time[robot] += ...` | 累积机器人负载 |
| `max(total_time.values())` | 获取最大负载 |
| `float("inf")` | 初始化待比较的最小值为正无穷 |
| `dict.copy()` | 保存当前最优方案的字典副本 |
| `random.choice()` | 随机选择一个机器人 |
| `enumerate()` | 获取索引和任务 |
| `%` | 实现轮询索引 |
| `product()` | 生成所有可能组合 |
| `sum(...)` / $\sum$ | 对一系列元素求和 |

常见错误：忘记为每个算法重新初始化字典；在贪心内层循环中提前累加负载；将每个 $x_{ij}$ 都设为 1；把全部负载的和作为 makespan；将 `FEASIBLE` 当成 `OPTIMAL`；在大规模实例上直接运行穷举。上述代码适用于所有机器人均能执行所有任务、任务与机器人名称唯一且机器人列表非空的情况，CP-SAT 输入需为整数耗时。

## 8. 在 Project A 中的位置

```mermaid
flowchart TD
    A[已知执行时间矩阵] --> B[确定性任务分配]
    B --> C[Random / Round Robin / Greedy / CP-SAT]
    C --> D[基准结果与实验验证]
    D --> E[ML 预测执行时间]
    E --> F[Predict-then-Optimise]
    F --> G[引入预测误差和不确定性]
    G --> H[Robust Optimisation]
    H --> I[评估 Makespan / Tail Completion / Decision Regret]
```

本节用固定耗时比较五种方法。[第三步仿真](../03-virtual-factory-simulation/README.md)在分配任务后抽取实际耗时，观察工期怎样变化。后续研究会用执行日志训练耗时预测模型，再检验预测误差如何影响调度决策。

## 9. 自测清单

- [ ] 能解释 makespan 为什么取最大工作量，而不是总和。
- [ ] 能独立实现 Random、Round Robin 和 ECT Greedy。
- [ ] 能解释贪心为什么依赖任务顺序、为什么不保证全局最优。
- [ ] 能区分 $p_{ij}$ 与 $x_{ij}$，以及对 $i$、$j$ 求和的区别。
- [ ] 能不看答案写出决策变量、两类核心约束和目标函数。
- [ ] 能使用 OR-Tools 建模、求解、提取结果，区分 OPTIMAL 与 FEASIBLE。
- [ ] 能用穷举验证小规模实例，避免大规模穷举。

> **复现结果**　使用 Python 3.14.5 和 OR-Tools 9.15.6755 运行本笔记的五种算法完整示例，随机、轮询、贪心、穷举和 CP-SAT 的总工期依次为 13、11、10、7 和 7。CP-SAT 返回 `OPTIMAL`，最优界为 7。这里的穷举上限为 100 万种组合，第三步程序默认上限为 10 万种。两者都是实验设置。
