# -*- coding: utf-8 -*-
"""抓取候选股票池的增长/估值数据，用于高收益选股与投资组合构建。

对每个候选股抓取：盈利增速、收入增速、ROE、利润率、分析师目标价/评级、股息率、PE 等。
并输出**三档预期年化收益**（口径 = 股息率 + 分析师目标价隐含上行）：
  - exp_pessimistic（悲观）  = 股息率 + (最低目标价 − 现价)/现价
  - exp_base（中性/基准）    = 股息率 + (平均目标价 − 现价)/现价
  - exp_optimistic（乐观）   = 股息率 + (最高目标价 − 现价)/现价
输出 growth_universe.json（默认写入当前工作目录，可用 --out 指定路径）。

用法（可在任意目录、任意平台运行，仅需 Python 3.8+，无第三方依赖）：
  python fetch_growth_universe.py                              # 默认候选池 → growth_universe.json
  python fetch_growth_universe.py --out /tmp/u.json            # 指定输出路径
  python fetch_growth_universe.py --tickers AIR.PA,MC.PA       # 自定义候选池（逗号分隔，行业标签=未知）
  python fetch_growth_universe.py --print                      # 同时在终端打印简要结果

退出码：0=全部成功；1=部分失败（仍输出成功部分）；2=全部失败。
"""
import argparse
import json
import os
import sys

# 保证从任意工作目录运行都能导入同目录的 yahoo_data
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import yahoo_data as yd

# 默认候选池：覆盖 CAC 40 主要板块（行业标签用于组合分散化）
CANDIDATES = [
    # (ticker, 行业)
    ('AIR.PA', '航空'), ('SAF.PA', '航空'), ('MC.PA', '奢侈品'), ('OR.PA', '奢侈品'),
    ('RMS.PA', '奢侈品'), ('KER.PA', '奢侈品'), ('SU.PA', '电气'), ('LR.PA', '电气'),
    ('AI.PA', '工业气体'), ('DG.PA', '基建'), ('SGO.PA', '建材'), ('BNP.PA', '银行'),
    ('GLE.PA', '银行'), ('ACA.PA', '银行'), ('CS.PA', '保险'), ('TTE.PA', '能源'),
    ('ENGI.PA', '公用'), ('VIE.PA', '公用'), ('EN.PA', '建筑'), ('SAN.PA', '医药'),
    ('RI.PA', '烈酒'), ('CA.PA', '零售'), ('ML.PA', '汽车零部'), ('STMPA.PA', '半导体'),
    ('CAP.PA', '咨询'), ('DSY.PA', '软件'), ('EL.PA', '光学'), ('ORA.PA', '电信'),
    ('RNO.PA', '汽车'), ('MT.PA', '钢铁'), ('BN.PA', '食品'), ('ENX.PA', '交易所'),
]

# 中文名映射（用于可读输出）
CN = {
    'AIR.PA': '空客', 'SAF.PA': '赛峰', 'MC.PA': 'LVMH', 'OR.PA': '欧莱雅',
    'RMS.PA': '爱马仕', 'KER.PA': '开云', 'SU.PA': '施耐德电气', 'LR.PA': '罗格朗',
    'AI.PA': '液化空气', 'DG.PA': '万喜', 'SGO.PA': '圣戈班', 'BNP.PA': '法巴银行',
    'GLE.PA': '法兴银行', 'ACA.PA': '农业信贷', 'CS.PA': '安盛', 'TTE.PA': '道达尔能源',
    'ENGI.PA': 'Engie', 'VIE.PA': '威立雅', 'EN.PA': '布依格', 'SAN.PA': '赛诺菲',
    'RI.PA': '保乐力加', 'CA.PA': '家乐福', 'ML.PA': '米其林', 'STMPA.PA': '意法半导体',
    'CAP.PA': '凯捷', 'DSY.PA': '达索系统', 'EL.PA': '依视路', 'ORA.PA': 'Orange',
    'RNO.PA': '雷诺', 'MT.PA': '安赛乐米塔尔', 'BN.PA': '达能', 'ENX.PA': '泛欧交易所',
}


def _setup_stdout():
    """Windows 控制台默认非 UTF-8，强制 UTF-8 输出避免中文报错。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:  # noqa: BLE001
            pass


def build(ticker, sector, crumb):
    """抓取单只股票的增长/估值数据，失败抛异常由调用方捕获。"""
    c = yd.fetch_chart(ticker, rng='1y', interval='1d')
    meta = c['meta']
    closes = [x for x in c['close'] if x is not None]
    price = closes[-1] if closes else None
    prev = closes[-2] if len(closes) >= 2 else None
    chg = (price - prev) / prev * 100 if (price is not None and prev) else None
    chg1y = (price / closes[0] - 1) * 100 if price and closes else None

    q = yd.fetch_quote_summary(ticker, crumb=crumb)
    sd, dks, fd, pd = (q.get('summaryDetail', {}), q.get('defaultKeyStatistics', {}),
                       q.get('financialData', {}), q.get('price', {}))
    div_yield = yd.deep_get(sd, 'dividendYield') or yd.deep_get(dks, 'dividendYield')
    target_mean = yd.deep_get(fd, 'targetMeanPrice')
    target_high = yd.deep_get(fd, 'targetHighPrice')
    target_low = yd.deep_get(fd, 'targetLowPrice')

    def _exp(tgt):
        """预期年化收益 = 股息率 + (目标价 − 现价)/现价；任一缺失返回 None。"""
        if div_yield is None or tgt is None or price is None or price <= 0:
            return None
        return div_yield + (tgt - price) / price

    return {
        'ticker': ticker, 'name': CN.get(ticker, meta.get('shortName') or ticker), 'sector': sector,
        'price': price, 'change_pct': chg, 'chg_1y': chg1y,
        'div_yield': div_yield,
        'pe_trailing': yd.deep_get(sd, 'trailingPE'),
        'pe_forward': yd.deep_get(sd, 'forwardPE'),
        'pb': yd.deep_get(sd, 'priceToBook'),
        'eps_growth': yd.deep_get(fd, 'earningsGrowth'),
        'rev_growth': yd.deep_get(fd, 'revenueGrowth'),
        'roe': yd.deep_get(dks, 'returnOnEquity'),
        'profit_margin': yd.deep_get(fd, 'profitMargins'),
        'fcf': yd.deep_get(fd, 'freeCashflow'),
        'target_mean': target_mean,
        'target_high': target_high,
        'target_low': target_low,
        # 预期年化收益三档情景（口径见 SKILL.md 模块 4 / valuation-methods.md §4）
        'exp_pessimistic': _exp(target_low),   # 悲观：股息率 + 最低目标价隐含上行
        'exp_base': _exp(target_mean),         # 中性（基准）：股息率 + 平均目标价隐含上行
        'exp_optimistic': _exp(target_high),   # 乐观：股息率 + 最高目标价隐含上行
        'recommendation': yd.deep_get(fd, 'recommendationKey'),
        'analyst_count': yd.deep_get(fd, 'numberOfAnalystOpinions'),
        'market_cap': yd.deep_get(pd, 'marketCap'),
    }


def main():
    _setup_stdout()
    ap = argparse.ArgumentParser(description='抓取候选股票池增长/估值数据（供选股与组合建模）')
    ap.add_argument('--out', default='growth_universe.json',
                    help='输出 JSON 路径（默认当前目录 growth_universe.json）')
    ap.add_argument('--tickers', default=None,
                    help='自定义候选池，逗号分隔，如 AIR.PA,MC.PA（行业标签默认为“未知”）')
    ap.add_argument('--print', action='store_true', help='同时在终端打印简要结果')
    args = ap.parse_args()

    if args.tickers:
        candidates = [(t.strip().upper(), '未知') for t in args.tickers.split(',') if t.strip()]
    else:
        candidates = CANDIDATES

    crumb = yd.fetch_crumb()
    rows, errors = [], []
    for t, sector in candidates:
        try:
            rows.append(build(t, sector, crumb))
        except Exception as e:  # noqa: BLE001
            errors.append(f'{t}: {e}')

    out_path = os.path.abspath(args.out)
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump({'rows': rows, 'errors': errors}, f, ensure_ascii=False, indent=2)

    print(f'OK {len(rows)}/{len(candidates)} -> {out_path}')
    for e in errors:
        print('ERR', e)

    if args.print:
        print('\n--- 结果预览（按中性预期年化排序，前 10）---')
        for r in sorted(rows, key=lambda x: (x.get('exp_base') or -1), reverse=True)[:10]:
            f3 = lambda v: f'{v*100:5.1f}%' if v is not None else '  N/A'
            print(f"{r['ticker']:<10} {r['name']:<12} 悲观={f3(r.get('exp_pessimistic'))} "
                  f"中性={f3(r.get('exp_base'))} 乐观={f3(r.get('exp_optimistic'))} "
                  f"股息率={(r.get('div_yield') or 0)*100:5.2f}%")

    sys.exit(2 if not rows else (1 if errors else 0))


if __name__ == '__main__':
    main()
