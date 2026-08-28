# -*- coding: utf-8 -*-
"""法国股市行情快照：指数 + 个股的当前行情与估值指标。

功能：
  - 指数：CAC 40 / SBF 120 / CAC Next 20 最新点位、涨跌、涨跌幅、52周高低
  - 个股：最新价、涨跌、PE(滚动/预期)、PB、股息率、市值、52周高低、分析师目标价与评级

用法：
  python fetch_market_snapshot.py                          # 指数 + 默认关注列表
  python fetch_market_snapshot.py --tickers AIR.PA,MC.PA   # 自定义个股
  python fetch_market_snapshot.py --indices-only           # 仅指数
  python fetch_market_snapshot.py --json                   # 输出 JSON（供程序解析）

退出码：0=成功；1=全部失败；2=部分失败（仍会打印成功的部分）。
"""
import argparse
import json
import os
import sys

# 保证从任意工作目录运行都能导入同目录的 yahoo_data
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yahoo_data as yd

# 默认指数
DEFAULT_INDICES = ['^FCHI', '^SBF120', '^CN20']
# 默认关注个股（CAC 40 中代表性标的，可随时用 --tickers 覆盖）
DEFAULT_WATCHLIST = [
    'AIR.PA',    # Airbus
    'MC.PA',     # LVMH
    'OR.PA',     # L'Oréal
    'TTE.PA',    # TotalEnergies
    'SAN.PA',    # Sanofi
    'SAF.PA',    # Safran
    'SU.PA',     # Schneider Electric
    'AI.PA',     # Air Liquide
    'BNP.PA',    # BNP Paribas
    'CS.PA',     # AXA
    'DG.PA',     # Vinci
    'RI.PA',     # Pernod Ricard
]

# 常用中文名映射
CN_NAMES = {
    '^FCHI': 'CAC 40', '^SBF120': 'SBF 120', '^CN20': 'CAC Next 20',
    'AIR.PA': '空客', 'MC.PA': 'LVMH', 'OR.PA': '欧莱雅', 'TTE.PA': '道达尔能源',
    'SAN.PA': '赛诺菲', 'SAF.PA': '赛峰', 'SU.PA': '施耐德电气', 'AI.PA': '液化空气',
    'BNP.PA': '法国巴黎银行', 'CS.PA': '安盛', 'DG.PA': '万喜', 'RI.PA': '保乐力加',
    'KER.PA': '开云', 'AC.PA': '雅高', 'GLE.PA': '法兴银行', 'ACA.PA': '法国农业信贷',
    'BN.PA': '达能', 'CA.PA': '家乐福', 'ORA.PA': 'Orange', 'EN.PA': '布依格',
    'ENGI.PA': 'Engie', 'VIE.PA': '威立雅', 'URW.PA': '尤尼百-洛当科', 'STLAP.PA': 'Stellantis',
    'CAP.PA': '凯捷', 'DSY.PA': '达索系统', 'EL.PA': '爱马仕', 'ML.PA': '米其林',
    'ATO.PA': 'Atos', 'PUB.PA': '阳狮', 'SGO.PA': '圣戈班', 'LR.PA': '罗格朗',
    'BB.PA': '法国巴黎银行(旧)', 'RNO.PA': '雷诺', 'AM.PA': '达梭航宇', 'VIV.PA': '威望迪',
    'GET.PA': 'Getlink', 'SW.PA': '苏伊士(旧)', 'HO.PA': '泰雷兹', 'FR.PA': '法国电信(旧)',
}


def _safe_float(x):
    try:
        return float(x) if x is not None else None
    except (TypeError, ValueError):
        return None


def build_index_row(ticker):
    """指数行：只用 chart 接口（快、无需 crumb）。"""
    c = yd.fetch_chart(ticker, rng='1y', interval='1d')
    meta = c['meta']
    closes = [x for x in c['close'] if x is not None]
    # 注意：chartPreviousClose 字段不可靠，前收价一律取收盘序列倒数第二根
    price = closes[-1] if closes else _safe_float(meta.get('regularMarketPrice'))
    prev = closes[-2] if len(closes) >= 2 else None
    change = (price - prev) if (price is not None and prev) else None
    chg_pct = (change / prev * 100) if change is not None and prev else None
    high52 = _safe_float(meta.get('fiftyTwoWeekHigh'))
    low52 = _safe_float(meta.get('fiftyTwoWeekLow'))
    return {
        'ticker': ticker,
        'name': CN_NAMES.get(ticker, meta.get('shortName') or meta.get('longName') or ticker),
        'currency': meta.get('currency'),
        'price': price,
        'change': change,
        'change_pct': chg_pct,
        'high52': high52,
        'low52': low52,
    }


def build_stock_row(ticker):
    """个股行：chart(行情) + quoteSummary(估值)。"""
    c = yd.fetch_chart(ticker, rng='1y', interval='1d')
    meta = c['meta']
    closes = [x for x in c['close'] if x is not None]
    price = closes[-1] if closes else _safe_float(meta.get('regularMarketPrice'))
    prev = closes[-2] if len(closes) >= 2 else None
    change = (price - prev) if (price is not None and prev) else None
    chg_pct = (change / prev * 100) if change is not None and prev else None

    q = yd.fetch_quote_summary(ticker)
    sd, dks, fd, pd = q.get('summaryDetail', {}), q.get('defaultKeyStatistics', {}), q.get('financialData', {}), q.get('price', {})
    row = {
        'ticker': ticker,
        'name': CN_NAMES.get(ticker, meta.get('shortName') or meta.get('longName') or ticker),
        'currency': meta.get('currency'),
        'price': price,
        'change': change,
        'change_pct': chg_pct,
        'high52': _safe_float(yd.deep_get(sd, 'fiftyTwoWeekHigh')) or _safe_float(meta.get('fiftyTwoWeekHigh')),
        'low52': _safe_float(yd.deep_get(sd, 'fiftyTwoWeekLow')) or _safe_float(meta.get('fiftyTwoWeekLow')),
        'market_cap': yd.deep_get(pd, 'marketCap') or yd.deep_get(dks, 'marketCap'),
        'pe_trailing': yd.deep_get(sd, 'trailingPE'),
        'pe_forward': yd.deep_get(sd, 'forwardPE'),
        'pb': yd.deep_get(sd, 'priceToBook') or yd.deep_get(dks, 'priceToBook'),
        'div_yield': yd.deep_get(sd, 'dividendYield') or yd.deep_get(dks, 'dividendYield'),
        'beta': yd.deep_get(sd, 'beta'),
        'eps_trailing': yd.deep_get(dks, 'trailingEps'),
        'eps_forward': yd.deep_get(dks, 'forwardEps'),
        'target_mean': yd.deep_get(fd, 'targetMeanPrice'),
        'target_high': yd.deep_get(fd, 'targetHighPrice'),
        'target_low': yd.deep_get(fd, 'targetLowPrice'),
        'recommendation': yd.deep_get(fd, 'recommendationKey'),
        'analyst_count': yd.deep_get(fd, 'numberOfAnalystOpinions'),
        'free_cashflow': yd.deep_get(fd, 'freeCashflow'),
        'revenue_growth': yd.deep_get(fd, 'revenueGrowth'),
        'earnings_growth': yd.deep_get(fd, 'earningsGrowth'),
    }
    return row


def _fmt(x, nd=2, suffix=''):
    return f'{x:.{nd}f}{suffix}' if x is not None else 'N/A'


def _fmt_big(x):
    return yd.format_money(x)


def print_index_table(rows):
    print('\n=== 法国大盘指数 ===')
    print(f'{"指数":<16}{"最新":>10}{"涨跌":>10}{"涨跌幅":>9}{"52周高":>11}{"52周低":>11}')
    for r in rows:
        print(f'{r["name"]:<16}{_fmt(r["price"]):>10}{_fmt(r["change"],3):>10}{_fmt(r["change_pct"],2,"%"):>9}'
              f'{_fmt(r["high52"]):>11}{_fmt(r["low52"]):>11}')


def print_stock_table(rows):
    print('\n=== 个股行情与估值 ===')
    print(f'{"股票":<16}{"最新":>9}{"涨跌%":>8}{"PE(滚)":>8}{"PE(预)":>8}{"PB":>7}{"股息率":>8}'
          f'{"市值":>10}{"目标价":>9}{"评级":>9}')
    for r in rows:
        rec = r['recommendation'] or 'N/A'
        print(f'{r["name"]:<16}{_fmt(r["price"]):>9}{_fmt(r["change_pct"],2,"%"):>8}'
              f'{_fmt(r["pe_trailing"]):>8}{_fmt(r["pe_forward"]):>8}{_fmt(r["pb"]):>7}'
              f'{yd.format_pct(r["div_yield"]):>8}{_fmt_big(r["market_cap"]):>10}'
              f'{_fmt(r["target_mean"]):>9}{rec:>9}')


def _setup_stdout():
    """Windows 控制台默认非 UTF-8，强制 UTF-8 输出避免中文报错。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:  # noqa: BLE001 - 不支持 reconfigure 的环境忽略
            pass


def main():
    _setup_stdout()
    ap = argparse.ArgumentParser(description='法国股市行情快照')
    ap.add_argument('--tickers', help='逗号分隔的个股代码，覆盖默认关注列表')
    ap.add_argument('--indices-only', action='store_true', help='仅输出指数')
    ap.add_argument('--stocks-only', action='store_true', help='仅输出个股')
    ap.add_argument('--json', action='store_true', help='输出 JSON')
    args = ap.parse_args()

    indices = [] if args.stocks_only else DEFAULT_INDICES
    stocks = [] if args.indices_only else (args.tickers.split(',') if args.tickers else DEFAULT_WATCHLIST)

    out = {'indices': [], 'stocks': []}
    errors = []
    for t in indices:
        try:
            out['indices'].append(build_index_row(t))
        except Exception as e:  # noqa: BLE001
            errors.append(f'{t}: {e}')
    for t in stocks:
        try:
            out['stocks'].append(build_stock_row(t))
        except Exception as e:  # noqa: BLE001
            errors.append(f'{t}: {e}')

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        if out['indices']:
            print_index_table(out['indices'])
        if out['stocks']:
            print_stock_table(out['stocks'])
        for e in errors:
            print(f'[失败] {e}', file=sys.stderr)

    if len(errors) == (len(indices) + len(stocks)) and (indices or stocks):
        return 1
    if errors:
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
