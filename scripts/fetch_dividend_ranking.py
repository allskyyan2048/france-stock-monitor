# -*- coding: utf-8 -*-
"""CAC 40（或其他股票池）股息率排行：找出股息率最高的成分股。

功能：
  - 输入股票池（默认 CAC 40 全部 40 只），抓取每只的股息率/PE/价格/涨跌
  - 按股息率降序输出，帮助筛选"高股息"标的

用法：
  python fetch_dividend_ranking.py                       # CAC 40 全成分股排行
  python fetch_dividend_ranking.py --top 10              # 只看前 10
  python fetch_dividend_ranking.py --tickers AIR.PA,MC.PA --json

退出码：0=成功；1=全部失败；2=部分失败。
"""
import argparse
import json
import os
import sys

# 保证从任意工作目录运行都能导入同目录的 yahoo_data
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yahoo_data as yd

# CAC 40 全部成分股（Yahoo 代码，数据源：豆包合作数据库 2026-08-27 名单）
CAC40_TICKERS = [
    'AIR.PA', 'ACA.PA', 'AI.PA', 'AC.PA', 'BN.PA', 'BNP.PA', 'BVI.PA', 'CA.PA',
    'CAP.PA', 'CS.PA', 'DG.PA', 'DSY.PA', 'EL.PA', 'EN.PA', 'ENGI.PA', 'ENX.PA',
    'ERF.PA', 'FGR.PA', 'GLE.PA', 'HO.PA', 'KER.PA', 'LR.PA', 'MC.PA', 'ML.PA',
    'MT.PA', 'ORA.PA', 'OR.PA', 'PUB.PA', 'RI.PA', 'RMS.PA', 'RNO.PA', 'SAF.PA',
    'SAN.PA', 'SGO.PA', 'STLAP.PA', 'STMPA.PA', 'SU.PA', 'TTE.PA', 'URW.PA', 'VIE.PA',
]

CN_NAMES = {
    'AIR.PA': '空客', 'ACA.PA': '农业信贷', 'AI.PA': '液化空气', 'AC.PA': '雅高',
    'BN.PA': '达能', 'BNP.PA': '法巴银行', 'BVI.PA': '必维检验', 'CA.PA': '家乐福',
    'CAP.PA': '凯捷', 'CS.PA': '安盛', 'DG.PA': '万喜', 'DSY.PA': '达索系统',
    'EL.PA': '依视路陆逊梯卡', 'EN.PA': '布依格', 'ENGI.PA': 'Engie', 'ENX.PA': '泛欧交易所',
    'ERF.PA': '欧陆科技', 'FGR.PA': '埃法日', 'GLE.PA': '法兴银行', 'HO.PA': '泰雷兹',
    'KER.PA': '开云', 'LR.PA': '罗格朗', 'MC.PA': 'LVMH', 'ML.PA': '米其林',
    'MT.PA': '安赛乐米塔尔', 'ORA.PA': 'Orange', 'OR.PA': '欧莱雅', 'PUB.PA': '阳狮',
    'RI.PA': '保乐力加', 'RMS.PA': '爱马仕', 'RNO.PA': '雷诺', 'SAF.PA': '赛峰',
    'SAN.PA': '赛诺菲', 'SGO.PA': '圣戈班', 'STLAP.PA': 'Stellantis', 'STMPA.PA': '意法半导体',
    'SU.PA': '施耐德电气', 'TTE.PA': '道达尔能源', 'URW.PA': 'URW', 'VIE.PA': '威立雅',
}


def build_row(ticker, crumb):
    """抓取单只股票的股息率与基本行情。"""
    c = yd.fetch_chart(ticker, rng='1y', interval='1d')
    meta = c['meta']
    closes = [x for x in c['close'] if x is not None]
    price = closes[-1] if closes else None
    prev = closes[-2] if len(closes) >= 2 else None
    change = (price - prev) if (price is not None and prev) else None
    chg_pct = (change / prev * 100) if change is not None and prev else None

    q = yd.fetch_quote_summary(ticker, crumb=crumb)
    sd, dks, pd = q.get('summaryDetail', {}), q.get('defaultKeyStatistics', {}), q.get('price', {})
    div_yield = yd.deep_get(sd, 'dividendYield') or yd.deep_get(dks, 'dividendYield')
    return {
        'ticker': ticker,
        'name': CN_NAMES.get(ticker, meta.get('shortName') or meta.get('longName') or ticker),
        'price': price,
        'change_pct': chg_pct,
        'div_yield': div_yield,          # 小数，如 0.057 = 5.7%
        'pe_trailing': yd.deep_get(sd, 'trailingPE'),
        'pe_forward': yd.deep_get(sd, 'forwardPE'),
        'pb': yd.deep_get(sd, 'priceToBook'),
        'market_cap': yd.deep_get(pd, 'marketCap'),
    }


def _setup_stdout():
    """Windows 控制台默认非 UTF-8，强制 UTF-8 输出避免中文报错。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:  # noqa: BLE001
            pass


def main():
    _setup_stdout()
    ap = argparse.ArgumentParser(description='CAC 40 股息率排行')
    ap.add_argument('--tickers', help='逗号分隔自定义股票池')
    ap.add_argument('--top', type=int, default=0, help='只输出前 N 名，0=全部')
    ap.add_argument('--json', action='store_true', help='输出 JSON')
    args = ap.parse_args()

    tickers = args.tickers.split(',') if args.tickers else CAC40_TICKERS
    crumb = yd.fetch_crumb()
    rows, errors = [], []
    for t in tickers:
        try:
            rows.append(build_row(t, crumb))
        except Exception as e:  # noqa: BLE001
            errors.append(f'{t}: {e}')
    # 股息率降序，缺数据排最后
    rows.sort(key=lambda r: (r['div_yield'] is not None, r['div_yield']), reverse=True)
    if args.top > 0:
        rows = rows[:args.top]

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(f'\n=== 股息率排行（共 {len(rows)} 只）===')
        print(f'{"排名":<4}{"股票":<16}{"最新":>9}{"涨跌%":>8}{"股息率":>8}{"PE(滚)":>8}{"PE(预)":>8}{"PB":>7}{"市值":>10}')
        for i, r in enumerate(rows, 1):
            def fmt(v, nd=2, suffix=''):
                return f'{v:.{nd}f}{suffix}' if v is not None else 'N/A'
            print(f'{i:<4}{r["name"]:<16}'
                  f'{fmt(r["price"]):>9}'
                  f'{fmt(r["change_pct"], 2, "%"):>8}'
                  f'{yd.format_pct(r["div_yield"]):>8}'
                  f'{fmt(r["pe_trailing"], 1):>8}'
                  f'{fmt(r["pe_forward"], 1):>8}'
                  f'{fmt(r["pb"], 1):>7}'
                  f'{yd.format_money(r["market_cap"]):>10}')
        for e in errors:
            print(f'[失败] {e}', file=sys.stderr)

    if len(errors) == len(tickers):
        return 1
    if errors:
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
