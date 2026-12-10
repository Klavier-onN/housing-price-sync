"""Validate the snapshot, run the SQL classification, and write a report."""

import csv
import sqlite3
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "city_month.csv"
REPORTS = ROOT / "reports"


def tenths(value):
    number = Decimal(value) * 10
    if number != number.to_integral_value():
        raise ValueError(f"Index must have at most one decimal place: {value}")
    return int(number)


def load_rows():
    with DATA.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if len(rows) != 70 or len({r["city"] for r in rows}) != 70:
        raise ValueError("Snapshot must contain exactly 70 distinct cities")
    if {r["month"] for r in rows} != {"2025-12"}:
        raise ValueError("Unexpected month in snapshot")
    return [(r["month"], r["city"], tenths(r["new_index"]), tenths(r["resale_index"])) for r in rows]


def run_sql(rows):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE observations(month TEXT, city TEXT PRIMARY KEY, new_tenths INTEGER, resale_tenths INTEGER)")
    db.executemany("INSERT INTO observations VALUES (?, ?, ?, ?)", rows)
    summary = [dict(row) for row in db.execute((ROOT / "sql" / "summary.sql").read_text(encoding="utf-8"))]
    db.close()
    for row in summary:
        if sum(row[key] for key in ("both_up", "both_down", "opposite", "has_flat")) != row["cities"]:
            raise ValueError("Classification counts do not sum to city count")
        for market in ("new", "resale"):
            if sum(row[f"{market}_{direction}"] for direction in ("up", "down", "flat")) != row["cities"]:
                raise ValueError(f"{market} direction counts do not sum to city count")
    return summary


def write_report(summary):
    REPORTS.mkdir(exist_ok=True)
    with (REPORTS / "summary.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    strict, loose = summary
    def line(row):
        same = row["both_up"] + row["both_down"]
        return f'| {row["band_name"]} | {same} ({same / row["cities"]:.1%}) | {row["opposite"]} | {row["has_flat"]} |'
    report = f"""# 70 城新房与二手房环比走势：同向意味着什么？

数据月份：2025 年 12 月；观察单位：城市；样本：70 城。官方来源：[国家统计局月度公告](https://www.stats.gov.cn/sj/zxfb/202601/t20260119_1962319.html)的表 1 和表 2。指数基期均为上月 = 100。

| 判定方式 | 同向城市 | 反向城市 | 至少一项持平 |
| --- | ---: | ---: | ---: |
{line(strict)}
{line(loose)}

| 判定方式 | 新房上涨 | 新房下跌 | 新房持平 | 二手房上涨 | 二手房下跌 | 二手房持平 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 严格 | {strict['new_up']} | {strict['new_down']} | {strict['new_flat']} | {strict['resale_up']} | {strict['resale_down']} | {strict['resale_flat']} |
| 宽松 | {loose['new_up']} | {loose['new_down']} | {loose['new_flat']} | {loose['resale_up']} | {loose['resale_down']} | {loose['resale_flat']} |

同向 = 新房与二手房均上涨或均下跌；反向 = 一涨一跌；其余归为至少一项持平。严格口径只将 100.0 判为持平；宽松口径将 99.9 至 100.1（含端点）判为持平。这是对四舍五入和微小变动的敏感性分析，阈值由研究者指定，不代表统计显著性。

**关键解释：**该月全部 {strict['resale_down']} 城二手房指数低于 100，二手房方向没有城市间变异。因此严格口径下的 {strict['both_down']} 城“双降”恰好等于新房下跌的 {strict['new_down']} 城；82.9% 的同向比例不能用作两类市场存在额外关联的证据。这个单月截面也不适合计算新房与二手房“涨跌方向相关系数”或进行独立性检验。

两种口径下的同向比例之差为 {((strict['both_up'] + strict['both_down']) - (loose['both_up'] + loose['both_down'])) / 70:.1%}。由于城市之间可能相关，且数据只有单月截面，此处不作因果或全国总体推断。官方说明提到无成交城市视为价格水平总体无变动，因此“持平”不一定意味着真实价格完全不变。

运行 `python analyze.py` 可从仓库内的数据快照重新生成本报告及 `summary.csv`。
"""
    (REPORTS / "analysis.md").write_text(report, encoding="utf-8")


def main():
    summary = run_sql(load_rows())
    write_report(summary)
    for row in summary:
        print(row)
    print(f"Wrote {REPORTS / 'analysis.md'}")


if __name__ == "__main__":
    main()
