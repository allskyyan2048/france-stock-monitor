# France Stock Monitor（法国股市监测与分析）

[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![No Dependencies](https://img.shields.io/badge/dependencies-none-orange.svg)]()

面向法国股市（Euronext Paris）的一站式监测与分析系统：**大盘监测 → 财经新闻 → 个股分析估值 → 高收益选股/投资组合 → 后市分析**。所有行情与估值数据来自 Yahoo Finance 公开接口（免 API Key），新闻用网络搜索补充，最终可产出中文监测报告。

> ⚠️ **免责声明**：本项目仅供信息与研究参考，**不构成任何投资建议**。市场有风险，投资需谨慎。

---

## ✨ 功能特性

| 模块 | 能力 | 脚本 |
|---|---|---|
| 大盘监测 | CAC 40 / SBF 120 / CAC Next 20 点位、涨跌、52 周高低 | `fetch_market_snapshot.py` |
| 技术分析 | 区间表现、MA20/50/200、RSI、MACD、支撑/压力、信号 | `fetch_history.py` |
| 个股估值 | PE(滚/预)、PB、股息率、市值、分析师目标价与评级 | `fetch_market_snapshot.py` |
| 股息排行 | CAC 40 全成分股股息率排序（TOP10 优先） | `fetch_dividend_ranking.py` |
| 选股/组合 | 候选池增长/估值数据 → 高收益推荐 + 组合构建建模 | `fetch_growth_universe.py` |
| 财经新闻 | 权威法语媒体清单 + 搜索策略（见 references） | —（代理搜索） |

## 🚀 环境要求（可在任何电脑上运行）

- **Python 3.8+**（仅标准库，**无需 `pip install` 任何第三方包**）
- **Windows / macOS / Linux** 全平台通用
- 需要**联网**访问 `query1.finance.yahoo.com`（行情）与 `fc.yahoo.com`（crumb 认证）
- 脚本不依赖任何固定路径，可在**任意工作目录**运行（自动定位同目录 `yahoo_data.py`）

## 📦 安装

### 方式一：作为豆包（Doubao）Skill 安装

将本仓库 `france-stock-monitor` 文件夹放入豆包 Agent 的 Skill 目录（如
`<工作区>/.user_skills/`），AI 即可按 `SKILL.md` 中的流程调用。

### 方式二：独立命令行使用

无需安装，克隆后直接运行：

```bash
git clone https://github.com/<your-name>/france-stock-monitor.git
cd france-stock-monitor

# 大盘 + 默认关注个股快照
python scripts/fetch_market_snapshot.py

# 只看指数
python scripts/fetch_market_snapshot.py --indices-only

# 自定义个股（逗号分隔）
python scripts/fetch_market_snapshot.py --tickers AIR.PA,MC.PA,TTE.PA

# 单只标的历史 + 技术指标
python scripts/fetch_history.py AIR.PA

# 指数技术面
python scripts/fetch_history.py "^FCHI"

# CAC 40 股息率排行
python scripts/fetch_dividend_ranking.py

# 候选股票池增长/估值数据（选股建模）
python scripts/fetch_growth_universe.py --print
```

所有脚本支持 `--json` 输出结构化数据，便于程序化解析与报告生成。

## 📂 目录结构

```
france-stock-monitor/
├── SKILL.md                      # Skill 主入口（工作流说明）
├── scripts/                      # 可执行脚本（标准库，跨平台）
│   ├── yahoo_data.py             #   数据访问层（chart / quoteSummary / crumb）
│   ├── fetch_market_snapshot.py  #   大盘+个股快照
│   ├── fetch_history.py          #   历史行情+技术指标
│   ├── fetch_dividend_ranking.py #   CAC 40 股息率排行
│   └── fetch_growth_universe.py  #   候选池增长/估值数据
├── references/                   # 领域知识（按需加载）
│   ├── data-sources.md           #   数据接口、字段、媒体清单
│   ├── stock-universe.md         #   指数/个股代码表、行业分组
│   └── valuation-methods.md      #   估值方法论、选股模型、后市框架
└── examples/                     # 真实数据示例输出
    ├── sample_snapshot.txt
    └── sample_history.txt
```

## 🛠 数据来源与口径

- **行情/估值**：Yahoo Finance 公开接口（`v8/finance/chart` 免认证；`v10/finance/quoteSummary` 需 crumb 认证，已封装自动获取）
- **历史价格**：未复权收盘价（技术分析口径）；前收价取收盘序列倒数第二根（`chartPreviousClose` 不可靠）
- **股息率**：返回值为小数（如 `0.0157` = 1.57%），脚本已统一口径
- **选股模型**：`预期年化收益 = 股息率 + (分析师平均目标价 − 现价)/现价`（详见 `references/valuation-methods.md` §4）
- **已知限制**：`^SBF120` 历史数据稀疏，涨跌幅可能 N/A；部分字段（增速/目标价）个别标的缺省

## 📖 使用 Skill 方式（给 AI Agent）

1. 把 `france-stock-monitor` 文件夹放入 `.user_skills/`；
2. 触发关键词：法国股市 / CAC 40 / 巴黎股市 / 法国个股估值 / 法国财经新闻 / 法国市场后市 / 高股息选股 等；
3. Agent 按 `SKILL.md` 的模块工作流执行（脚本 → 新闻搜索 → 报告输出）。

## 🤝 参与贡献

欢迎 Issue / PR。改进方向建议：
- 增加港股/美股等其他市场支持（脚本已通用化）
- 补充 Excel/HTML 报告模板
- 增加多市场对比、技术指标扩展

## 📄 License

[MIT](LICENSE)
