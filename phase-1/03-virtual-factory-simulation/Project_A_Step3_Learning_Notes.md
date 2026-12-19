---
title: "Project A · Step 3 | 随机多机器人任务执行仿真学习笔记"
tags: [ProjectA, Python, Robotics, Simulation, OperationsResearch]
---

# Project A · Step 3：随机多机器人任务执行仿真

> **学习目标：** 从已经会写任务分配算法，进阶到能够独立构建一个可复现、可验证、可以比较不同调度算法的实验环境。
>
> **当前程序**　打开[第三步完整程序](Project_A_Step3_%E7%AC%AC%E4%B8%89%E6%AD%A5%E5%AE%8C%E6%95%B4%E7%A8%8B%E5%BA%8F.py)，按[运行指南](README.md)完成自检和实验。第 10 节提供可直接运行的命令。
>
> **版本说明**　笔记中的函数名、概率模型和实验设置沿用早期模块版 `simulation_model.py`。仓库提供的是按 3.1–3.10 顺序执行的单文件版。两版的代码结构有差异，时间单位均为秒。

## 0. 先理解：这一步与第二步有什么区别？

第二步回答的是：**任务应该分给谁？** 第三步回答的是：**按照这个分配方案执行，实际会发生什么？**

假设 R1 被分配 A、C，R2 被分配 B、D。调度器使用预计耗时计算方案；环境则根据真实（此处为随机模拟的）耗时推进时间、记录状态和结果。最终才能比较方案在不确定环境下的表现。

```mermaid
flowchart TD
    R[机器人生成器] --> M[预计执行时间矩阵]
    T[任务生成器] --> M
    M --> S[调度器：只看可观测信息]
    M --> U[随机耗时模型：环境私有]
    S --> A[任务分配与队列]
    A --> E[离散事件仿真器]
    U --> E
    E --> L[任务执行与事件日志]
    L --> V[指标计算与甘特图]
    V --> X[重复实验与统计比较]
```

| 模块 | 输入 | 输出 | 对应 Model 函数 |
|---|---|---|---|
| Robot generator | 机器人数量、随机数生成器 | `robots` | `generate_robots()` |
| Task generator | 任务数量、随机数生成器 | `tasks` | `generate_tasks()` |
| Nominal duration | 机器人、任务 | `expected` | `expected_times()` |
| Stochastic duration | 预计时间、波动参数、随机数 | `sd`, `actual` | `duration_parameters()`, `sample_actual_times()` |
| Scheduler | 机器人、任务、预计时间 | `assignment`, 求解状态 | `schedule()` |
| DES engine | 任务队列、预计和实际耗时 | `execution_log`, `event_log` | `simulate()` |
| Evaluation | 执行记录 | 性能指标、CSV、图 | `evaluate()`, `write_csv()`, `plot_gantt()` |
| Experiment runner | 数量、重复次数、种子 | 多轮结果、汇总 | `run_experiments()`, `aggregate()`, `self_test()` |

**优先级：** ★★★ 为本步重点新知识（随机变量、离散事件仿真、重复实验）；★★ 为必须会使用的编程与建模知识；★ 为辅助知识。

---

## 1. Python 模块化编程（Modular Programming）★★

### 1.1 为什么这一步开始需要 `def`？

之前五个算法可以分别写成从头到尾执行的脚本。但仿真需要同一套生成器、执行引擎、指标系统反复运行。函数将一段逻辑封装为「输入 → 处理 → 输出」，使不同算法能够接入相同的环境。

```python
# 一个独立可运行的小例子
def calculate_time(distance, speed, workload, rate):
    travel = distance / speed
    processing = workload / rate
    return travel + processing

result = calculate_time(36, 1.2, 3, 0.8)
print(result)  # 33.75
```

| 语法 | 作用 |
|---|---|
| `def calculate_time(...):` | 定义函数，定义时不执行函数体 |
| `distance, speed, ...` | 形参（parameter），接收输入 |
| `calculate_time(36, ...)` | 调用函数并传入实参（argument） |
| `return` | 将结果返回调用位置，并结束该次调用 |
| `print` | 显示内容，不等于返回数据 |

### 1.2 函数可以返回多个对象

```python
def example_schedule():
    assignment = {"R1": ["A"], "R2": ["B"]}
    status = "heuristic"
    return assignment, status

plan, solver = example_schedule()
print(plan, solver)
```

这就是 Model 中 `assignment, solver = schedule(...)` 的语法。Python 实际返回一个元组，再由左边两个变量解包（unpacking）。

### 1.3 局部变量、字典修改与独立状态

```python
robots = {"R1": {"speed": 1.2}}

def add_speed(data):
    data["R1"]["speed"] += 0.1

add_speed(robots)
print(robots)  # speed 已被修改
```

字典是可变对象（mutable object），函数内部修改传入字典的内容，外部也会看到。`copy()` 只进行浅复制，嵌套字典、列表仍可能共享；需要完全独立时可用 `copy.deepcopy()`，或者像 Model 一样将运行状态单独初始化。

**项目应用：** `robots` 保存不变的物理参数；`simulate()` 每次重新建立 `state` 与 `task_state`，不直接改变任务分配列表。这样 Random 跑完以后，Greedy 不会继承上一次的机器人状态。

### 1.4 其他新语法速查

| 写法 | 含义 | 项目用途 |
|---|---|---|
| `for key, value in data.items():` | 同时遍历键和值 | 读取机器人属性 |
| `for i, value in enumerate(items):` | 同时获得索引和值 | 机器人在甘特图的 y 坐标 |
| `zip(a, b)` | 将两组数据按位置配对 | 穷举时配对机器人和任务 |
| `{r: [] for r in robots}` | 字典推导式，每个键新建一个列表 | 初始化队列 |
| `any(condition for x in items)` | 至少有一个为真 | 检查能力是否覆盖 |
| `all(condition for x in items)` | 全部为真 | 检查任务是否完成 |
| `min(items, key=lambda x: ...)` | 按指定标准选出最小的元素 | 选择最快的机器人 |
| `raise ValueError(...)` | 主动拒绝无效输入 | 任务未分配或能力不匹配 |
| `assert condition` | 在正常测试运行中验证不变量 | 检查日志与状态 |

注意：`dict.fromkeys(robots, [])` 会让多个键共享同一个列表，不适合初始化各机器人独立队列。数值初始化如 `dict.fromkeys(robots, 0.0)` 则没这个问题。

**动手任务：** 把第二步的一个调度脚本改成函数，要求输入 `robots, tasks, expected`，返回任务队列字典，而不是只打印 makespan。

---

## 2. 异构机器人、任务与随机场景生成 ★★

### 2.1 Heterogeneous robots（异构机器人）

不同机器人拥有不同速度、处理效率、能力和可靠性。Model 中物理属性与执行状态是分开的。

| 字段 | 含义 | Model 取值 |
|---|---|---|
| `speed` | 移动速度（m/s） | 0.6–1.6 |
| `processing_rate` | 工作量/秒 | 0.5–2.0 |
| `capabilities` | 可执行的任务类型 | 三种类型中随机选择 1–3 种 |
| `variability` | 控制异方差程度的无量纲系数 | 0.6–1.4 |

任务字段：`type`、`distance`（10–100 m）、`workload`（1–10 工作单位）、`release_time`（当前为 0）；`deadline` 在预计时间矩阵建立后设置。

这些范围是合成实验参数，并不代表某款真实机器人。

### 2.2 `random` 库：如何随机生成数据？

| 函数 | 功能 |
|---|---|
| `rng.uniform(a, b)` | 均匀随机浮点数 |
| `rng.randint(a, b)` | 随机整数，包含两端 |
| `rng.choice(items)` | 随机选一个元素 |
| `rng.sample(items, k)` | 无放回选 k 个元素（不重复） |
| `rng.gauss(mu, sigma)` | 从正态分布采样 |
| `random.Random(seed)` | 建立独立的伪随机数生成器 |

```python
import random
rng = random.Random(42)
TASK_TYPES = ("transport", "pallet", "heavy_transport")
robots = {}

for i in range(3):
    robots[f"R{i+1}"] = {
        "speed": round(rng.uniform(0.6, 1.6), 2),
        "processing_rate": round(rng.uniform(0.5, 2.0), 2),
        "capabilities": rng.sample(TASK_TYPES, rng.randint(1, 3)),
        "variability": round(rng.uniform(0.6, 1.4), 2)
    }

# 修补能力覆盖：每一种任务至少有一个可执行机器人
for kind in TASK_TYPES:
    if not any(kind in r["capabilities"] for r in robots.values()):
        rng.choice(list(robots.values()))["capabilities"].append(kind)

for rid, robot in robots.items():
    print(rid, robot)
```

为什么要补全能力？如果生成了 `heavy_transport` 任务，但所有机器人都不具备这个能力，任务分配问题就没有可行解。这里的修补策略使第一版专注于可行场景；未来研究不可行任务时，可以另外设计场景。

### 2.3 自动生成任务

```python
import random
rng = random.Random(42)
types = ("transport", "pallet", "heavy_transport")
tasks = {}

for i in range(5):
    tasks[f"T{i+1}"] = {
        "type": rng.choice(types),
        "distance": rng.randint(10, 100),
        "workload": rng.randint(1, 10),
        "release_time": 0
    }
print(tasks)
```

随机选择类型并不保证每一批任务恰好具有相同数量的各类型。未来若要研究类型比例的影响，可以另设固定配额或指定采样权重。

### 2.4 随机种子（Random seed）与可复现性

伪随机数由算法生成。相同种子、相同随机调用顺序和实现条件下，可以重建同样的随机序列。

```python
import random
r1 = random.Random(42)
r2 = random.Random(42)
print([r1.randint(1, 10) for _ in range(5)])
print([r2.randint(1, 10) for _ in range(5)])
# 两组都是 [2, 1, 5, 4, 4]
```

不要在每次生成机器人或每次采样之前重新设为同一个种子，否则很可能得到重复参数。Model 将场景、物理噪声、随机调度器分成三个独立的随机流，第 8 章详细讲解。

**动手任务：** 写出 `generate_robots(n, rng)` 和 `generate_tasks(n, rng)`；用 1 个机器人生成器测试是否覆盖三类任务，再用 10 个机器人测试是否有不同属性。

---

## 3. 预计执行时间矩阵（Expected Duration Matrix）★★

### 3.1 从物理假设推导模型

任务 $j$ 的运输距离为 $d_j$、工作量为 $w_j$；机器人 $i$ 的速度为 $v_i$、处理效率为 $r_i$。定义预计耗时：

$$
\mu_{ij}=\frac{d_j}{v_i}+\frac{w_j}{r_i}
$$

第一项是运输时间，第二项是处理时间；两项单位均为秒。比如距离 36 m、速度 1.2 m/s、工作量 3、处理效率 0.8 单位/s：$30+3.75=33.75$ s。

这是当前模型的假设：运输和处理串行，任务间不考虑额外空驶，没有路径冲突和任务依赖。不是所有现实机器人的通用耗时公式。

### 3.2 用元组作为字典的键（Tuple key）

你之前经常使用 `loads[robot]`；现在耗时同时依赖机器人与任务，因此使用二元组作为键。

```python
expected = {
    ("R1", "T1"): 33.75,
    ("R2", "T1"): 48.0,
    ("R1", "T2"): 25.0
}
print(expected["R1", "T1"])  # 33.75
print(("R2", "T2") in expected)  # False
```

元组是不可变的；这里由字符串构成，因此可作为字典键。`expected[r, t]` 与 `expected[(r, t)]` 等价。不兼容的组合不进入矩阵，而不是用 0 表示，否则优化器会把它误认为零耗时的最佳选择。

### 3.3 双重循环：构建全部可行组合

```python
robots = {
    "R1": {"speed": 1.2, "processing_rate": 0.8,
           "capabilities": ["transport", "pallet"]},
    "R2": {"speed": 0.8, "processing_rate": 1.5,
           "capabilities": ["transport", "heavy_transport"]}
}
tasks = {
    "T1": {"type": "transport", "distance": 36, "workload": 3},
    "T2": {"type": "pallet", "distance": 24, "workload": 2}
}
expected = {}
for tid, task in tasks.items():
    for rid, robot in robots.items():
        if task["type"] in robot["capabilities"]:
            expected[rid, tid] = (task["distance"] / robot["speed"]
                                  + task["workload"] / robot["processing_rate"])
print(expected)
# R1,T1: 33.75; R2,T1: 47.0; R1,T2: 22.5
```

| 机器人 / 任务 | T1 | T2 |
|---|---:|---:|
| R1 | 33.75 | 22.5 |
| R2 | 47.0 | 不可行 |

### 3.4 Deadline 如何生成？

Model 的 `set_deadlines()` 先计算每个任务最快的预计耗时 $p_j=\min_i\mu_{ij}$（仅对可行机器人），再构造一个 makespan 下界：

$$
LB=\max\left(\max_j p_j,\frac{\sum_j p_j}{m}\right)
$$

其中 $m$ 为机器人数量。第一个下界表示至少要完成最难的那个任务；第二个表示即使每个任务都用最快机器人完成，平均工作量也不能低于该值。模型使用：

$$
D_j=1.2LB+0.5p_j
$$

这是为了比较延误率而设定的合成期限，不是真实服务协议（SLA），也不是调度器保证满足的硬约束。它独立于具体调度算法；不能给表现较差的算法单独放宽 deadline。

**动手任务：** 将矩阵封装成 `expected_times(robots, tasks)`，然后验证一个不可行组合是否真的不存在、每个任务是否至少有一项可行耗时。

---

## 4. 随机执行时间与概率模型（Stochastic Modelling）★★★

> 本章是第三步与第四步机器学习/鲁棒优化的关键连接。先理解均值、标准差与随机采样，再理解 Model 使用的对数正态分布。

### 4.1 随机变量、均值、方差、标准差

设同一机器人执行同一任务的实际耗时为随机变量 $T$。在很多次相同条件下的重复执行中，可能观测到 92、110、103、95 秒等不同结果。

$$
\mathbb E[T]=\mu,\quad \mathrm{Var}(T)=\mathbb E[(T-\mu)^2],\quad s=\sqrt{\mathrm{Var}(T)}
$$

| 概念 | English | 直觉 |
|---|---|---|
| 均值 | Mean / expectation | 大量重复试验的平均耗时 |
| 方差 | Variance | 围绕均值波动的平方尺度（s²） |
| 标准差 | Standard deviation | 波动的时间尺度（秒） |
| 变异系数 | Coefficient of variation (CV) | $s/\mu$，相对波动程度 |

如果均值 100 s、标准差 15 s，不代表每次一定落在 85–115 s，也不代表每次误差就是 15%。实际执行时间是每次随机抽样得到的。

### 4.2 正态分布（Normal distribution）

$$
Z\sim\mathcal N(0,1),\qquad T=\mu+sZ
$$

这是最容易理解的加性噪声模型。`rng.gauss(0, 1)` 返回均值为 0、标准差为 1 的正态随机样本，而不是方差参数。

```python
import random
rng = random.Random(42)
mu, s = 100, 15
for _ in range(5):
    z = rng.gauss(0, 1)
    print(round(mu + s*z, 2))
```

但正态分布没有下界，可能生成负耗时；即使把负数强行截断为 0.01，也会改变原始分布的均值与方差。因此完整 Model 使用经过校准的对数正态分布。

### 4.3 同方差与异方差（Homoscedasticity vs Heteroscedasticity）

严格地说，同方差表示在给定一个实验场景后，各个机器人—任务组合的条件方差相同，亦即其**绝对标准差（秒）相同**。

| 预计时间 | 同方差：固定 s=10 s | 固定相对波动：s=0.15μ |
|---:|---:|---:|
| 20 s | 10 s | 3 s |
| 50 s | 10 s | 7.5 s |
| 100 s | 10 s | 15 s |

第二列是严格的同方差；第三列虽然每个 CV 都是 15%，但绝对标准差随均值变化，因此属于异方差。这是很容易在科研中弄错的概念。

Model 的实际实现：

**同方差：**

$$
s_{ij}=\alpha\,\operatorname{median}_{(i,j)\,\text{eligible}}(\mu_{ij})
$$

所有可行组合共享这一数值。同方差中的 5%、15%、30% 都是以该场景预计耗时的中位数为基准。

**异方差：**

$$
s_{ij}=\alpha\,\mu_{ij}\,q_i\,(0.8+0.04w_j)
$$

$q_i$ 是机器人 `variability`，$w_j$ 是工作量，$\alpha$ 是场景波动等级。例：$\mu=100$ s、$\alpha=0.15$、$q=1.2$、$w=5$，则任务因子为 1，$s=18$ s。

```python
import statistics
expected = {("R1", "T1"): 20, ("R2", "T1"): 50,
            ("R1", "T2"): 100}
level = 0.15
common_sd = level * statistics.median(expected.values())
sd = {pair: common_sd for pair in expected}
print(sd)  # 每项标准差 7.5 秒
```

### 4.4 对数正态分布（Lognormal distribution）

如果 $Z\sim N(0,1)$，可以通过指数变换得到永远为正的耗时。我们希望同时满足目标均值 $\mu>0$ 与标准差 $s\ge0$。Model 定义：

$$
b^2=\ln\left(1+\left(\frac{s}{\mu}\right)^2\right)
$$

$$
T=\mu\exp\left(bZ-\frac{b^2}{2}\right)
$$

为什么要减去 $b^2/2$？因为 $\mathbb E[e^{bZ}]=e^{b^2/2}$，不进行修正会让指数变换后的平均耗时大于目标均值。减去该项后，$\mathbb E[T]=\mu$；且 $\mathrm{Var}(T)=\mu^2(e^{b^2}-1)=s^2$。

当 $s=0$ 时，$b=0$，$T=\mu$，即完全确定性的模型。`math.log1p(x)` 计算 $\ln(1+x)$，`math.sqrt()` 开平方，`math.exp()` 计算指数。

```python
import math
import random
import statistics

rng = random.Random(42)
mu, s = 100.0, 15.0
b2 = math.log1p((s / mu)**2)
samples = []
for _ in range(10000):
    z = rng.gauss(0, 1)
    actual = mu * math.exp(math.sqrt(b2)*z - b2/2)
    samples.append(actual)

print("Sample mean:", statistics.mean(samples))
print("Sample SD:", statistics.stdev(samples))
print("Minimum:", min(samples))
# 均值接近 100，标准差接近 15，最小值大于 0
```

你不需要先深入学习概率分布推导才能写仿真，但应该能解释：为什么正态分布可能产生负数、为什么需要均值校准、如何控制标准差。

### 4.5 在完整 Model 中如何应用？

`duration_parameters()` 给每个可行组合分配标准差 `sd[r, t]`；`sample_actual_times()` 再生成环境私有的 `actual[r, t]`。

| 场景名 | Mode | Level |
|---|---|---:|
| deterministic | homoscedastic | 0 |
| low_homo | homoscedastic | 0.05 |
| medium_homo | homoscedastic | 0.15 |
| high_homo | homoscedastic | 0.30 |
| medium_hetero | heteroscedastic | 0.15 |

注意 medium_homo 与 medium_hetero 的 level 相同，并不意味着两组实际整体噪声强度完全相等；如果日后要专门隔离方差结构的影响，应额外设计校准，使整体噪声强度可比较。

### 4.6 信息边界：调度器不能知道未来

| 信息 | 调度器 | 仿真器 |
|---|---|---|
| 机器人属性、任务属性 | 可见 | 可见 |
| `expected`（预计耗时） | 可见 | 可见 |
| 实验所设概率参数 | 当前五个基线不接收 sd；未来鲁棒算法可使用可估计参数 | 可见 |
| `actual`（尚未执行的随机实现值） | **不可见** | 私有 |
| 已完成任务的实际耗时 | 静态版不重调度；动态版可观察 | 可见 |

完整 Model 的 `private_pair_times.csv` 仅用于仿真验证和受控实验，不能直接作为调度输入。用未来实际时间分配任务会发生信息泄漏（information leakage）。

**动手任务：** 固定均值 100 秒，分别模拟 s=0、5、15、30 的情况，每组抽样 10000 次，检查均值、标准差、最小值。再尝试用 Matplotlib 的 `plt.hist(samples, bins=40)` 画直方图，观察分布的宽度和右偏。

---

## 5. 统一五个调度算法的接口（Scheduler Interface）★★

这不是重新学习第二步的全部优化方法，而是把已完成的算法变成可以被环境调用的模块。

统一输出格式：

```python
assignment = {"R1": ["A", "C"], "R2": ["B", "D"]}
```

每个任务恰好出现一次，每台机器人的队列独立，只允许兼容的组合。这里队列的列表顺序代表执行顺序。

### 5.1 回顾与新增语法

| Algorithm | 决策逻辑 | 新语法/注意点 |
|---|---|---|
| Random | 在兼容机器人中随机选择 | `rng.choice(choices)` |
| Round Robin | 循环选择下一台兼容机器人 | `(pointer + 1) % m`，跳过不兼容者 |
| Greedy（原版） | 选择单项预计时间最短者 | `min(choices, key=lambda r: expected[r,t])` |
| Brute Force | 枚举所有可行组合，选最小预计 makespan | `itertools.product(*options)` |
| Optimizer | 最小化预计 makespan | OR-Tools CP-SAT 或 SciPy MILP |

```python
import itertools
options = [["R1", "R2"], ["R1"], ["R1", "R2"]]
for choice in itertools.product(*options):
    print(choice)
# 共 2×1×2=4 种任务分配方案
```

`*options` 把列表中的各个子列表展开为函数的独立参数。若每个任务都有 m 个可行机器人，n 个任务最多有 $m^n$ 种分配；Model 在组合数超过 100000 时跳过穷举。

### 5.2 为什么原版 Greedy 可能表现差？

如果 R1 执行 A 和 B 各需 10 s，R2 各需 12 s：

- 原版 Greedy 两个任务都分给 R1，makespan = 20 s。
- 把任务分给两台机器人，makespan = 12 s。

一个可扩展基线是最早预计完成时间（earliest predicted completion time）：

```python
choices = ["R1", "R2"]
loads = {"R1": 10, "R2": 0}
expected = {("R1", "B"): 10, ("R2", "B"): 12}
t = "B"
r = min(choices, key=lambda r: loads[r] + expected[r, t])
print(r)  # R2
```

完整 Model 保留原版 Greedy 以延续第二步实验；建议将负载感知版作为单独算法，而不是替换后仍沿用相同标签。

### 5.3 优化问题（最小化预计 makespan）

决策变量 $x_{ij}\in\{0,1\}$，1 表示任务 j 分配给机器人 i，只为兼容组合创建变量：

$$
\min C_{\max}
$$
$$
\sum_{i\,\text{eligible for }j} x_{ij}=1\qquad\forall j
$$
$$
\sum_{j\,\text{eligible for }i}\mu_{ij}x_{ij}\le C_{\max}\qquad\forall i
$$

CP-SAT 采用整数系数，Model 把每项耗时乘 100 后向上取整成 0.01 秒的时间单位（ticks）；因此对取整模型的最优不一定等于原始浮点模型的精确最优。SciPy 后备求解器使用相同的取整约束。`OPTIMAL` 与 `FEASIBLE` 要区分：后者可能还没有证明最优。正式实验应记录求解状态与时间限制。

**动手任务：** 用任意四个任务实现一个 `validate_assignment()`：检查机器人键集合是否正确、任务是否缺失或重复、能力是否兼容。故意传入重复任务验证报错。

---

## 6. 离散事件仿真（Discrete-Event Simulation, DES）★★★

> 第三步最重要的新编程知识。这个模块不负责找最优解，只负责忠实模拟已给出的执行计划。

### 6.1 三种时间处理方式

| 方式 | 时间处理 | 特点 |
|---|---|---|
| 真实等待 | `time.sleep(10)` 等待真实 10 秒 | 不适合高速批量实验 |
| 固定时间步（time-stepped） | t=0,1,2,3... | 每个步长检查状态；细粒度时开销大 |
| 离散事件（event-driven） | t=0,12,14,27,30 | 直接跳到下一件改变状态的事件 |

本项目关心的是任务开始、任务完成、机器人变忙或空闲等状态变化，不需要逐秒模拟机器人位置。

### 6.2 串行与并行（Sequential vs Parallel）

每台机器人同一时刻只执行一个任务；不同机器人可以同时工作。

```text
R1: A(12) → C(18)          R2: B(14) → D(13)

时间  0       12  14               27  30
R1    |---A----|---------C--------------|
R2    |-----B-----|---------D--------|
```

R1 总耗时 30 秒，R2 总耗时 27 秒。全部任务完成的时刻为 30 秒，而不是两台机器人的工作时间之和 57 秒。

### 6.3 事件（Event）、状态（State）与仿真时钟（Clock）

事件是某个时刻发生的事情；状态是两次事件之间系统的情况。

```mermaid
stateDiagram-v2
    [*] --> idle
    idle --> busy: start task
    busy --> idle: finish task
```

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running: start
    running --> completed: finish
    completed --> [*]
```

Model 数据：

```python
state = {
    "R1": {"status": "idle", "next_index": 0},
    "R2": {"status": "idle", "next_index": 0}
}
task_state = {t: "pending" for t in ["A", "B", "C", "D"]}
clock = 0.0
```

`next_index` 指向该机器人队列中下一个尚未开始的任务。使用索引而不是删除列表元素，可以保留原始任务计划供以后检查。

### 6.4 优先队列（Priority Queue）与 `heapq`

普通 FIFO 队列按进入顺序取出元素。但事件必须按发生时间从早到晚处理，所以需要优先队列。Python 的 `heapq` 实现最小堆（min-heap）。

```python
import heapq
queue = []
heapq.heappush(queue, (30, "R1", "C"))
heapq.heappush(queue, (14, "R2", "B"))
heapq.heappush(queue, (27, "R2", "D"))

while queue:
    print(heapq.heappop(queue))
# (14, 'R2', 'B')
# (27, 'R2', 'D')
# (30, 'R1', 'C')
```

`heappush()` 加入事件；`heappop()` 删除并返回最小事件；`queue[0]` 可查看最小元素但不删除。内部列表不是完整排序列表，不能假设遍历它就是事件时间顺序。单次 push/pop 的时间复杂度是 $O(\log k)$，其中 k 是堆中事件数量。

元组按元素逐个比较，Model 存储 `(finish_time, robot_id, task_id, start_time)`，时间相同时会按后续字段确定顺序。当前各机器人互不干扰，这种确定性的平局处理足够；未来引入共享资源和动态任务到达时，应显式设计同一时刻不同事件类型的优先级，必要时添加唯一事件序号。

### 6.5 手推事件队列（务必自己做一遍）

| Clock | 处理事件 | 发生后的待完成事件（按时间展示） |
|---:|---|---|
| 0 | R1 开始 A；R2 开始 B | A@12, B@14 |
| 12 | A 完成，R1 开始 C | B@14, C@30 |
| 14 | B 完成，R2 开始 D | D@27, C@30 |
| 27 | D 完成，R2 空闲 | C@30 |
| 30 | C 完成，R1 空闲 | 空 |

注意：C 并不是在 t=0 就启动，它必须等 A 完成。R2 也无需等待 R1 完成才能开始下一项任务。

### 6.6 教学版完整仿真器（只需 Python 标准库）

以下是 Model 中 `simulate()` 的精简教学版。省略预计完成时间、deadline 和部分日志字段，保留事件推进、状态更新和并行执行机制。先直接运行，然后遮住代码自己写。

```python
import heapq

assignment = {"R1": ["A", "C"], "R2": ["B", "D"]}
actual = {("R1", "A"): 12, ("R1", "C"): 18,
          ("R2", "B"): 14, ("R2", "D"): 13}
state = {r: {"status": "idle", "next_index": 0} for r in assignment}
task_state = {t: "pending" for q in assignment.values() for t in q}
clock = 0
queue = []
execution_log = []

# 启动某台机器人队列中的下一项任务
def start_next(rid, now):
    index = state[rid]["next_index"]
    if index >= len(assignment[rid]):
        state[rid]["status"] = "idle"
        return
    tid = assignment[rid][index]
    state[rid]["next_index"] += 1
    state[rid]["status"] = "busy"
    task_state[tid] = "running"
    finish = now + actual[rid, tid]
    heapq.heappush(queue, (finish, rid, tid, now))
    print(now, "START", rid, tid)

# t=0：各机器人同时启动第一个任务
for rid in assignment:
    start_next(rid, clock)

# 每次只处理最早发生的完成事件
while queue:
    finish, rid, tid, start = heapq.heappop(queue)
    clock = finish
    state[rid]["status"] = "idle"
    task_state[tid] = "completed"
    execution_log.append({"robot": rid, "task": tid,
                          "start": start, "finish": finish})
    print(clock, "FINISH", rid, tid)
    start_next(rid, clock)

assert all(s == "completed" for s in task_state.values())
assert all(s["status"] == "idle" for s in state.values())
print("Makespan:", clock)
```

预期输出：

```text
0 START R1 A
0 START R2 B
12 FINISH R1 A
12 START R1 C
14 FINISH R2 B
14 START R2 D
27 FINISH R2 D
30 FINISH R1 C
Makespan: 30
```

**重点理解每行为什么存在：** `start_next()` 中的提前 `return` 防止索引越界；`next_index += 1` 保证每次开始不同任务；`heappush` 安排未来的完成事件；`heappop` 找最早事件；`clock = finish` 推进虚拟时间；`start_next(rid, clock)` 让完成任务的那台机器人继续工作。

原 Model 把 `start_next()` 定义在 `simulate()` 内部（nested function）。内部函数可以访问外层定义的 `state`、`event_queue`、`actual` 等对象；这里修改的是字典和列表的内容，不需要用 `global`。时间通过 `now` 形参传递，避免隐式修改外层时钟。

### 6.7 完整 Model 比教学版多做了什么？

1. `validate_assignment()` 先检查计划合法性，并拒绝非零 `release_time`（本版不支持动态到达）。
2. 先用 `expected` 计算每项任务预计开始与结束时间 `planned`，用于比较。
3. 分别记录 `event_log`（每个 start/finish）与 `execution_log`（每个完成任务一行）。
4. 保存预计/实际耗时、机器人特征、任务特征、标准差、deadline、延误与完成时间误差。
5. 最后验证全部任务完成、全部机器人空闲。

当前所有任务 t=0 可用、无抢占（non-preemptive）、没有共享资源、实际耗时与队列顺序无关。在这些假设下，各机器人独立累加耗时也能得到相同 makespan；DES 的价值在于记录全局事件顺序与状态，并为未来动态任务/故障/重调度扩展提供基础，而不是在当前简化假设下神奇地提高优化效果。

**动手任务：** 新增一个 R3，分配任务 E（35 秒）与 F（2 秒），验证 makespan 变成 37；再让 R3 的任务队列为空，验证程序仍正常。最后在每次 `heappush` 后输出堆中的下一事件，理解它如何变化。

---

## 7. 性能评估、日志与甘特图（Evaluation）★★

### 7.1 预计耗时 vs 实际耗时 vs 完成时刻

| 量 | 定义 |
|---|---|
| Expected duration $\mu_{ij}$ | 单项任务预计持续时间 |
| Actual duration $T_{ij}$ | 单项任务实际持续时间 |
| Start time $S_j$ | 任务实际开始的时刻 |
| Completion time $C_j$ | 任务实际完成的时刻，$S_j+T_{ij}$ |
| Deadline $D_j$ | 规定的完成期限 |

任务 C 的预计开始为 10、预计持续 20；实际开始为 12、实际持续 18。它的预计完成和实际完成都为 30，因此持续时间误差是 -2 秒，完成时刻误差却是 0。这两种误差不能混用。

### 7.2 指标公式

设 $Q_i$ 为机器人 i 的任务队列，$n$ 为任务数，$m$ 为机器人数，且所有任务在 t=0 到达。

| 指标 / Model key | 计算方式 | 解释 |
|---|---|---|
| Expected makespan / `expected_makespan` | $\max_i\sum_{j\in Q_i}\mu_{ij}$ | 计划中最后完成的时刻 |
| Actual makespan / `actual_makespan` | $\max_j C_j$ | 实际最后完成的时刻 |
| Makespan error / `makespan_error` | $C_{\max}-\hat C_{\max}$ | 正值表示总体比计划晚 |
| Duration MAE / `duration_mae` | $\frac1n\sum_j\lvert T_j-\mu_j\rvert$ | 单项耗时预测平均绝对误差 |
| Completion MAE / `completion_mae` | $\frac1n\sum_j\lvert C_j-\hat C_j\rvert$ | 完成时刻平均绝对误差 |
| Delay rate / `delay_rate` | $\frac1n\sum_j\mathbf1(C_j>D_j)$ | 超过 deadline 的任务比例 |
| Fleet utilisation / `utilisation` | $\frac{\sum_j T_j}{m C_{\max}}$ | 车队总工作时间 / 总可用时间 |
| Mean completion time | $\frac1n\sum_j C_j$ | 平均任务完成时刻 |

`duration_mae`、`completion_mae` 越低表示误差越小；`delay_rate` 越低表示按时完成率越高。利用率高不必然代表所有任务更快或服务更好。算法还可能牺牲均值来降低尾部风险，因此不能只用单一指标判断。

### 7.3 用第 6 章的例子手算

假设各任务预计耗时 A=10，B=15，C=20，D=10，实际耗时分别为 12、14、18、13；每个 deadline 暂设为 28 秒。

| Task | Expected duration | Actual duration | Expected finish | Actual finish | Late? |
|---|---:|---:|---:|---:|---:|
| A | 10 | 12 | 10 | 12 | 0 |
| B | 15 | 14 | 15 | 14 | 0 |
| C | 20 | 18 | 30 | 30 | 1 |
| D | 10 | 13 | 25 | 27 | 0 |

- Expected makespan = 30 s；actual makespan = 30 s；makespan error = 0。
- Duration MAE = (2+1+2+3)/4 = 2 s；completion MAE = (2+1+0+2)/4 = 1.25 s。
- Delay rate = 1/4 = 25%；utilisation = 57/(2×30) = 95%；mean completion time = (12+14+30+27)/4 = 20.75 s。

这说明即使整个计划最终没有延误，个别任务仍可能晚于计划或 deadline。

### 7.4 CSV 数据记录（`csv.DictWriter`）

```python
import csv
rows = [
    {"robot": "R1", "task": "A", "start": 0, "finish": 12},
    {"robot": "R2", "task": "B", "start": 0, "finish": 14}
]
with open("learning_log.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
```

`with` 会在离开代码块时自动关闭文件；`newline=""` 可避免 Windows 下某些额外空行；`utf-8-sig` 方便 Excel 识别编码。写入前检查 `rows` 不为空，否则 `rows[0]` 会报错。Model 用 `pathlib.Path` 管理输出路径。

### 7.5 甘特图（Gantt chart）

`barh(y, width, left=start)` 的宽度表示持续时间，左端表示开始时间。将执行日志中的每个任务变成一段水平柱即可。

```python
import matplotlib.pyplot as plt
rows = [
    ("R1", "A", 0, 12), ("R1", "C", 12, 18),
    ("R2", "B", 0, 14), ("R2", "D", 14, 13)
]
y = {"R1": 0, "R2": 1}
for rid, tid, start, duration in rows:
    plt.barh(y[rid], duration, left=start)
    plt.text(start + duration/2, y[rid], tid, ha="center", va="center")
plt.yticks([0, 1], ["R1", "R2"])
plt.gca().invert_yaxis()
plt.xlabel("Virtual time (s)")
plt.tight_layout()
plt.show()
```

甘特图可以检查是否存在同一机器人任务重叠、任务未执行、机器人负载不均等问题，但画图本身不替代自动验证。

**动手任务：** 对第 6 章的执行日志增加 `duration`、预计耗时、deadline 字段，自行写 `evaluate()` 和 CSV 导出，再画甘特图。

---

## 8. 蒙特卡洛实验与统计比较（Monte Carlo Experiments）★★★

### 8.1 为什么一个实验结果不够？

某一轮随机环境中 OR-Tools 优于 Greedy，并不能证明每次都更优。随机生成不同场景并反复运行，才能估计算法的平均表现及波动、尾部风险。

Monte Carlo 的基本思路：重复从设定的随机模型采样、执行计算、用样本统计量估计目标指标。

### 8.2 公平对照：共享场景与随机实现（Common Random Numbers）

错误实验：Random 使用一组机器人与随机耗时，Greedy 使用另一组，两个结果之间混入场景差异。

正确实验：同一重复轮次内，每种算法使用相同的机器人、任务、预计时间以及同一套环境私有的实际耗时矩阵；算法可以选择不同组合，但同一组合的潜在耗时实现保持一致。这样形成配对比较（paired comparison），通常有助于减少比较中的随机噪声。

```mermaid
flowchart TD
    A[重复 rep = k] --> B[生成共享机器人与任务]
    B --> C[构建预计耗时]
    C --> P[各算法分别计算计划]
    C --> Q[为当前波动场景生成共享实际耗时]
    P --> E[各计划分别在相同环境样本执行]
    Q --> E
    E --> F[记录每种算法指标]
```

Model 使用三个随机流：

```python
import random
seed, rep = 42, 3
scene_seed = seed + rep * 1009
noise_seed = scene_seed + 100_000_000
schedule_seed = scene_seed + 200_000_000
scene_rng = random.Random(scene_seed)
noise_rng = random.Random(noise_seed)
scheduler_rng = random.Random(schedule_seed)
```

作用：增加调度器中的一次随机调用，不会改变物理噪声随机流；同一轮各算法共享实际耗时矩阵；各不确定性场景重新使用同一 noise seed，因此共享标准正态样本，以便对照不同噪声设置。当前每轮同时重新生成机器人、任务与噪声；这是跨场景泛化表现实验。如果只想研究固定场景对噪声的敏感性，应固定场景、单独改变 noise seed。

### 8.3 均值、标准差与 P95

对 N 次实际 makespan $M_1,...,M_N$：

$$
\bar M=\frac1N\sum_{k=1}^{N}M_k,\qquad
s_M=\sqrt{\frac{1}{N-1}\sum_{k=1}^{N}(M_k-\bar M)^2}
$$

P95（95th percentile）表示分布的第 95 百分位，较低的 P95 通常表示较小的尾部完工时间风险。它不是均值，也不是最大值，更不是 95% 置信区间。

```python
import math
import statistics
values = [80, 90, 100, 110, 200]
values.sort()
k = (len(values)-1) * 0.95
lo, hi = math.floor(k), math.ceil(k)
p95 = values[lo] + (k-lo)*(values[hi]-values[lo])
print(statistics.mean(values))  # 116
print(p95)  # 182 (浮点数可能有极小误差)
```

这就是 Model 中 `percentile()` 使用的线性插值法。小样本 P95 非常不稳定；10 次只适合调试，正式实验应使用足够多的独立重复并评估估计精度。这里的 `p95_actual_makespan` 是**整轮 makespan** 的 P95，不是把单个任务的耗时混在一起算 P95。

### 8.4 配对差值（进阶，正式科研可用）

若要比较 A 和 B，可对每一个共同场景计算 $\Delta_k=M_{A,k}-M_{B,k}$，再统计差值均值；负值表示 A 平均更快。需要报告不确定性时，可在适当独立性假设下计算配对差值置信区间，或在重复轮次层级 bootstrap。不要把同一轮中的多个任务或多个算法输出当成完全独立样本。

若 A 平均 200 s，B 平均 250 s，则相对 B 的均值改善为 $(250-200)/250=20\%$。这与先计算每轮百分比再取平均不是同一种统计量，应明确使用哪一种。

### 8.5 如何组织数据与批量实验？

`defaultdict(list)` 可以在键不存在时自动创建空列表：

```python
from collections import defaultdict
rows = [("low_homo", "greedy", 120), ("low_homo", "greedy", 100),
        ("low_homo", "random", 160)]
groups = defaultdict(list)
for scenario, algorithm, score in rows:
    groups[scenario, algorithm].append(score)
print(dict(groups))
```

完整 Model 按 `(scenario, algorithm, solver)` 聚合，避免不同求解状态混在一起。比较时查看 `runs` 与 `skipped.csv`；如果不同算法有缺失轮次，公平配对分析应使用共同完成的轮次并说明跳过原因。

| 输出文件 | 每行数据的粒度与用途 |
|---|---|
| `robots.csv` | 每轮每台机器人：输入场景 |
| `tasks.csv` | 每轮每个任务：输入场景与期限 |
| `private_pair_times.csv` | 每轮每种不确定性场景每个可行组合：环境私有耗时 |
| `event_log.csv` | 每轮每场景每算法每个 start/finish 事件 |
| `execution_log.csv` | 每轮每场景每算法每项已执行任务：耗时、特征、时间与延误 |
| `run_metrics.csv` | 每轮每场景每算法：一次完整实验的指标 |
| `summary.csv` | 按场景、算法、求解状态汇总的指标 |
| `skipped.csv` | 跳过的算法与原因（有跳过时才生成） |

默认 3 台机器人、8 项任务、10 次重复、5 种场景、5 种算法，若所有算法均成功，产生 $10×5×5=250$ 次仿真；但每个算法在每个场景只有 10 个重复，不是 250 个独立样本。

### 8.6 `time.perf_counter()`：算法运行耗时

```python
import time
begin = time.perf_counter()
result = sum(range(10000))
elapsed = time.perf_counter() - begin
print(elapsed)
```

虚拟时间是机器人在模拟世界中经过的时间，`perf_counter()` 则测量电脑运行代码的真实耗时。两者都以秒表示，但含义完全不同。Model 在同一场景先求一次静态计划，随后跨五种波动设置复用，所以同一计划的 `scheduler_seconds` 也被重复记录，并非五次独立计时。

**动手任务：** 运行 10 轮小实验，再运行 30 轮，比较 `summary.csv` 中平均 makespan、P95 和 delay rate 的变化。检查种子相同时执行结果能否复现；实际计算计时和时间限制下的优化结果不一定完全一致。

---

## 9. 验证仿真正确性（Verification & Validation）★★

仿真能运行并不意味着结果正确。Verification（验证实现是否正确）和 Validation（检验模型是否足够代表目标现实系统）要区分。当前合成模型主要能做前者，后者需要真实数据或可信外部基准。

### 9.1 不变量（Invariants）

| 检查 | 正确结果 |
|---|---|
| 每个任务执行次数 | 恰好一次 |
| 机器人与任务能力 | 每项分配都兼容 |
| 单台机器人的任务区间 | 不重叠 |
| 事件时钟 | 单调不减；同一时间可以多个事件 |
| 实际耗时 | 严格大于 0 |
| 零波动场景 | 实际 makespan 与预计 makespan 相同（允许浮点误差） |
| 最终状态 | 所有任务 completed，所有机器人 idle |
| 车队利用率 | 大于 0，不超过 1（允许浮点误差） |
| 手算 2 机器人 4 任务案例 | makespan = 30 秒 |
| 小规模穷举对照 | 原始预计 makespan 无其他启发式方案优于精确穷举；取整优化允许量化误差 |

```python
import math
assert math.isclose(0.1 + 0.2, 0.3)
try:
    raise ValueError("A task has no compatible robot")
except ValueError as error:
    print(error)
```

不要用浮点数精确相等判断一般数值计算结果；`assert` 是适合测试的语法，但 Python 优化模式可能禁用它，生产环境的输入验证应显式 `raise`。

### 9.2 建议自己补充的边界测试

单机器人、单任务、多个机器人任务队列为空、同时完成事件、错误任务 ID、重复任务、不兼容能力、零波动、高波动、重复种子、优化器跳过。在此之外，可用大量单对采样检查对数正态实际均值与标准差是否接近目标值。

旧版的 `self_test()` 对应当前程序的 `--test-only`。当前单文件版已使用 OR-Tools 通过自检和默认实验。SciPy 后备分支未在本次复核中测试。

---

## 10. 运行第三步程序并结合代码学习

### 10.1 当前仓库的单文件版

在 VS Code 中打开本程序所在的 `03-virtual-factory-simulation` 文件夹，在该目录下执行以下命令。

```bash
python -m pip install matplotlib ortools
python "Project_A_Step3_第三步完整程序.py" --test-only
python "Project_A_Step3_第三步完整程序.py" --robots 2 --tasks 5 --repeats 1 --output learning_run
```

最后一条命令让 2 台机器人执行 5 个任务。每种方法在每个场景下各运行一次，共 25 条记录。打开 `learning_run/summary.csv` 比较各方法的实际工期。若输出目录已有数据，以终端显示的新目录为准。

要复现[项目示例](example/summary.csv)，直接运行 `python "Project_A_Step3_第三步完整程序.py"`。默认配置为 3 台机器人、8 个任务和 10 轮重复实验，共 250 条记录。

### 10.2 旧版模块导入示例

以下示例用于理解模块和函数，依赖另行提供的旧版 `simulation_model.py`。当前仓库未包含该模块。使用上面的单文件版时，请跳过这段导入练习。

`argparse` 的作用是从命令行读取参数；`if __name__ == "__main__":` 确保直接运行脚本才会启动实验，而导入它时不会自动执行批量实验。这让你能写另一个学习脚本来调用单独函数。

```python
# 保存为 learning.py，放在 simulation_model.py 同一文件夹
import random
from simulation_model import generate_robots, generate_tasks, expected_times

rng = random.Random(42)
robots = generate_robots(2, rng)
tasks = generate_tasks(5, rng)
expected = expected_times(robots, tasks)
print(robots)
print(tasks)
print(expected)
```

建议每学完一章就单独建立一个练习脚本，不要直接在完整 Model 上反复修改所有模块。

## 11. 学习路线与第三步验收表

| 阶段 | 要学习的知识 | 独立产出 | 验收方式 |
|---|---|---|---|
| 1 | `def`、作用域、字典与随机数 | `robot_generator.py` | 生成异构机器人，检查能力覆盖 |
| 2 | 任务生成、tuple key、能力约束 | `task_generator.py` + 预计时间模型 | 手算与代码一致 |
| 3 | 均值、标准差、同/异方差、lognormal | `duration_model.py` | 采样均值/标准差符合目标；零波动一致 |
| 4 | 统一接口、任务计划验证 | `scheduler.py` | 五种算法输出统一任务队列，穷举大规模可跳过 |
| 5 | 虚拟时钟、事件队列、`heapq`、状态 | `simulator.py` | 独立复现 30 秒案例，检查事件顺序 |
| 6 | Metrics、CSV、Gantt | `evaluation.py` | 手算指标与日志一致，图无非法重叠 |
| 7 | Monte Carlo、随机流、配对比较、统计 | `experiments.py` | 同场景跨算法比较，重复种子可复现 |
| 8 | 测试、错误处理、模块整合 | `main.py` + 测试 | 完成自动自检和完整小规模实验 |

- [ ] 我可以从零生成可行的异构机器人与任务场景。
- [ ] 我可以独立计算所有可行的机器人—任务预计时间。
- [ ] 我能解释绝对标准差、相对波动、同方差、异方差和对数正态模型。
- [ ] 我能解释为什么调度器不能看见未来实际耗时。
- [ ] 我能不看参考代码写出基本 `heapq` 事件仿真器。
- [ ] 我能区分任务持续时间、完成时刻、makespan 和算法计算耗时。
- [ ] 我能用日志计算指标并画出甘特图。
- [ ] 我能用共享场景和独立随机流设计公平的重复实验。
- [ ] 我能验证仿真不变量，并说明模型的适用边界。

## 12. 这一版的研究边界与下一步的衔接

当前是抽象的静态随机任务调度环境，不是 Gazebo/Isaac Sim 一类的物理仿真。没有机器人碰撞、空间路径规划、电池消耗、共享设备、故障、动态任务到达、重调度、任务依赖或抢占；耗时样本在不同候选组合之间独立，也没有校准真实设备数据。

特别重要：当前 `expected` 已经是生成 `actual` 的真实条件均值。对于平方误差目标，如果特征中没有遗漏的可学习规律，机器学习无法系统性优于这个正确的均值预测器（有限样本偶然结果不算优势）。后续第四步应该引入可由观测特征解释、但基础预计公式没有捕获的规律，例如任务与机器人类型交互产生的非线性系统性耗时，并把不可预测的随机波动单独保留；再按独立场景划分训练/验证/测试，比较预测与决策性能。不能直接把私有实际耗时矩阵泄露给模型做未来任务决策。

**现阶段不需要提前学习：** ROS、三维物理引擎、深度强化学习、路径规划、复杂分布式系统。它们都不是这个静态仿真完成标准的必要条件。

> 第三步的成果并不只是一个能运行的 Python 程序，而是一个能够控制输入、模拟过程、检验输出、重复实验的科研工具。真正掌握的标志：不用看完整参考答案，也能独立重建这个工具并解释每项假设。
