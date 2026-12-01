# Milestone Check 2 视频：演示流程 + 讲稿（约 10 分钟）

选定功能：**F.2.2 Manage Reference Data**（Ch8-9 报告里唯一做了 2 级分解的功能，所以只能选它）。
2 级功能：F.2.2.1 Load Emission Factors / F.2.2.2 Select Emission Factor / F.2.2.3 Request Weather Forecast / F.2.2.4 Resolve Trip Forecast，机制 C.0.2.1 到 C.0.2.4。

> 左边是"屏幕上做什么"，下面引号里是"说什么"（英文稿，按 130 词/分钟估算）。
> 仓库里缺的文件已经补好（见文末"状态"）；Innoslate 里还要做的事见"录制前准备"。

---

## 总时间表

| 段 | 内容 | 谁讲 | 时长 | 累计 |
|---|---|---|---|---|
| 0 | 开场 | 讲者 A | 0:20 | 0:20 |
| 1 | Model to product（IDEF0 → 2 级 → 层级图 → 产品演示） | **A**（Innoslate + 产品） | 3:40 | 4:00 |
| 2 | Codebase to model（traceability → 模块 → 测试/CI → contract → route table） | **B**（VS Code + GitHub） | 3:30 | 7:30 |
| 3 | Requirements（Ch5 → Ch9 → Ch8 到 Ch9 flow-down） | **C**（Innoslate） | 2:15 | 9:45 |
| 4 | 收尾 | C | 0:15 | 10:00 |

---

## 0. 开场（0:20）讲者 A
**屏幕**：Innoslate 项目首页或 GitHub 仓库首页。
**稿**（A）："Hi, This is Team 6, EcoCommute. We selected function F.2.2, Manage Reference Data. In this video we show how this function goes from the Innoslate model, to the product, to the code, and back to the requirements."

---

## 1. Model to product（3:40）

### 1.1 带机制的一级 IDEF0（0:50）
**屏幕**：Innoslate → F.2 的一级 IDEF0（报告 Figure 7；截图 `idef0_first.png`）。镜头从左到右扫，指底部 8 个机制 C.0.0 到 C.0.7，最后停在 F.2.2 / C.0.2。
**稿**："This is the first-level IDEF0 of F.2, Provide Commute Impact Decision Support. Each of the eight functions has exactly one asset at the bottom as its mechanism, C.0.0 to C.0.7. That is the physical view: the functional IDEF0 plus the asset that performs each function. Our selected function, F.2.2 Manage Reference Data, is performed by C.0.2, the Reference Data Subsystem. It takes validated entries IO.12 and the weather IO.5, is controlled by the reviewed factors IO.6, and outputs the weather request IO.4, the emission factor record IO.14 and the trip forecast IO.15."

### 1.2 F.2.2 的二级 IDEF0（0:55）
**屏幕**：双击 F.2.2 打开二级图（Figure 8，`idef0_second.png`）。依次指四个框。
**稿**："Here is the second level of F.2.2. Four functions, four modules. F.2.2.1 Load Emission Factors, done by the Factor Import Module, is controlled by the reviewed factors and produces a versioned factor set, IO.23. F.2.2.2 Select Emission Factor, done by the Factor Lookup Module, takes the validated entry and that factor set and outputs the emission factor record. F.2.2.3 Request Weather Forecast, done by the Weather Client Module, builds the Open-Meteo request from a coarse area and the trip time only. F.2.2.4 Resolve Trip Forecast, done by the Forecast Resolver Module, picks the forecast hour for the trip and flags it unavailable if the response is late. There are two threads: factor, and forecast. IO.23 and IO.24 stay inside F.2.2; the other six flows are carried down from the first level."

### 1.3 层级图（0:40）
**屏幕**：Function hierarchy（F.2 → F.2.0…F.2.7 → F.2.2.1…F.2.2.4）；再切 Asset hierarchy（Figure 9/12：Universe → C.0 → C.0.2 → C.0.2.1…4）。
**稿**："The function hierarchy and the asset hierarchy have the same shape. F.2.2 decomposes into four functions, and C.0.2 decomposes into four modules, one to one. That is how we check that every function has exactly one asset."

### 1.4 产品演示（1:15）—— 对照二级 IDEF0 演示功能怎么被产品执行
**屏幕**（分屏：左边产品，右边二级 IDEF0 小图，或来回切）：
1. 启动：`.venv\Scripts\python -m src.main_web`，登录一个演示账号（先用 `src.manage seed` 建好）。
2. Plan 页面：From 输入 Cornell Gates Hall，To 输入 Collegetown，**Leaving 时间选一个具体时间**。
3. 点 Compare，指出：① 页面顶部的天气（Open-Meteo，来自出发地）；② 每种出行方式的 CO2e；③ 推荐理由里的天气/时间限制。
4. （可选加分）故意换成"下雨"的情况或断网，指出页面标"forecast unavailable"并继续估算。
**稿**："Now the product. I enter a trip and press Compare. The Plan page gets the weather for the start place from Open-Meteo. This is F.2.2.3, the request, and F.2.2.4, picking the forecast for the trip. The emission figure on each card uses a stored factor with its source and version. That is F.2.2.2. The recommendation then uses both: it rules out walking or biking when the forecast is bad, and says why. F.2.2.1, loading new reviewed factors, happens before a trip, so it is not on this screen. The product ships with EPA 2025 factors for drive and bus, tailpipe only, and our method reviewer has reviewed them."

> ⚠️ 诚实点：F.2.2.1 不在演示路径上；排放因子现在用 EPA 2025（drive 185.523、bus 41.403 g/km，仅尾气排放），Method Reviewer（Yinping）已于 2026-11-09 审核（见 `docs/factor-review.md`），scooter 仍是占位值（O-2）。视频里直接说。

---

## 2. Codebase to model（3:30）讲者 B

**屏幕**：VS Code / GitHub 仓库，按以下顺序切文件。

### 2.1 docs/traceability.md（0:50）
打开 `docs/traceability.md`，滚到 "Function to module to requirement to test: F.2.2" 这一节（表格有 Function ID / Function / Module / Requirement / Test 五列）。
**稿**："traceability.md maps each second-level function of F.2.2 to its module, requirement and tests. F.2.2.2, Select Emission Factor, is this module, requirement 5.4.2, and these tests. Below the table we state the honest status: F.2.2.1 is built and tested, but the web app does not call it yet, because reviewed factors do not exist yet."

### 2.2 模块（0:50）
打开 `src/c0_2_reference_data/select_emission_factor.py`：指 docstring 第一行 `Function F.2.2.2 ... C.0.2.2 Factor Lookup Module` 和 ICOM 行；再指签名 `select_emission_factor(validated_entry, *, factor_set=None) -> EmissionFactor`。再快速切到 `resolve_trip_forecast.py`，指 `*, context`（控制，keyword-only）。
**稿**："Each module states its function ID in the docstring, here F.2.2.2, performed by the Factor Lookup Module. The signature comes from the ICOMs. The validated entry, IO.12, is the input parameter. The versioned factor set, IO.23, is a keyword-only control. The emission factor record, IO.14, is the return value. In F.2.2.4 the forecast query context is the keyword-only control. The web app calls these two functions on the Plan page."

### 2.3 测试与 CI（0:50）
打开 `tests/test_functional_requirements.py`，指按需求编号命名的测试（`test_FR_5_4_1_...` 到 `test_FR_5_4_4_...`，加 5.5.6、5.5.7）。切到 GitHub → Actions，点最近一次**绿色**的 tests 运行；再打开 `.github/workflows/tests.yml`。
**稿**："Tests are named by requirement ID and written from the requirement text: 5.4.1 rejects a factor set missing any of the five attributes, 5.4.4 flags the forecast unavailable after one second. Every push runs them on GitHub Actions. This run is green. If a requirement is not met, this build turns red."

### 2.4 contracts/api-v1.yaml 与 docs/route-table.md（1:00）
- `contracts/api-v1.yaml`：四个 operation，对应 F.2.2 的内部流：`loadEmissionFactors`（IO.6 → IO.23）、`selectEmissionFactor`（IO.12 + IO.23 → IO.14）、`requestWeatherForecast`（IO.12 → IO.4 + IO.24）、`resolveTripForecast`（IO.5 + IO.24 → IO.15）。顶部注释写明 IO.23/IO.24 是内部流。
- `docs/route-table.md`：开头第一张表 "Entry point serving the selected function F.2.2"：`/` 和 `/compare` → UC.3（UC.3.5/3.6），`/places` → UC.3.14。最后一节 Reconciliation 提到 2 个孤儿入口（`/demo`、`/reset`），如实说是待团队决定。
**稿**："The contract lists the internal flows of F.2.2 as operations, written from the IDEF0 flows, not from the code. The route table maps the product entry point, the Plan page, to the use case this function serves, UC.3. The audit also found two orphan routes, which we list as open decisions."

---

## 3. Requirements（2:15）讲者 C —— 全部在 Innoslate 里点开讲

### 3.1 Ch5：父级一级功能的系统功能需求（0:35）
**屏幕**：Documents → System Requirements → **3.3.1.2 "manage reference data"**："The EcoCommute system shall manage reference data." → Relationships：satisfied by F.2.2。
**稿**："From Chapter 5, the system functional requirement for the parent function F.2.2 is 3.3.1.2, The EcoCommute system shall manage reference data, satisfied by F.2.2."

### 3.2 Ch9：二级组件规格（1:00）
**屏幕**：文档 5（Reference Data Subsystem 组件规格）。依次展开：
- 功能需求 5.4.1 到 5.4.4（一个功能一条）
- 输入输出 5.1.1 到 5.1.3 / 5.2.1 到 5.2.3
- 接口 5.3.1 到 5.3.8（Open-Meteo、Emission Factor Publisher、Route Service 三个外部系统 + 邻居子系统）
**稿**："The component specification has 27 requirements, written as 'The Reference Data Subsystem shall'. There is one functional requirement per second-level function, 5.4.1 to 5.4.4. Every flow that crosses the component boundary has an input or output requirement, 5.1 and 5.2. IO.23 and IO.24 are excluded because they stay inside. And there is an interface requirement for each external system: Open-Meteo, the Emission Factor Publisher and the Route Service."

### 3.3 Ch8→Ch9：一条系统级需求的 flow-down（0:40）
**推荐**：**3.4.5.2**（只存/发粗粒度位置）→ **5.5.6**，方法 **Equivalence**。它和刚才演示的天气请求直接相关，最好讲。
**屏幕**：3.4.5.2 → 5.5.6 的追溯关系；5.5.6 的 rationale。
**稿**："From Chapter 8 the system-wide requirement 3.4.5.2 says location is stored only at coarse-area granularity. It flows down to 5.5.6 by equivalence: a privacy limit cannot be divided, so every part that handles a location must meet the same limit in full. This one is checked on the weather request we just saw. We also used apportionment for cost, time and availability, and synthesis for the factor resolution of 0.001 grams per kilometre."

---

## 4. 收尾（0:15）
**稿**："To summarize: the function is traced from the IDEF0 and the hierarchies, to the product, to the code, tests and contract, and to the requirements. The gaps we know about are placeholder factors, and F.2.2.1 not built yet. Thank you."

---

## 状态：仓库里已补好的文件（2026-11-09，未提交）

| 文件 | 内容 |
|---|---|
| `src/c0_2_reference_data/`（4 个模块） | F.2.2.1 到 F.2.2.4，docstring 写功能 ID，签名按 ICOM；F.2.2.2 和 F.2.2.4 已接入 Plan 页面（`comparison.py`、`plan.py`） |
| `src/interfaces.py` | 新增 `FactorSet`、`ForecastQueryContext`、`TripForecast` |
| `tests/test_functional_requirements.py` | 12 个测试，按需求编号命名（5.4.1 到 5.4.4、5.5.6、5.5.7） |
| `.github/workflows/tests.yml` | push / PR 时安装依赖并跑全部测试 |
| `contracts/api-v1.yaml` | F.2.2 四个内部流 |
| `docs/route-table.md` | 15 条路由 + 4 个命令映射到用例，2 个孤儿待决定 |
| `docs/traceability.md` | 新增 F.2.2 一节 |
| `docs/adr/0010-...md` | 为什么这样拆、超时为固定配置 |

验证：装了 Flask 后全部 418 个测试通过（5 个跳过：需要本地公交索引）；没装 Flask 时 406 个，118 个跳过。

**几个必须如实说的点：** F.2.2.1 已实现并测试，但网页不从文件读因子；F.2.2.3 只建查询，Plan 页面仍通过 `current_weather` 取天气；排放因子是 EPA 2025 转录值，已由 Method Reviewer 审核，scooter 仍是占位。

## 录制前准备（需要你们做）

1. **提交并 push**，GitHub Actions 才会有绿色运行（我没有提交。分支现在是 `docs/ch8-ch9-form-architecture`；`.claude/` 不要提交）。看一眼 Actions 页确认绿了再录。
2. **Innoslate 导入 11.3**：你们现在项目里只有 F.0 和 F.2 的 IDEF0，没有 F.2.2 的二级 IDEF0、没有 C.0.2 的层级图，文档也只有 SRD / SysRD / SND（没有文档 4、5，也就没有组件规格 5.x）。导入 `docs/model/EcoCommute_11.3_C8-C9_physical_architecture.xml`（建议导入到新项目，像 11.0 那样），然后确认能打开：F.2.2 二级 IDEF0、功能层级图、资产层级图、文档 3（3.3.1.2、3.4.5.2）、文档 5（5.1 到 5.5）、3.4.5.2 到 5.5.6 的追溯。**这一步没做完，第 1、3 段没法录。**
3. 演示账号：`.venv\Scripts\python -m src.manage seed`（需要 `data/roster.json`），`ORS_API_KEY` 已设。
4. 录前先在 Plan 页面试一遍：Gates Hall 到 Collegetown，设置具体 Leaving 时间。

## 录制小技巧
- 先录屏分段再拼接；每段结束留 1 秒停顿。
- Innoslate 页面提前打开所有标签页。
- 每次切换文件时口头报路径，评分人好对照。
- 终端和 VS Code 缩放到 125% 以上。
