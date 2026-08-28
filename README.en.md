# France Stock Monitor

[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![No Dependencies](https://img.shields.io/badge/dependencies-none-orange.svg)]()

An all-in-one monitoring and analysis system for the French stock market
(Euronext Paris): **Market Overview → Financial News → Stock Analysis & Valuation →
High-Yield Stock Selection / Portfolio → Market Outlook**. Market and valuation data
come from Yahoo Finance's public APIs (no API key required); news is gathered via web
search. Final output is a Chinese-language monitoring report.

> ⚠️ **Disclaimer**: For information and research purposes only. **Not investment advice.**
> Investing involves risk.

---

## ✨ Features

| Module | Capability | Script |
|---|---|---|
| Market overview | CAC 40 / SBF 120 / CAC Next 20 levels, change, 52-week range | `fetch_market_snapshot.py` |
| Technical analysis | Period returns, MA20/50/200, RSI, MACD, support/resistance, signal | `fetch_history.py` |
| Stock valuation | PE(trailing/forward), PB, dividend yield, market cap, analyst target & rating | `fetch_market_snapshot.py` |
| Dividend ranking | Dividend yield ranking across all CAC 40 constituents | `fetch_dividend_ranking.py` |
| Selection / portfolio | Growth & valuation data for a candidate universe → high-yield picks + portfolio | `fetch_growth_universe.py` |
| Financial news | Curated French financial media list + search strategy (see references) | — (agent search) |

## 🚀 Requirements (runs on any computer)

- **Python 3.8+** — standard library only, **no `pip install` of any third-party package**
- **Cross-platform**: Windows / macOS / Linux
- Requires **internet access** to `query1.finance.yahoo.com` (quotes) and `fc.yahoo.com` (crumb auth)
- No fixed paths — scripts auto-locate their own directory, so they run from **any working directory**

## 📦 Installation

### Option A: Install as a Doubao Agent Skill

Copy the `france-stock-monitor` folder into the Doubao agent's skill directory
(e.g. `<workspace>/.user_skills/`), and the AI will follow the workflow in `SKILL.md`.

### Option B: Standalone CLI (no install needed)

```bash
git clone https://github.com/<your-name>/france-stock-monitor.git
cd france-stock-monitor

# Market snapshot (indices + default watchlist)
python scripts/fetch_market_snapshot.py

# Indices only
python scripts/fetch_market_snapshot.py --indices-only

# Custom tickers (comma-separated)
python scripts/fetch_market_snapshot.py --tickers AIR.PA,MC.PA,TTE.PA

# History + technical indicators for one ticker
python scripts/fetch_history.py AIR.PA

# Index technicals
python scripts/fetch_history.py "^FCHI"

# CAC 40 dividend yield ranking
python scripts/fetch_dividend_ranking.py

# Candidate universe growth/valuation data (for stock selection)
python scripts/fetch_growth_universe.py --print
```

All scripts support `--json` for structured output, ready for programmatic parsing
and report generation.

## 📂 Repository Layout

```
france-stock-monitor/
├── SKILL.md                      # Skill entry point (workflow)
├── scripts/                      # Executable scripts (stdlib, cross-platform)
│   ├── yahoo_data.py             #   Data-access layer (chart / quoteSummary / crumb)
│   ├── fetch_market_snapshot.py  #   Index + stock snapshot
│   ├── fetch_history.py          #   Historical prices + technical indicators
│   ├── fetch_dividend_ranking.py #   CAC 40 dividend yield ranking
│   └── fetch_growth_universe.py  #   Candidate universe growth/valuation data
├── references/                   # Domain knowledge (loaded on demand)
│   ├── data-sources.md           #   API endpoints, fields, media list
│   ├── stock-universe.md         #   Index/stock tickers, sector groups
│   └── valuation-methods.md      #   Valuation methods, selection model, outlook framework
└── examples/                     # Sample outputs from real data
    ├── sample_snapshot.txt
    └── sample_history.txt
```

## 🛠 Data Source & Conventions

- **Quotes / valuation**: Yahoo Finance public APIs (`v8/finance/chart` no auth;
  `v10/finance/quoteSummary` requires a crumb, obtained automatically)
- **Historical prices**: unadjusted close (technical-analysis convention); previous close
  is taken from the second-to-last bar (`chartPreviousClose` is unreliable)
- **Dividend yield**: returned as a decimal (e.g. `0.0157` = 1.57%); scripts normalize it
- **Selection model**: `expected annual return = dividend yield + (analyst mean target − price) / price`
  (see `references/valuation-methods.md` §4)
- **Known limitations**: `^SBF120` has sparse history (N/A changes possible); some fields
  (growth / target) are missing for certain tickers

## 📖 Using as a Skill (for AI agents)

1. Place the `france-stock-monitor` folder in `.user_skills/`;
2. Trigger keywords: French stock market / CAC 40 / Paris bourse / French stock valuation /
   French financial news / French market outlook / high-dividend stock selection, etc.;
3. The agent follows the module workflow in `SKILL.md`
   (scripts → news search → report output).

## 🤝 Contributing

Issues and PRs welcome. Suggested improvements:
- Add support for other markets (HK / US) — the scripts are already generic
- Add Excel/HTML report templates
- Add multi-market comparisons and more technical indicators

## 📄 License

[MIT](LICENSE)
