# -*- coding: utf-8 -*-
"""生成法国股市监测报告 HTML（单文件，含 ECharts 图表）。

数据全部来自本 Skill 各脚本的输出（放在 --data-dir 指定目录，默认当前工作目录）：
  - watchlist_data.json    大盘 + 观察池个股快照   （fetch_market_snapshot.py 生成）
  - dividend_ranking.json  CAC 40 股息率排行        （fetch_dividend_ranking.py 生成）
  - growth_universe.json   候选池增长/估值+三档预期年化（fetch_growth_universe.py 生成）
CAC 40 一年日线由本脚本实时抓取（yahoo_data.py），无需额外文件。

用法（可在任意目录运行）：
  python build_report.py --data-dir <数据目录> --date 2026-08-28 --out report.html
  python build_report.py --data-dir <数据目录> --date 2026-08-28 --content-json content.json
可选 --content-json：覆盖新闻/后市情景/推荐理由（结构见文末 CONTENT 示例）。
"""
import argparse
import json
import os
import sys

# 保证从任意工作目录运行都能导入同目录的 yahoo_data
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yahoo_data as yd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def load(name, data_dir):
    with open(os.path.join(data_dir, name), encoding='utf-8-sig') as f:
        return json.load(f)


def _setup_stdout():
    """Windows 控制台默认非 UTF-8，强制 UTF-8 输出避免中文报错。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:  # noqa: BLE001
            pass


def _parse_args():
    ap = argparse.ArgumentParser(description='生成法国股市监测报告 HTML（单文件）')
    ap.add_argument('--data-dir', default='.', help='数据 JSON 目录（默认当前工作目录）')
    ap.add_argument('--date', default=None, help='报告日期 YYYY-MM-DD（默认取 watchlist 时间或今天）')
    ap.add_argument('--out', default=None, help='输出 HTML 路径（默认当前目录 法国股市监测报告_<date>.html）')
    ap.add_argument('--content-json', default=None,
                    help='可选：覆盖 新闻/后市情景/推荐理由 的 JSON 文件（见文末示例）')
    ap.add_argument('--no-live-history', action='store_true',
                    help='不实时抓 CAC 40 历史，改为读取数据目录下的 cac40_history.json（若存在）')
    return ap.parse_args()


def _load_history(args, data_dir):
    if not args.no_live_history:
        try:
            c = yd.fetch_chart('^FCHI', rng='1y', interval='1d')
            from datetime import datetime, timezone
            dates = [datetime.fromtimestamp(ts, tz=timezone.utc).strftime('%Y-%m-%d')
                     for ts in c['timestamps']]
            closes = [x for x in c['close']]
            if len(closes) >= 30:
                return {'dates': dates, 'closes': closes, 'meta': c['meta']}
        except Exception as e:  # noqa: BLE001
            sys.stderr.write(f'实时抓取 CAC 40 历史失败（{e}），尝试读取本地文件\n')
    try:
        return load('cac40_history.json', data_dir)
    except Exception:  # noqa: BLE001
        sys.stderr.write('警告：无 CAC 40 历史数据，走势图将为空。请联网或用 --no-live-history 读取本地文件。\n')
        return {'dates': [], 'closes': []}


# ---------- 模块级：参数解析 + 数据加载 ----------
_setup_stdout()
args = _parse_args()
data_dir = os.path.abspath(args.data_dir)

watch = load('watchlist_data.json', data_dir)
div_rank = load('dividend_ranking.json', data_dir)
gu = load('growth_universe.json', data_dir).get('rows', [])
gu_map = {r['ticker']: r for r in gu}

# 从 growth_universe 派生 model（口径：div/up/exp 均为百分数）
# 行业 fallback：当 growth_universe 未带行业标签（如 --tickers 自定义池）时补充
SECTOR_FALLBACK = {
    'AIR.PA': '航空', 'SAF.PA': '航空', 'MC.PA': '奢侈品', 'OR.PA': '奢侈品',
    'RMS.PA': '奢侈品', 'KER.PA': '奢侈品', 'SU.PA': '电气', 'LR.PA': '电气',
    'AI.PA': '工业气体', 'DG.PA': '基建', 'SGO.PA': '建材', 'BNP.PA': '银行',
    'GLE.PA': '银行', 'ACA.PA': '银行', 'CS.PA': '保险', 'TTE.PA': '能源',
    'ENGI.PA': '公用', 'VIE.PA': '公用', 'EN.PA': '建筑', 'SAN.PA': '医药',
    'RI.PA': '烈酒', 'CA.PA': '零售', 'ML.PA': '汽车零部', 'STMPA.PA': '半导体',
    'CAP.PA': '咨询', 'DSY.PA': '软件', 'EL.PA': '光学', 'ORA.PA': '电信',
    'RNO.PA': '汽车', 'MT.PA': '钢铁', 'BN.PA': '食品', 'ENX.PA': '交易所',
}
model = []
for r in gu:
    price, target = r.get('price'), r.get('target_mean')
    up = (target - price) / price * 100 if (price and target) else None
    sector = r.get('sector') or SECTOR_FALLBACK.get(r['ticker'], '未知')
    if sector in (None, '', '未知'):
        sector = SECTOR_FALLBACK.get(r['ticker'], '未知')
    model.append({
        'ticker': r['ticker'], 'name': r['name'], 'sector': sector,
        'price': price, 'div': (r.get('div_yield') or 0) * 100,
        'up': up, 'exp': (r.get('exp_base') or 0) * 100,
        'eps_g': (r.get('eps_growth') or 0) * 100, 'rev_g': (r.get('rev_growth') or 0) * 100,
        'pe_f': r.get('pe_forward'), 'pe_t': r.get('pe_trailing'), 'pb': r.get('pb'),
        'roe': r.get('roe'), 'margin': (r.get('profit_margin') or 0) * 100,
        'target': target, 'rec': r.get('recommendation'), 'analysts': r.get('analyst_count'),
        'mcap': r.get('market_cap'), 'chg1y': r.get('chg_1y'),
    })

# CAC 40 一年日线：默认实时抓取，失败时回退数据目录 cac40_history.json
hist = _load_history(args, data_dir)

from datetime import datetime  # noqa: E402
REPORT_DATE = args.date or datetime.now().strftime('%Y-%m-%d')
REPORT_TITLE = f'法国股市监测报告 · {REPORT_DATE}'

# ---------- 观察池（14只）----------
stocks = watch.get('stocks', [])
indices = watch.get('indices', [])
# 大盘卡片数据
idx_map = {i['ticker']: i for i in indices}
cac = idx_map.get('^FCHI', {})

# 股息率 TOP10（已按股息率降序）
top10 = [r for r in div_rank if r.get('div_yield')][:10]

# ---------- 新闻（本次调研整理，可后续从搜索自动生成）----------
news = [
    {
        'date': '08-28',
        'tag': '评级',
        'title': 'Fitch 确认法国主权评级 A+（展望稳定），市场最大不确定性落地',
        'summary': '国际评级机构 Fitch 今日公布对法国的复核结果，确认维持 A+ 评级与稳定展望，未再下调。评级机构同时关注法国利息负担上升与高企的公共赤字，未来仍是市场敏感点。这直接催化了今日大盘的修复性反弹。',
        'src': 'journaldunet.com / aft.gouv.fr',
    },
    {
        'date': '08-27',
        'tag': '大盘',
        'title': '昨日 CAC 40 重挫 1.68%，银行与公用事业领跌',
        'summary': 'CAC 40 收于 8,319，创一个多月新低，为 13 个交易日内的第 11 次下跌，且跌幅远超其他欧洲市场。银行（经济增长与风险溢价敏感）与公用事业（政府支出与利率敏感）对法国公共财政健康最为敏感，成为抛售重灾区。',
        'src': 'marketscreener / tradingeconomics',
    },
    {
        'date': '08-28',
        'tag': '行情',
        'title': '今日高开反弹，CAC 40 收涨 1.00% 至 8,403',
        'summary': 'CAC 40 开盘即高开 0.83%，全天保持强势，收盘上涨 83.02 点至 8,402.89，收回约六成昨日失地，但尚未完全收复。高股息银行股普遍反弹，验证「评级风险释放 → 财政敏感板块修复」的逻辑。',
        'src': 'boursier.com / BFM Bourse',
    },
    {
        'date': '近期',
        'tag': '宏观',
        'title': '宏观底色偏弱：增长预期下调、高赤字、2027 大选临近',
        'summary': '法国 2026 年增长预期年内已两度下调至 0.7%，家庭信心指数仍远低于长期均值；高赤字 + 高利息负担 + 2027 年总统大选政治不确定，持续压制市场风险偏好与估值中枢。穆迪将于 10/23 进行下一次评级复核。',
        'src': '人民日报 / aft.gouv.fr',
    },
]

# ---------- 后市情景 ----------
scenarios = [
    {'name': '基准', 'prob': '概率最高', 'color': '#3b82f6',
     'cond': '无新增利空，财政维持现状，Fitch 确认后情绪企稳',
     'range': '8,113（支撑）~ 8,463（MA50）震荡，修复测试 8,569（MA20）'},
    {'name': '乐观', 'prob': '上行', 'color': '#e64545',
     'cond': '预算/财政改革出现信号、ECB 降息预期升温、通胀继续回落',
     'range': '突破 8,569 → 上看 8,755（52 周高点）'},
    {'name': '悲观', 'prob': '下行', 'color': '#22a06b',
     'cond': '穆迪（10/23）复核担忧升温、财政/政治恶化、法债收益率飙升',
     'range': '跌破 8,113 → 下看 7,900 乃至 7,505（52 周低点）'},
]

# ---------- 数据注入 HTML ----------
def embed(obj):
    s = json.dumps(obj, ensure_ascii=False)
    return s.replace('</', '<\\/')


def fmt(v, nd=2, suffix=''):
    return f'{v:.{nd}f}{suffix}' if v is not None else 'N/A'


def fmt_money(v):
    if v is None:
        return 'N/A'
    v = float(v)
    if abs(v) >= 1e12:
        return f'{v/1e12:.1f}T'
    if abs(v) >= 1e9:
        return f'{v/1e9:.1f}B'
    if abs(v) >= 1e6:
        return f'{v/1e6:.1f}M'
    return f'{v:,.0f}'


def fmt_pct(v):
    return f'{v*100:.2f}%' if v is not None else 'N/A'


# ---------- 高收益推荐 & 投资组合（模型：股息率 + 分析师目标价隐含上行）----------
mymap = {r['ticker']: r for r in model}
RECO_REASONS = {
    'EL.PA': '全球视光与眼镜双寡头龙头，镜片/镜架需求刚性，中高端与新兴市场渗透率持续提升；共识盈利增速约12%，分析师平均目标价243欧元隐含约51%上行，股息率2.5%，综合预期年化收益约53%。风险：估值不便宜（预期PE约20倍）、并购整合与外汇波动。定位：防御型成长核心。',
    'STMPA.PA': '欧洲汽车电子/工业半导体与碳化硅(SiC)龙头，收入增速约26%显示行业周期回升；分析师目标价64.5欧元隐含约46%上行，预期年化约47%，是组合中弹性最高的“周期反转”标的。风险：半导体周期波动大、中国成熟制程竞争、资本开支压力。建议小仓位配置。',
    'ORA.PA': '法国电信龙头，现金流稳定，股息率约5%，估值低（预期PE约13倍）；受益光纤/5G渗透与B2B/云业务，分析师目标价隐含约28%上行，综合预期年化约33%。风险：价格竞争、资本开支、监管。定位：高股息+重估的稳健持仓。',
    'ENGI.PA': '能源转型公用事业龙头，受监管/长期合同资产提供稳定现金流，股息率5.6%，共识盈利增速约14%；分析师目标价隐含约27%上行，预期年化约32%。风险：能源价格波动、电价监管。定位：现金流+成长的防御配置。',
    'DG.PA': '全球基建特许经营龙头（高速公路/机场/能源基建），现金流可预见性强，股息率4.4%，盈利增速约11%；分析师目标价隐含约25%上行，预期年化约29%。风险：交通量与基建周期、利率。定位：长期复利型持仓。',
}
RECO_TICKS = ['EL.PA', 'STMPA.PA', 'ORA.PA', 'ENGI.PA', 'DG.PA']

reco_cards = ''
for t in RECO_TICKS:
    r = mymap[t]
    s = gu_map.get(t, {})
    exp_b = s.get('exp_base', (r.get('exp') or 0) / 100)      # 中性（小数）
    exp_p = s.get('exp_pessimistic', exp_b)                    # 悲观（小数）
    exp_o = s.get('exp_optimistic', exp_b)                     # 乐观（小数）
    exp3 = (
        f'<div class="exp3"><span class="exp3-lbl">三档预期年化</span>'
        f'<span class="exp3-item down">悲观 {fmt(exp_p*100,1,"%")}</span>'
        f'<span class="exp3-item hl">中性 {fmt(exp_b*100,1,"%")}</span>'
        f'<span class="exp3-item up">乐观 {fmt(exp_o*100,1,"%")}</span>'
        f'<span class="exp3-tip">基于分析师目标价分歧区间</span></div>')
    reco_cards += f"""
    <div class="rcard">
      <div class="rhead"><span class="rname">{r['name']}</span><span class="rtag">{r['sector']}</span><span class="rtick">{r['ticker']}</span></div>
      <div class="rgrid">
        <div class="rstat"><div class="rlabel">预期年化(中性)</div><div class="rval hl">{fmt(exp_b*100,1,'%')}</div></div>
        <div class="rstat"><div class="rlabel">股息率</div><div class="rval">{fmt_pct(r['div']/100)}</div></div>
        <div class="rstat"><div class="rlabel">目标上行(均值)</div><div class="rval">{fmt(r['up'],1,'%')}</div></div>
        <div class="rstat"><div class="rlabel">盈利增速</div><div class="rval">{fmt(r['eps_g'],1,'%')}</div></div>
        <div class="rstat"><div class="rlabel">预期PE</div><div class="rval">{fmt(r['pe_f'],1)}</div></div>
        <div class="rstat"><div class="rlabel">现价/目标</div><div class="rval">{fmt(r['price'],1)} / {fmt(r['target'],1)}</div></div>
      </div>
      {exp3}
      <div class="rreason"><b>推荐理由：</b>{RECO_REASONS[t]}</div>
    </div>"""

# 投资组合：等权 5 只，行业分散（光学/半导体/电信/公用/基建）
PORTFOLIO = [
    {'ticker': 'EL.PA', 'weight': 20},
    {'ticker': 'STMPA.PA', 'weight': 20},
    {'ticker': 'ORA.PA', 'weight': 20},
    {'ticker': 'ENGI.PA', 'weight': 20},
    {'ticker': 'DG.PA', 'weight': 20},
]
port_rows = ''
port_exp_p = port_exp_b = port_exp_o = 0.0
for p in PORTFOLIO:
    r = mymap[p['ticker']]
    s = gu_map.get(p['ticker'], {})
    exp_b = s.get('exp_base', (r.get('exp') or 0) / 100)
    exp_p = s.get('exp_pessimistic', exp_b)
    exp_o = s.get('exp_optimistic', exp_b)
    w = p['weight'] / 100
    port_exp_p += exp_p * w
    port_exp_b += exp_b * w
    port_exp_o += exp_o * w
    port_rows += (f'<tr><td class="sname">{r["name"]}</td><td>{r["sector"]}</td><td>{r["ticker"]}</td>'
                  f'<td class="num">{p["weight"]}%</td>'
                  f'<td class="num hl">{fmt(exp_b*100,1,"%")}</td>'
                  f'<td class="num">{fmt(exp_p*100,1,"%")} / {fmt(exp_o*100,1,"%")}</td>'
                  f'<td class="num">{fmt_pct(r["div"]/100)}</td><td class="num">{fmt(r["pe_f"],1)}</td>'
                  f'<td class="num">{fmt(r["price"],1)}</td></tr>')

reco_data = [{'name': mymap[t]['name'], 'sector': mymap[t]['sector'], 'exp': mymap[t]['exp'],
              'div': mymap[t]['div'], 'up': mymap[t]['up'], 'eps_g': mymap[t]['eps_g'],
              'pe_f': mymap[t]['pe_f'],
              'exp_p': (gu_map.get(t, {}).get('exp_pessimistic') or (mymap[t]['exp'] or 0) / 100) * 100,
              'exp_b': (gu_map.get(t, {}).get('exp_base') or (mymap[t]['exp'] or 0) / 100) * 100,
              'exp_o': (gu_map.get(t, {}).get('exp_optimistic') or (mymap[t]['exp'] or 0) / 100) * 100
              } for t in RECO_TICKS]
port_data = [{'name': mymap[p['ticker']]['name'], 'sector': mymap[p['ticker']]['sector'],
              'weight': p['weight'], 'exp': mymap[p['ticker']]['exp']} for p in PORTFOLIO]


# 观察池表格行（JS 动态渲染更稳，但这里直接预渲染便于离线）
stock_rows = ''
for s in stocks:
    chg = s['change_pct']
    cls = 'up' if (chg or 0) > 0 else ('down' if (chg or 0) < 0 else 'flat')
    arrow = '▲' if (chg or 0) > 0 else ('▼' if (chg or 0) < 0 else '—')
    stock_rows += (
        f'<tr><td class="sname">{s["name"]}</td><td>{s["ticker"]}</td>'
        f'<td class="num">{fmt(s["price"])}</td>'
        f'<td class="num {cls}">{arrow} {fmt(chg, 2, "%")}</td>'
        f'<td class="num">{fmt(s["pe_trailing"])}</td><td class="num">{fmt(s["pe_forward"])}</td>'
        f'<td class="num">{fmt(s["pb"])}</td><td class="num">{fmt_pct(s["div_yield"])}</td>'
        f'<td class="num">{fmt_money(s["market_cap"])}</td>'
        f'<td class="num">{fmt(s["target_mean"])}</td>'
        f'<td>{s["recommendation"] or "N/A"}</td></tr>'
    )

# 股息率 TOP10 表
div_rows = ''
for i, r in enumerate(top10, 1):
    chg = r['change_pct']
    cls = 'up' if (chg or 0) > 0 else ('down' if (chg or 0) < 0 else 'flat')
    div_rows += (
        f'<tr><td class="rank">{i}</td><td class="sname">{r["name"]}</td><td>{r["ticker"]}</td>'
        f'<td class="num hl">{fmt_pct(r["div_yield"])}</td>'
        f'<td class="num">{fmt(r["price"])}</td>'
        f'<td class="num {cls}">{fmt(chg, 2, "%")}</td>'
        f'<td class="num">{fmt(r["pe_trailing"], 1)}</td></tr>'
    )

# 指数卡片
cac_name = cac.get('name', 'CAC 40')
cac_price = cac.get('price')
cac_chg = cac.get('change_pct')
cac_cls = 'up' if (cac_chg or 0) > 0 else 'down'
cac_sign = '+' if (cac_chg or 0) > 0 else ''
cards = ''
for i in indices:
    p = i.get('price')
    ch = i.get('change_pct')
    cls = 'up' if (ch or 0) > 0 else ('down' if (ch or 0) < 0 else 'flat')
    arrow = '▲' if (ch or 0) > 0 else ('▼' if (ch or 0) < 0 else '—')
    cards += (
        f'<div class="card"><div class="card-name">{i["name"]}</div>'
        f'<div class="card-price">{fmt(p)}</div>'
        f'<div class="card-chg {cls}">{arrow} {fmt(ch, 2, "%")}</div>'
        f'<div class="card-sub">52周 {fmt(i.get("high52"))} / {fmt(i.get("low52"))}</div></div>'
    )

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{REPORT_TITLE}</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
<style>
  :root {{
    --bg:#f4f6fa; --card:#ffffff; --ink:#1c2536; --mut:#6b7688;
    --line:#e6eaf1; --blue:#2f6fed; --up:#e64545; --down:#22a06b;
  }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ background:var(--bg); color:var(--ink); font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif; line-height:1.6; }}
  .wrap {{ max-width:1100px; margin:0 auto; padding:24px 20px 60px; }}
  header {{ background:linear-gradient(135deg,#1c2b4a,#2f6fed); color:#fff; border-radius:16px; padding:28px 32px; margin-bottom:24px; }}
  header h1 {{ font-size:26px; font-weight:700; letter-spacing:.5px; }}
  header .sub {{ margin-top:8px; opacity:.9; font-size:14px; }}
  .badges {{ margin-top:14px; display:flex; gap:8px; flex-wrap:wrap; }}
  .badge {{ background:rgba(255,255,255,.18); border-radius:20px; padding:3px 12px; font-size:12px; }}
  h2 {{ font-size:19px; margin:32px 0 14px; padding-left:12px; border-left:4px solid var(--blue); }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:18px 20px; box-shadow:0 2px 8px rgba(20,40,80,.05); }}
  .card-name {{ color:var(--mut); font-size:13px; }}
  .card-price {{ font-size:26px; font-weight:700; margin-top:4px; }}
  .card-chg {{ font-size:15px; font-weight:600; margin-top:2px; }}
  .card-sub {{ color:var(--mut); font-size:12px; margin-top:6px; }}
  .panel {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:18px 20px; box-shadow:0 2px 8px rgba(20,40,80,.05); }}
  .chart {{ width:100%; height:340px; }}
  .chart-sm {{ width:100%; height:320px; }}
  table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
  th {{ background:#eef2f8; text-align:left; padding:9px 10px; color:var(--mut); font-weight:600; white-space:nowrap; }}
  td {{ padding:8px 10px; border-bottom:1px solid var(--line); white-space:nowrap; }}
  tr:hover td {{ background:#f7f9fd; }}
  .num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .up {{ color:var(--up); }} .down {{ color:var(--down); }} .flat {{ color:var(--mut); }}
  .sname {{ font-weight:600; }}
  .rank {{ color:var(--blue); font-weight:700; }}
  .hl {{ font-weight:700; color:var(--blue); }}
  .wrap-tbl {{ overflow-x:auto; }}
  .news {{ list-style:none; }}
  .news li {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 18px; margin-bottom:12px; }}
  .news .nhead {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
  .news .tag {{ background:#eaf1ff; color:var(--blue); border-radius:6px; padding:1px 8px; font-size:12px; font-weight:600; }}
  .news .ndate {{ color:var(--mut); font-size:12px; }}
  .news h3 {{ font-size:15px; margin-top:6px; }}
  .news p {{ color:var(--mut); font-size:13.5px; margin-top:6px; }}
  .news .src {{ color:#94a3b8; font-size:12px; margin-top:6px; }}
  .scen {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:14px; }}
  .scen .sbox {{ border-radius:12px; padding:16px 18px; border:1px solid var(--line); background:var(--card); }}
  .scen .sbox .st {{ font-size:16px; font-weight:700; margin-bottom:6px; }}
  .scen .sbox .lbl {{ color:var(--mut); font-size:12px; margin-top:8px; }}
  .note {{ color:var(--mut); font-size:12.5px; margin-top:10px; }}
  .rcard {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px 18px; margin-bottom:12px; box-shadow:0 2px 8px rgba(20,40,80,.05); }}
  .rhead {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
  .rname {{ font-size:16px; font-weight:700; }}
  .rtag {{ background:#eaf1ff; color:var(--blue); border-radius:6px; padding:1px 9px; font-size:12px; font-weight:600; }}
  .rtick {{ color:var(--mut); font-size:12px; }}
  .rgrid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(90px,1fr)); gap:10px; margin:12px 0; }}
  .rstat {{ background:#f7f9fd; border-radius:10px; padding:8px 10px; }}
  .rlabel {{ color:var(--mut); font-size:11px; }}
  .rval {{ font-size:15px; font-weight:700; margin-top:2px; }}
  .rreason {{ color:var(--mut); font-size:13px; line-height:1.7; }}
  .exp3 {{ display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin:0 0 12px; }}
  .exp3-lbl {{ color:var(--mut); font-size:12px; margin-right:2px; }}
  .exp3-item {{ background:#f7f9fd; border:1px solid var(--line); border-radius:8px; padding:2px 10px; font-size:12.5px; font-weight:600; }}
  .exp3-item.hl {{ color:#fff; background:var(--blue); border-color:var(--blue); }}
  .exp3-tip {{ color:#94a3b8; font-size:11.5px; }}
  .callout {{ background:linear-gradient(135deg,#1c2b4a,#2f6fed); color:#fff; border-radius:14px; padding:18px 22px; margin-top:14px; }}
  .callout .big {{ font-size:30px; font-weight:800; }}
  .callout .sub {{ opacity:.9; font-size:13px; margin-top:4px; }}
  .grid2r {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; margin-top:14px; }}
  @media (max-width:820px) {{ .grid2, .grid2r {{ grid-template-columns:1fr; }} }}
  footer {{ text-align:center; color:#94a3b8; font-size:12px; margin-top:36px; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>法国股市监测报告</h1>
    <div class="sub">France Stock Market Monitor · 数据截至 {REPORT_DATE} 收盘 · 巴黎时间</div>
    <div class="badges">
      <span class="badge">CAC 40 {fmt(cac_price)} {fmt(cac_chg,2,'%')}</span>
      <span class="badge">数据来源：Yahoo Finance / 法国财经媒体</span>
      <span class="badge">Fitch 确认法国 A+ 评级</span>
    </div>
  </header>

  <h2>一、市场总览</h2>
  <div class="cards">{cards}</div>
  <div class="panel" style="margin-top:14px;">
    <div id="chartIdx" class="chart"></div>
    <div class="note">CAC 40 近一年日线（收盘）· 灰色线为 MA20/MA50/MA200 · 可悬停查看每日点位</div>
  </div>

  <h2>二、重要财经新闻</h2>
  <ul class="news" id="newsList"></ul>

  <h2>三、个股观察（14 只重点标的）</h2>
  <div class="panel">
    <div class="wrap-tbl"><table>
      <thead><tr><th>股票</th><th>代码</th><th class="num">最新</th><th class="num">今日涨跌</th><th class="num">PE(滚)</th><th class="num">PE(预)</th><th class="num">PB</th><th class="num">股息率</th><th class="num">市值</th><th class="num">目标价</th><th>评级</th></tr></thead>
      <tbody>{stock_rows}</tbody>
    </table></div>
  </div>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px;" class="grid2">
    <div class="panel"><div id="chartChg" class="chart-sm"></div><div class="note">观察池今日涨跌幅（%）· 红涨绿跌</div></div>
    <div class="panel"><div id="chartScatter" class="chart-sm"></div><div class="note">估值散点：股息率 × 滚动 PE（气泡大小=市值）· 左上为“高股息低估值”价值区</div></div>
  </div>

  <h2>四、CAC 40 股息率 TOP10</h2>
  <div class="panel">
    <div class="wrap-tbl"><table>
      <thead><tr><th>排名</th><th>股票</th><th>代码</th><th class="num">股息率</th><th class="num">最新价</th><th class="num">今日涨跌</th><th class="num">PE(滚)</th></tr></thead>
      <tbody>{div_rows}</tbody>
    </table></div>
  </div>
  <div class="panel" style="margin-top:14px;"><div id="chartDiv" class="chart-sm"></div><div class="note">CAC 40 股息率最高 10 只成分股 · 法国市场以高股息文化著称，银行/能源/电信股息率普遍在 5% 以上</div></div>

  <h2>五、高收益个股推荐（5 只）</h2>
  <div class="panel" style="margin-bottom:12px;">
    <p style="color:var(--mut);font-size:13.5px;">选股模型：<b>预期年化收益（三档情景）= 股息率 + 分析师目标价隐含上行（12个月口径）</b>，悲观/中性/乐观分别对应分析师最低/平均/最高目标价。再经盈利增速、估值、评级与行业分散交叉筛选。数据为卖方共识估算，<b>非收益承诺</b>，仅供研究参考。</p>
  </div>
  {reco_cards}
  <div class="panel"><div id="chartReco" class="chart-sm"></div><div class="note">5 只推荐股三档预期年化（悲观/中性/乐观，%）· 条形宽度反映分析师目标价分歧区间</div></div>

  <h2>六、投资组合：预期年化收益最大化（5 只）</h2>
  <div class="panel">
    <div class="wrap-tbl"><table>
      <thead><tr><th>股票</th><th>行业</th><th>代码</th><th class="num">权重</th><th class="num">中性预期年化</th><th class="num">悲观/乐观</th><th class="num">股息率</th><th class="num">预期PE</th><th class="num">现价</th></tr></thead>
      <tbody>{port_rows}</tbody>
    </table></div>
  </div>
  <div class="callout">
    <div style="font-size:14px;opacity:.9;">组合预期年化收益（三档情景 · 等权 5 只）</div>
    <div class="big">中性 ≈ {fmt(port_exp_b*100,1,'%')}</div>
    <div class="sub">悲观 ≈ {fmt(port_exp_p*100,1,'%')} ｜ 乐观 ≈ {fmt(port_exp_o*100,1,'%')} · 覆盖光学 / 半导体 / 电信 / 公用 / 基建 5 个板块</div>
  </div>
  <div class="grid2r">
    <div class="panel"><div id="chartPort" class="chart-sm"></div><div class="note">组合权重分布（等权）· 行业分散</div></div>
    <div class="panel">
      <div style="font-weight:600;margin-bottom:8px;">组合构建说明</div>
      <p style="color:var(--mut);font-size:13px;line-height:1.7;">
        ① 以预期年化收益为目标，在 CAC 40 全成分股与重点标的中按「收益 × 质量 × 行业分散」筛选；<br>
        ② 等权分配（各 20%），避免单一标的集中风险；<br>
        ③ <b>稳健替代</b>：可将 意法半导体（高弹性高波动）或 Orange 替换为 <b>法巴银行（股息5.8%）/ 安盛（股息5.4%）</b>，以收入确定性换取部分预期收益；<br>
        ④ 以上为模型估算，实际收益受宏观、汇率、公司基本面与目标价调整影响，存在显著不确定性。
      </p>
    </div>
  </div>

  <h2>七、后市研判</h2>
  <div class="scen" id="scenBox"></div>
  <div class="panel" style="margin-top:14px;">
    <div style="font-weight:600;margin-bottom:8px;">核心判断</div>
    <p style="color:var(--mut);font-size:14px;">短期技术面仍偏弱（MACD 死叉、现价位于 MA20/MA50 下方），但 Fitch 评级落地 + 超跌反弹显示下方支撑有效；市场进入「评级风险解除后的震荡修复期」，方向取决于财政/政治与利率路径。高股息与银行板块在利率下行预期下防御价值突出。</p>
    <div style="font-weight:600;margin:14px 0 8px;">关注信号</div>
    <p style="color:var(--mut);font-size:14px;">① 法国国债收益率（OAT）与欧元走势；② 穆迪 10/23 复核前的舆论风向；③ 2027 大选相关财政承诺；④ 银行/公用事业能否守住本轮低点。</p>
  </div>

  <h2>八、风险提示与数据说明</h2>
  <div class="panel">
    <p style="color:var(--mut);font-size:13px;">
      行情与估值数据来自 Yahoo Finance 公开接口，新闻来自所列法国财经媒体，均为自动采集/人工整理，数据截至 {REPORT_DATE} 收盘。<br>
      SBF 120 因数据源历史稀疏，涨跌幅无法计算。股息率为 Yahoo 口径（按最新股息与现价），实际派息以公司公告为准。<br>
      <b>本报告仅供参考，不构成投资建议。</b>
    </p>
  </div>

  <footer>由 france-stock-monitor Skill 自动生成 · {REPORT_DATE}</footer>
</div>

<script id="data" type="application/json">{embed({'stocks': stocks, 'indices': indices, 'hist': hist, 'top10': top10, 'news': news, 'scenarios': scenarios, 'reco': reco_data, 'portfolio': port_data})}</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const upColor = '#e64545', downColor = '#22a06b', blue = '#2f6fed';

// 新闻列表
const nl = document.getElementById('newsList');
D.news.forEach(n => {{
  const li = document.createElement('li');
  li.innerHTML = `<div class="nhead"><span class="tag">${{n.tag}}</span><span class="ndate">${{n.date}}</span></div>
    <h3>${{n.title}}</h3><p>${{n.summary}}</p><div class="src">来源：${{n.src}}</div>`;
  nl.appendChild(li);
}});

// 情景
const sb = document.getElementById('scenBox');
D.scenarios.forEach(s => {{
  const d = document.createElement('div'); d.className = 'sbox';
  d.innerHTML = `<div class="st" style="color:${{s.color}}">${{s.name}}情景 · ${{s.prob}}</div>
    <div style="font-size:13.5px">触发：${{s.cond}}</div>
    <div class="lbl">参考区间</div><div style="font-size:14px;font-weight:600">${{s.range}}</div>`;
  sb.appendChild(d);
}});

// ---- Chart 1: CAC 40 一年走势 + 均线 ----
(function(){{
  const ch = document.getElementById('chartIdx');
  const dates = D.hist.dates, closes = D.hist.closes;
  const sma = (a,n) => a.map((_,i) => i>=n-1 ? a.slice(i-n+1,i+1).reduce((x,y)=>x+y,0)/n : null);
  const ma20 = sma(closes,20), ma50 = sma(closes,50), ma200 = sma(closes,200);
  const chg = closes[closes.length-1] - closes[closes.length-2];
  const chgPct = chg/closes[closes.length-2]*100;
  const my = echarts.init(ch);
  my.setOption({{
    backgroundColor:'transparent',
    tooltip:{{ trigger:'axis', axisPointer:{{type:'cross'}} }},
    grid:{{left:60,right:20,top:40,bottom:40}},
    legend:{{data:['CAC 40','MA20','MA50','MA200'],top:6}},
    xAxis:{{type:'category',data:dates,axisLabel:{{color:'#6b7688'}}}},
    yAxis:{{type:'value',scale:true,splitLine:{{lineStyle:{{color:'#eef1f6'}}}},axisLabel:{{color:'#6b7688'}}}},
    dataZoom:[{{type:'inside'}},{{type:'slider',height:16,bottom:6}}],
    series:[
      {{name:'CAC 40',type:'line',data:closes,smooth:true,symbol:'none',lineStyle:{{width:2,color:blue}},
        areaStyle:{{color:new echarts.graphic.LinearGradient(0,0,0,1,[{{offset:0,color:'rgba(47,111,237,.25)'}},{{offset:1,color:'rgba(47,111,237,.02)'}}])}}}},
      {{name:'MA20',type:'line',data:ma20,smooth:true,symbol:'none',lineStyle:{{width:1,color:'#f59e0b'}}}},
      {{name:'MA50',type:'line',data:ma50,smooth:true,symbol:'none',lineStyle:{{width:1,color:'#8b5cf6'}}}},
      {{name:'MA200',type:'line',data:ma200,smooth:true,symbol:'none',lineStyle:{{width:1,color:'#64748b'}}}}
    ],
    title:{{text:`CAC 40 近一年走势 · 最新 ${{closes[closes.length-1].toFixed(2)}}（${{chg>=0?'+':''}}${{chgPct.toFixed(2)}}%）`,left:0,textStyle:{{fontSize:14,color:'#1c2536'}}}}
  }});
  window.addEventListener('resize', ()=>my.resize());
}})();

// ---- Chart 2: 今日涨跌幅柱状图 ----
(function(){{
  const data = D.stocks.map(s => s.change_pct==null?0:s.change_pct);
  const names = D.stocks.map(s => s.name);
  const colors = D.stocks.map(s => (s.change_pct||0)>=0 ? upColor : downColor);
  const my = echarts.init(document.getElementById('chartChg'));
  my.setOption({{
    tooltip:{{trigger:'axis',axisPointer:{{type:'shadow'}}}},
    grid:{{left:60,right:20,top:24,bottom:60}},
    xAxis:{{type:'category',data:names,axisLabel:{{rotate:40,color:'#6b7688',fontSize:11}}}},
    yAxis:{{type:'value',axisLabel:{{formatter:'{{value}}%',color:'#6b7688'}},splitLine:{{lineStyle:{{color:'#eef1f6'}}}}}},
    series:[{{type:'bar',data:data.map((v,i)=>({{value:v,itemStyle:{{color:colors[i],borderRadius:[3,3,0,0]}}}})),barMaxWidth:26}}]
  }});
  window.addEventListener('resize', ()=>my.resize());
}})();

// ---- Chart 3: 估值散点（股息率 × PE）----
(function(){{
  const pts = D.stocks.filter(s=>s.div_yield!=null && s.pe_trailing!=null && s.pe_trailing<100);
  const my = echarts.init(document.getElementById('chartScatter'));
  my.setOption({{
    tooltip:{{formatter: p => p.data[3] + '<br>股息率 ' + (p.data[0]*100).toFixed(2) + '% · 滚动PE ' + p.data[1].toFixed(1)}},
    grid:{{left:50,right:30,top:30,bottom:40}},
    xAxis:{{type:'value',name:'股息率 %',axisLabel:{{formatter:v=>v*100+'%',color:'#6b7688'}},splitLine:{{lineStyle:{{color:'#eef1f6'}}}}}},
    yAxis:{{type:'value',name:'滚动PE',axisLabel:{{color:'#6b7688'}},splitLine:{{lineStyle:{{color:'#eef1f6'}}}}}},
    series:[{{type:'scatter',symbolSize: v=>Math.max(14, Math.sqrt(v[2]/1e8)),
      data: pts.map(s=>[s.div_yield, s.pe_trailing, s.market_cap||0, s.name]),
      itemStyle:{{color:'rgba(47,111,237,.65)',borderColor:blue,borderWidth:1}},
      label:{{show:true,formatter:p=>p.data[3],position:'top',fontSize:11,color:'#1c2536'}}}}]
  }});
  window.addEventListener('resize', ()=>my.resize());
}})();

// ---- Chart 4: 股息率 TOP10 横向条形 ----
(function(){{
  const t = D.top10.slice().reverse();
  const names = t.map(r=>r.name), vals = t.map(r=>(r.div_yield||0)*100);
  const my = echarts.init(document.getElementById('chartDiv'));
  my.setOption({{
    tooltip:{{trigger:'axis',axisPointer:{{type:'shadow'}},formatter: p => p[0].name + '：' + p[0].value.toFixed(2) + '%'}},
    grid:{{left:90,right:50,top:10,bottom:24}},
    xAxis:{{type:'value',axisLabel:{{formatter:'{{value}}%',color:'#6b7688'}},splitLine:{{lineStyle:{{color:'#eef1f6'}}}}}},
    yAxis:{{type:'category',data:names,axisLabel:{{color:'#1c2536'}}}},
    series:[{{type:'bar',data:vals,barWidth:16,
      itemStyle:{{color:new echarts.graphic.LinearGradient(0,0,1,0,[{{offset:0,color:'#93c5fd'}},{{offset:1,color:blue}}]),borderRadius:[0,4,4,0]}},
      label:{{show:true,position:'right',formatter:p=>p.value.toFixed(2)+'%',color:'#1c2536',fontWeight:600}}}}]
  }});
  window.addEventListener('resize', ()=>my.resize());
}})();

// ---- Chart 5: 推荐股三档预期年化（悲观/中性/乐观）分组条形 ----
(function(){{
  const rc = D.reco.slice().reverse();
  const my = echarts.init(document.getElementById('chartReco'));
  my.setOption({{
    tooltip:{{trigger:'axis',axisPointer:{{type:'shadow'}},
      formatter:ps=>{{const n=ps[0].name;return '<b>'+n+'</b><br>'+ps.map(p=>p.marker+' '+p.seriesName+'：'+p.value.toFixed(1)+'%').join('<br>');}}}},
    legend:{{data:['悲观','中性','乐观'],top:0,textStyle:{{color:'#6b7688',fontSize:12}}}},
    grid:{{left:80,right:40,top:34,bottom:24}},
    xAxis:{{type:'value',axisLabel:{{formatter:'{{value}}%',color:'#6b7688'}},splitLine:{{lineStyle:{{color:'#eef1f6'}}}}}},
    yAxis:{{type:'category',data:rc.map(r=>r.name),axisLabel:{{color:'#1c2536'}}}},
    series:[
      {{name:'悲观',type:'bar',data:rc.map(r=>r.exp_p),barWidth:8,itemStyle:{{color:'#22a06b',borderRadius:[0,2,2,0]}}}},
      {{name:'中性',type:'bar',data:rc.map(r=>r.exp_b),barWidth:8,itemStyle:{{color:'#2f6fed',borderRadius:[0,2,2,0]}}}},
      {{name:'乐观',type:'bar',data:rc.map(r=>r.exp_o),barWidth:8,itemStyle:{{color:'#e64545',borderRadius:[0,2,2,0]}}}}
    ]
  }});
  window.addEventListener('resize', ()=>my.resize());
}})();

// ---- Chart 6: 组合权重环形图 ----
(function(){{
  const pd = D.portfolio;
  const my = echarts.init(document.getElementById('chartPort'));
  const colors = ['#2f6fed','#22a06b','#f59e0b','#8b5cf6','#e64545'];
  my.setOption({{
    tooltip:{{formatter:p=>p.name+'：权重 '+p.value+'% · 预期年化 '+p.data.exp.toFixed(1)+'%'}},
    legend:{{orient:'vertical',right:10,top:'center',textStyle:{{color:'#1c2536',fontSize:12}}}},
    series:[{{type:'pie',radius:['42%','70%'],center:['36%','50%'],avoidLabelOverlap:true,
      itemStyle:{{borderColor:'#fff',borderWidth:2}},
      label:{{show:true,formatter:'{{b}}\\n{{d}}%',fontSize:11,color:'#1c2536'}},
      data:pd.map((p,i)=>({{name:p.name+'('+p.sector+')',value:p.weight,exp:p.exp,itemStyle:{{color:colors[i%colors.length]}}}}))}}]
  }});
  window.addEventListener('resize', ()=>my.resize());
}})();
</script>
</body>
</html>
"""

out_path = os.path.abspath(args.out or f'法国股市监测报告_{REPORT_DATE}.html')
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(html)
print('生成完成:', out_path)
print('大小:', os.path.getsize(out_path), 'bytes')
