# 股票清单（Stock Universe）

Euronext Paris 主要标的的 Yahoo 代码表，按行业分组。**CAC 40 成分会定期调整**，
使用前可用搜索（如"liste CAC 40"）核实最新成分名单；代码以 `xxx.PA` 为准。

## 1. 指数

| 指数 | Yahoo 代码 | 说明 |
|---|---|---|
| CAC 40 | `^FCHI` | 巴黎 40 只最大市值蓝筹 |
| SBF 120 | `^SBF120` | 覆盖更广的 120 只（Yahoo 历史数据稀疏） |
| CAC Next 20 | `^CN20` | CAC 40 之外的次优 20 只 |

## 2. 默认关注列表（快照脚本默认输出）

覆盖各行业代表龙头，可直接用 `--tickers` 覆盖：

| 股票 | 代码 | 行业 | 备注 |
|---|---|---|---|
| 空客 Airbus | `AIR.PA` | 航空制造 | 欧洲航天防务龙头 |
| LVMH | `MC.PA` | 奢侈品 | 全球最大奢侈品集团 |
| 欧莱雅 L'Oréal | `OR.PA` | 美妆消费 | 全球美妆龙头 |
| 道达尔能源 TotalEnergies | `TTE.PA` | 能源 | 综合能源+可再生能源 |
| 赛诺菲 Sanofi | `SAN.PA` | 医药 | 疫苗/罕见病 |
| 赛峰 Safran | `SAF.PA` | 航空发动机 | 高估值成长 |
| 施耐德电气 Schneider | `SU.PA` | 电气/工业自动化 | 电气化+AI 电力概念 |
| 液化空气 Air Liquide | `AI.PA` | 工业气体 | 防御型高确定性 |
| 法国巴黎银行 BNP | `BNP.PA` | 银行 | 欧洲银行龙头之一 |
| 安盛 AXA | `CS.PA` | 保险 | 全球保险巨头 |
| 万喜 Vinci | `DG.PA` | 基建/特许经营 | 防御型 |
| 保乐力加 Pernod Ricard | `RI.PA` | 烈酒 | 高股息 |

## 3. CAC 40 主要成分股（按行业）

### 奢侈品 / 消费
- LVMH `MC.PA`、L'Oréal `OR.PA`、Hermès `EL.PA`、Kering `KER.PA`、Pernod Ricard `RI.PA`、Danone `BN.PA`、Carrefour `CA.PA`

### 工业 / 航空 / 基建
- Airbus `AIR.PA`、Safran `SAF.PA`、Schneider Electric `SU.PA`、Vinci `DG.PA`、Bouygues `EN.PA`、
  Saint-Gobain `SGO.PA`、Legrand `LR.PA`、Alstom `ALO.PA`、Michelin `ML.PA`

### 能源 / 公用事业
- TotalEnergies `TTE.PA`、Engie `ENGI.PA`、Veolia Environnement `VIE.PA`

### 金融
- BNP Paribas `BNP.PA`、Crédit Agricole `ACA.PA`、Société Générale `GLE.PA`、AXA `CS.PA`

### 医药 / 健康
- Sanofi `SAN.PA`

### 科技 / 软件 / 咨询
- Capgemini `CAP.PA`、Dassault Systèmes `DSY.PA`、Atos `ATO.PA`（已出 CAC 40，谨慎使用）、Publicis `PUB.PA`

### 电信 / 媒体
- Orange `ORA.PA`、Vivendi `VIV.PA`

### 汽车 / 移动
- Stellantis `STLAP.PA`（注意：巴黎代码为 STLAP，米兰为 STLAM.MI，纽约为 STLA）、Renault `RNO.PA`

### 地产
- Unibail-Rodamco-Westfield `URW.PA`

## 4. 额外关注（CAC 40 之外但具代表性）

- 达梭航宇 Dassault Aviation `AM.PA`（军工）
- 泰雷兹 Thales `HO.PA`（军工/防务电子）
- 雅高 Accor `AC.PA`（酒店）
- 爱马仕已在列 `EL.PA`
- 中型：Bureau Veritas `BVI.PA`、Eiffage `FGR.PA`、Getlink `GET.PA`、Edenred `EDEN.PA`

## 5. 使用提示

- 代码不确定时，先用 `python scripts/fetch_market_snapshot.py --tickers 猜测代码` 验证能否取到价格与名称。
- 个股中文名映射已在 `fetch_market_snapshot.py` 内置 `CN_NAMES`，新标的可自行补充。
- 报告中标的中文名以代码表为准，避免中英文混用造成歧义。
