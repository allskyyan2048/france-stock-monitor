# 数据源说明（Data Sources）

本 Skill 的行情与估值数据统一来自 Yahoo Finance 的公开接口（无需 API Key），
新闻与基本面事件用通用网络搜索补充。本文档说明各数据通道的用法。

---

## 1. 行情与估值：Yahoo Finance

### 1.1 代码规则（Euronext Paris）

- **法国个股**：公司代码 + `.PA` 后缀，例如
  - Airbus → `AIR.PA`
  - LVMH → `MC.PA`
  - TotalEnergies → `TTE.PA`
  - Sanofi → `SAN.PA`
- **指数**：
  - CAC 40 → `^FCHI`
  - SBF 120 → `^SBF120`
  - CAC Next 20 → `^CN20`
- 完整代码清单见 `stock-universe.md`。

### 1.2 两个接口

| 接口 | 用途 | 认证 |
|---|---|---|
| `v8/finance/chart/{ticker}` | OHLCV 历史行情、实时价、52周高低（meta 字段） | 无需 |
| `v10/finance/quoteSummary/{ticker}` | PE/PB/股息率/市值/每股收益/分析师目标价与评级/现金流等 | 需 crumb |

crumb 认证流程已封装在 `scripts/yahoo_data.py::fetch_crumb()`：
先访问 `fc.yahoo.com` 种下 cookie（页面 404 属正常），再取 `/v1/test/getcrumb`。
若返回 401，多为缺少 cookie 上下文或触发风控，脚本已内置重试；连续失败时先停 2~5 秒再试。

### 1.3 估值字段说明（quoteSummary 内取值）

| 指标 | 所在模块 / 字段 | 备注 |
|---|---|---|
| PE（滚动） | summaryDetail.trailingPE | 已实现 EPS 口径 |
| PE（预期） | summaryDetail.forwardPE | 下一年 |
| 市净率 PB | summaryDetail.priceToBook | |
| 股息率 | summaryDetail.dividendYield | **返回值为小数**，如 0.0157 = 1.57% |
| 市值 | price.marketCap / defaultKeyStatistics.marketCap | |
| Beta | summaryDetail.beta | 相对市场波动 |
| 滚动/预期 EPS | defaultKeyStatistics.trailingEps / forwardEps | |
| 分析师目标价 | financialData.targetMeanPrice / targetHighPrice / targetLowPrice | |
| 分析师评级 | financialData.recommendationKey（buy / strong_buy / hold…） | |
| 分析师数量 | financialData.numberOfAnalystOpinions | |
| 自由现金流 | financialData.freeCashflow | |
| 收入/盈利增速 | financialData.revenueGrowth / earningsGrowth | 返回值为小数 |
| 净资产收益率 ROE | defaultKeyStatistics.returnOnEquity | 返回值为小数 |
| 净利润率 | financialData.profitMargins | 返回值为小数 |

字段为 `{raw, fmt}` 结构，脚本已通过 `yahoo_data.deep_get()` 自动取 raw。
注意：部分字段可能为空（尤其数据源覆盖不足的标的），报告中应标注 N/A 而非臆测。

### 1.4 选股与组合建模（fetch_growth_universe.py）

`scripts/fetch_growth_universe.py` 对候选池（默认 32 只、覆盖各板块）批量抓取
`financialData` 全字段（盈利/收入增速、利润率、现金流、目标价、评级）与估值指标，
输出 `growth_universe.json`，供"高收益推荐 / 投资组合"模块建模。

**预期年化收益模型（三档情景）**（口径，详见 `valuation-methods.md` 第 4 节）：

```
预期年化收益 = 股息率(dividendYield) + (分析师目标价 − 现价)/现价
```

目标价取分析师共识三档，对应三档预期年化（脚本输出 exp_pessimistic / exp_base / exp_optimistic）：
- 悲观 = 最低目标价 targetLowPrice 隐含上行
- 中性（基准）= 平均目标价 targetMeanPrice 隐含上行
- 乐观 = 最高目标价 targetHighPrice 隐含上行

选股时用"中性预期年化收益 + 盈利增速交叉验证 + 行业分散 + 质量（ROE/利润率）"综合排序，
并用三档区间反映目标价分歧。

---

## 2. 历史行情与技术指标

`scripts/fetch_history.py` 拉取 1 年日线并计算：
- 区间表现：1日/1周/1月/3月/6月/1年/年初至今（以自然年首个交易日为基准）
- MA20/MA50/MA200、RSI14、MACD（12/26/9）
- 52周高低、近3月支撑/压力位
- 综合技术信号（偏多/偏空/震荡）与依据

⚠️ 口径说明：
- `close` 为**未复权**收盘价（技术分析惯用）；`adjclose` 为除息调整价（用于总回报）。
- `chartPreviousClose` 字段不可靠，勿直接使用；前收价一律取收盘序列倒数第二根。
- 指数 `^SBF120` 在 Yahoo 上历史数据极稀疏（常只有 1 根K线），涨跌幅会显示 N/A，属数据源限制，可改用 CAC 40 / CAC Next 20 观察或说明原因。

---

## 3. 财经新闻

### 3.1 权威法语财经媒体（按优先级）

| 媒体 | 网址 | 定位 |
|---|---|---|
| Les Échos | lesechos.fr | 法国第一财经日报，宏观/企业深度 |
| Le Figaro Économie | lefigaro.fr/economie | 综合财经与政治经济 |
| Boursier.com | boursier.com | 行情/快讯/个股评论 |
| Zonebourse | zonebourse.com | 个股数据与分析师观点聚合 |
| Boursorama | boursorama.com | 银行系财经门户，行情快讯 |
| Investing.com FR | fr.investing.com | 全球+法国行情新闻 |
| La Tribune | latribune.fr | 企业/工业/能源新闻 |
| Challenges | challenges.fr | 企业与企业家人物 |
| BFMTV Bourse | bfmtv.com/bourse | 快讯型 |
| Le Monde Économie | lemonde.fr/economie | 分析性报道 |
| ABC Bourse | abcbourse.com | 个股与股息信息 |
| Yahoo Finance France | fr.finance.yahoo.com | 聚合 |

### 3.2 新闻采集方式（推荐）

**不要**逐站抓取（页面结构多变、易被封），用通用搜索工具并行检索：
- 用法语关键词，如：`CAC 40 aujourd'hui` / `Bourse de Paris 今日` / `{公司名} résultats` /
  `{公司名} dividende 2026` / `{公司名} analystes objectif de cours`
- 限定时间：按"近 1~3 天"筛选，优先上市公司公告（résultats / communiqué）与宏观事件（BCE、inflation、OAT、政治）
- 命中关键文章后，用 `web_fetch` 精读原文要点，再做中文摘要并标注来源 URL

---

## 4. 其他基本面补充通道

- **财报与业绩**：优先用搜索定位公司官网投资者关系（Investor Relations）财报 PDF；Yahoo quoteSummary 提供 EPS/现金流/增速概览。
- **宏观数据**：ECB 利率决议、法国 CPI/PMI、OAT 国债收益率、EUR/USD —— 用搜索或财经数据源补充，纳入后市分析。
- **估值交叉验证**：可将本 Skill 计算的 PE/PB/股息率与 Zonebourse / Investing.com FR 页面比对，防止单源偏差。

## 5. 数据新鲜度与时效

- 行情数据默认反映最近交易日收盘（巴黎时间周一至周五 9:00–17:30 为交易时段，夏令时 9:00–17:30 / 冬令时 9:00–17:30，注意时区为 UTC+1/UTC+2）。
- 报告必须标注"数据截至日期"，避免把隔夜旧数据当最新。
- 长周末（如法国节假日）后首个交易日开盘前，最新数据可能仍为上一交易日收盘。
