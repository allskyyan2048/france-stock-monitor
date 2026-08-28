---
name: france-stock-monitor
description: 法国股市监测与个股分析估值系统。用于监测法国股市（CAC 40/SBF 120/CAC Next 20 指数与 Euronext Paris 个股）行情、收集法国市场重要财经新闻、进行法国个股基本面分析与估值（PE/PB/股息率/DCF/可比估值）、构建高收益选股与投资组合、撰写法国市场后市分析报告，并可生成带 ECharts 图表的中文 HTML 监测报告。适用场景：法国股市行情查询、CAC 40 走势、巴黎股市/Bourse de Paris、法国财经新闻摘要、法国个股（空客/LVMH/道达尔/赛诺菲/施耐德等）分析估值、高股息/高收益个股筛选与组合构建、法国市场后市研判、每日/每周法国市场监测报告（文字或 HTML）。
---

# 法国股市监测与分析（France Stock Monitor）

面向法国股市（Euronext Paris）的一站式监测与分析流程，覆盖五大模块：
**大盘监测 → 财经新闻 → 个股分析估值 → 高收益选股/投资组合 → 后市分析**。
所有行情/估值数据来自 Yahoo Finance（脚本自动抓取），新闻用网络搜索补充，最终产出中文报告。

**可移植性**：全部脚本仅依赖 Python 3.8+ 标准库（无需 pip 安装任何第三方包），
不依赖操作系统（Windows / macOS / Linux 通用），可在任意工作目录运行（脚本内部自动定位自身目录），
可在任意一台联网电脑上直接执行。

## 0. 工作流总览

1. 明确用户本次需求落在哪个模块（可多选）：
   - 大盘/指数行情 → 模块 1
   - 法国财经新闻 → 模块 2
   - 个股分析/估值 → 模块 3
   - 选股/高股息/组合 → 模块 4
   - 后市/趋势研判 → 模块 5（通常需结合模块 1+3 数据）
2. 需要行情数据时先运行脚本（见"脚本速查"），**不要凭记忆编造行情数字**。
3. 需要新闻时用通用搜索并行检索法语关键词（见 `references/data-sources.md` 3.2）。
4. 按模块工作流产出报告，遵循文末"输出纪律"；需要可视化 HTML 报告时，
   用 `build_report.py` 生成（见 §1 与 §7）。

## 1. 脚本速查（可在任意工作目录运行）

```bash
# 大盘 + 默认关注个股快照（含 PE/PB/股息率/市值/目标价）
python <skill>/scripts/fetch_market_snapshot.py

# 只看指数
python <skill>/scripts/fetch_market_snapshot.py --indices-only

# 自定义个股（逗号分隔）
python <skill>/scripts/fetch_market_snapshot.py --tickers AIR.PA,MC.PA,TTE.PA

# 单只标的历史 + 技术指标（MA/RSI/MACD/区间表现/信号）
python <skill>/scripts/fetch_history.py AIR.PA

# 指数技术面
python <skill>/scripts/fetch_history.py "^FCHI"

# CAC 40 全成分股股息率排行（TOP10 优先，40 只全覆盖）
python <skill>/scripts/fetch_dividend_ranking.py

# 候选股票池增长/估值数据（选股与组合建模用）
python <skill>/scripts/fetch_growth_universe.py --print

# 生成 HTML 监测报告（单文件，含 ECharts 图表）
#   数据目录需包含：watchlist_data.json / dividend_ranking.json / growth_universe.json
python <skill>/scripts/fetch_market_snapshot.py --json > watchlist_data.json
python <skill>/scripts/fetch_dividend_ranking.py --json > dividend_ranking.json
python <skill>/scripts/fetch_growth_universe.py --out growth_universe.json
python <skill>/scripts/build_report.py --data-dir . --date 2026-08-28 --out 法国股市监测报告.html

# 所有脚本支持 --json 输出结构化数据，便于组织报告
```

- `<skill>` 指本 Skill 所在目录；脚本自动定位同目录 `yahoo_data.py`，无需 `cd`。
- 脚本依赖 Python 3 标准库，无需安装第三方包；Windows/macOS/Linux 通用。
- 完整接口与字段说明见 `references/data-sources.md`。
- 行情抓取失败时：重试一次；仍失败则用搜索交叉验证，并在报告注明数据缺失原因。
- `build_report.py` 说明：
  - CAC 40 一年走势图数据默认实时抓取（联网），断网时自动回退读取 `cac40_history.json`；
  - 新闻/后市情景/推荐理由为内置模板，可用 `--content-json` 传入自定义内容覆盖（结构见脚本文末示例）。

## 2. 模块 1：大盘监测

1. 运行 `fetch_market_snapshot.py --indices-only`，取 CAC 40 / SBF 120 / CAC Next 20 点位与涨跌。
2. 运行 `fetch_history.py "^FCHI"` 取 CAC 40 技术面（MA/RSI/MACD/52周高低/区间表现）。
3. 输出内容：
   - 三大指数点位、当日涨跌、52 周高低
   - CAC 40 近期区间表现（1周/1月/3月/6月/1年/年初至今）与技术信号
   - 一句话市场综述（结合新闻面，如宏观/板块驱动）

注意：`^SBF120` 历史数据稀疏，涨跌幅可能 N/A，属数据源限制，如实说明即可。

## 3. 模块 2：财经新闻

1. 用通用搜索并行检索，关键词建议（法语优先）：
   - `CAC 40` / `Bourse de Paris` + 今日/本周
   - `Les Échos` 或具体媒体站点：`site:lesechos.fr`
   - 具体公司：`{公司法语名} résultats` / `{公司} dividende` / `{公司} objectif de cours`
   - 宏观：`BCE taux` / `inflation zone euro` / `OAT France`
2. 筛选近 1~3 天的重要新闻（公司业绩、并购、宏观、政策、指数异动）。
3. 用 `web_fetch` 精读关键文章，做**中文摘要**，每条标注来源 URL 与时间。
4. 输出：按重要度排序的新闻列表（每条含：一句话要点 + 对市场/个股的潜在影响）。
5. 完整媒体清单见 `references/data-sources.md` 3.1。

## 4. 模块 3：个股分析估值

1. 快照估值：`fetch_market_snapshot.py --tickers 代码`，取 PE(滚/预)/PB/股息率/市值/目标价/评级。
2. 技术面：`fetch_history.py 代码`，取区间表现与技术信号。
3. 基本面补充：搜索公司最新财报/业绩会要点、行业动态；必要时用 `web_fetch` 精读。
4. 估值测算：按 `references/valuation-methods.md` 方法给出**可复算的估值区间**
   （相对估值 + 适合时加 DCF/股息折现），标出关键假设。
5. 输出单股报告，模板见下：

```
### [股票中文名]（代码）—— 数据截至 YYYY-MM-DD
- 现价 / 当日涨跌 / 52周区间 / 市值
- 估值：PE(滚) x / PE(预) x / PB x / 股息率 x%（对照自身历史区间与同业）
- 基本面要点：成长性 / 盈利质量 / 股东回报 / 风险（2~4 条）
- 估值区间：下限–基准–上限（欧元），相对现价上行/下行空间
- 技术面：趋势信号 + 关键支撑/压力
- 结论：低估/合理/高估 + 一句话理由 + 风险提示
```

## 5. 模块 4：高收益选股与投资组合

用于"哪些法国个股值得关注 / 高股息 / 高收益推荐 / 帮我建个组合"类需求。

1. 抓取候选池增长/估值数据：
   `fetch_growth_universe.py --print`（默认 32 只覆盖各板块的候选池；可用 `--tickers` 自定义）。
2. 计算**预期年化收益（三档情景）**：`预期年化 = 股息率 + (分析师目标价 − 现价)/现价`
   （12 个月共识隐含收益口径；目标价/评级来自 Yahoo 分析师共识，见 `references/data-sources.md`）。
   - **悲观** `exp_pessimistic`：股息率 + (最低目标价 − 现价)/现价
   - **中性（基准）** `exp_base`：股息率 + (平均目标价 − 现价)/现价
   - **乐观** `exp_optimistic`：股息率 + (最高目标价 − 现价)/现价
3. 筛选逻辑：按"中性预期年化收益 + 盈利增速交叉验证 + 行业分散 + 质量（ROE/利润率）"综合排序；
   避免单一板块扎堆；周期股（如汽车/钢铁）增速失真时优先用目标价上行作为排序依据。
4. 输出（每只必带推荐理由与风险提示）：
   - 高收益推荐清单：排名靠前的个股，附推荐理由（成长逻辑 + 风险 + 定位），
     并给三档预期年化（悲观/中性/乐观）区间；
   - 投资组合：最多 5 只、等权或按风险偏好加权，覆盖 ≥4 个不同行业；
   - 组合预期年化收益汇总（等权即各指标的算术平均），同样给出三档区间。

## 6. 模块 5：后市分析

按"宏观 → 资金/情绪 → 结构 → 情景"四步（详见 `references/valuation-methods.md` 第 5 节）：
1. 宏观：ECB 利率、通胀、法国/欧元区财政与政治、欧元走势。
2. 市场面：CAC 40 技术趋势、板块轮动、新闻驱动、波动水平。
3. 结构机会：当前宏观下受益板块与个股（如降息利好高股息、电气化/AI 电力链等）。
4. **必给三档情景**：基准 / 乐观 / 悲观，各自列出触发条件、目标点位区间与可观察的
   确认/证伪信号。

## 7. 综合报告模板（多模块组合时）

```
# 法国股市监测报告（YYYY-MM-DD）

## 一、市场总览
[三大指数点位/涨跌 + CAC 40 技术面 + 一句话综述]

## 二、重要财经新闻（近 1~3 天）
[按重要度排序，每条：要点 + 影响 + 来源]

## 三、个股观察（可选，按需）
[每个标的按模块 3 模板；含股息率 TOP10 时可单列]

## 四、高收益个股推荐（可选）
[按模块 4，每只附推荐理由与风险提示]

## 五、投资组合（可选）
[组合构成、权重、预期年化汇总、构建逻辑]

## 六、后市研判
[宏观/资金/结构 + 三档情景 + 关键点位]

## 七、风险提示与数据说明
[数据截至日期、口径说明；不构成投资建议]
```

**生成 HTML 版**：数据准备齐后运行
`python <skill>/scripts/build_report.py --data-dir <数据目录> --date YYYY-MM-DD --out report.html`
（新闻/情景/推荐理由如需定制，先写好 JSON 再 `--content-json` 传入；走势图自动实时抓取）。

## 8. 输出纪律

- **数据必须有来源**：行情来自脚本抓取，新闻来自搜索/原文；每个数字注明口径与日期。
- **区分事实与判断**：客观数据客观呈现，主观结论标明"判断"。
- **估值可复算**：列出关键假设（WACC、增长率、倍数、股息），不出现不可核验的估值。
- **不编造**：取不到的字段标 N/A 或说明原因，绝不臆造行情/新闻。
- **预期年化收益是模型估算**：基于股息率 + 分析师目标价隐含上行，**非收益承诺**，
  目标价会随基本面/宏观调整；涉及具体投资标的时附"信息仅供参考，不构成投资建议"。

## 9. 参考文件

- `references/data-sources.md` —— 数据接口、字段、媒体清单、搜索策略
- `references/stock-universe.md` —— 指数与个股代码表、行业分组
- `references/valuation-methods.md` —— 估值方法论、选股模型、后市分析框架
- `scripts/build_report.py` —— HTML 报告生成器（数据契约见其 docstring，含 --content-json 示例）
