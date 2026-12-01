# EcoCommute 产品展示：5 分钟演讲稿 + 现场演示流程

配套 PPT：[EcoCommute_Team6_Product_Presentation.pptx](EcoCommute_Team6_Product_Presentation.pptx)（6 页正文 + 1 页备用截图）。每页的备注栏里也有对应的时间段和要点。

> 英文稿按约 130 词/分钟估算。**共 5:00，其中现场演示 2:25。** 讲者分工只是建议：A 讲第 1–3 页和收尾，B 负责演示（也可以一个人全讲）。

## 时间表

| 时间 | 内容 | PPT | 讲者 | 时长 |
|---|---|---|---|---|
| 0:00 | 开场 | 第 1 页 | A | 0:15 |
| 0:15 | 产品是什么、给谁用 | 第 2 页 | A | 0:40 |
| 0:55 | 怎么用：Plan / Compare / Choose，数据来源 | 第 3 页 | A | 0:40 |
| 1:35 | **现场演示** | 第 4 页，然后切到浏览器 | B | 2:25 |
| 4:00 | 可信度与现状 | 第 5 页 | A | 0:40 |
| 4:40 | 收尾 | 第 6 页 | A | 0:20 |

---

## 讲稿

### 第 1 页（0:00–0:15）
"Hi everyone, we are Team 6, and this is EcoCommute. It is a web app that helps students and staff in Ithaca pick the greenest way to get somewhere that actually works today."

### 第 2 页（0:15–0:55）
"Most of us choose how to commute by habit and by weather. We rarely see what each choice costs in CO2e, or whether the green option is realistic that day. So EcoCommute is a decision tool, not a tracker. It compares every way you could go: drive, carpool, bus, walk, bike and scooter. It rules out what will not work, like rain, ice, strong wind or a very long walk, and says why. Then it recommends one. You always make the final choice."

### 第 3 页（0:55–1:35）
"It works in three steps. Plan: you type a start and a destination, and routes are drawn on the map while the next TCAT buses are looked up. Compare: every way gets time, distance and estimated CO2e against driving alone. Choose: you confirm the way you actually took, and only confirmed trips count toward badges and our shared campus tree. The data is real: routes from OpenRouteService, live weather from Open-Meteo, buses from TCAT's published schedule, and emission factors from the EPA. Let me show you."

### 第 4 页 + 现场演示（1:35–4:00）
先说一句 "Let me switch to the live app"，切到浏览器（已登录，停在 Plan 页）。

| 演示时间 | 屏幕操作 | 说什么 |
|---|---|---|
| 0:00–0:40 **Plan** | 在 From 输入 Cornell Gates Hall 并从下拉列表选中；To 输入 Ithaca Commons 并选中；点 **Compare my options** | "I am at Gates Hall and I want to go to Ithaca Commons. I type both places and pick them from the suggestions, like a map search. The Leaving time decides which buses are running. Now I press Compare." |
| 0:40–1:25 **Compare** | 滚动到地图和三张卡片。依次指：地图上的三条线、Walk 卡、Drive 卡、Bus 卡。点开 **Why this recommendation?** | "The map shows the drive in orange, the walk dotted, and TCAT route 51 in green. Driving is fastest, about 4 minutes, but it is the baseline: 352 grams of CO2e. The bus takes about 30 minutes and shows the real stops and when to leave. Walking takes 22 minutes and emits zero, so it is recommended, and this panel explains why using only numbers on the screen. If it were raining, the walk would be ruled out." |
| 1:25–2:00 **Choose** | 点 Walk 卡的 **Choose this way**，在完成页读出节省量，点掉徽章弹窗 | "I walked, so I choose this way. The app records the trip and shows an estimated saving of 352 grams against driving. It is an estimate, and the page says so. I also just earned two badges." |
| 2:00–2:25 **Progress** | 点 **Garden**（指树和进度条），再点 **Achievements**（指统计和徽章） | "Every trip adds to a shared campus garden: each 22 kilograms of estimated savings grows one tree. And Achievements shows my trips, my total saving and my badges, with public rules. That is EcoCommute." |

演示结束后切回 PPT 第 5 页。

### 第 5 页（4:00–4:40）
"A few words on trust. Everything traces back to a stakeholder need, and 420 automated tests pass. The recommendation follows fixed rules, so the same inputs always give the same answer, and every result shows where its data came from. We are also open about the limits: savings are estimates, not verified avoided emissions, the scooter emission factor is still a placeholder, and the pilot usability measurements are still to come."

### 第 6 页（4:40–5:00）
"To sum up: EcoCommute lets a commuter see every option, understand why one is recommended, and choose, with progress they can see. Thank you. We are happy to take questions."

---

## 演示前准备（前一天做完，演示当天再检查一次）

PowerShell，在仓库根目录：

```powershell
.venv\Scripts\python -m src.update_transit
.venv\Scripts\python -m src.manage create-user presenter --generate --with-sample-trips
$env:ORS_API_KEY = "your-key"
.venv\Scripts\python -m src.main_web
```

- `update_transit` 只需要做一次（TCAT 时刻表有效期到 2026-12-19）。没有索引时，公交卡片会显示“没有数据”。
- `create-user ... --with-sample-trips` 会打印一次密码，请记下来；登录后把页面停在 Plan，演示前不要点“Choose”。带样例行程的账号能让 Achievements 页不是空的。
- 需要 `ORS_API_KEY` 才有在线地点搜索和真实路线；没有的话页面会改用示例地点和“估算”并标注。
- 浏览器缩放 100% 左右，投屏前先把窗口放大，并提前走一遍 Gates Hall → Ithaca Commons。
- 数字会随实时天气和出发时间变（上面的 22 分钟、352 g、路线 51 是我们排练时的结果）。讲的时候以屏幕为准。如果当天下雨，Walk 会被排除，这正好说明“weather-aware”，把那句话改成“you can see the walk is ruled out because of rain”。
- 网络或服务器出问题：直接翻到 PPT 最后一页的备用截图，按页上写的顺序讲。

## 想省/想加时间时

- 省 15 秒：去掉“Why this recommendation?”那一段。
- 加 15 秒：在 Compare 时选 Carpool 并填 2 人，说明“carpool splits the emissions between the people in the car”。

## 备注

- 页面里所有数字都来自我们跑起来的应用：420 条测试是 2026-11-16 实际运行 `unittest` 的结果，README 里写的 386 已过时。
- 截图来自一个叫 `demo` 的本地账号，数据全是标注过的样例，里面没有任何真实个人信息。
