#!/usr/bin/env python3
"""
港股 IPO 打新提醒
查询正在招股的港股 IPO，输出 markdown 格式报告。
无 IPO 时静默退出（不输出）。
自动确保 OpenD 服务在线。
增加：认购倍数、市盈率（来源 chiefgroup.com.hk），按认购倍数降序排列。
"""
import sys
import os
import re
import subprocess
import time
import logging
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request

# 抑制 futu-api 的日志输出
logging.disable(logging.CRITICAL)

CST = timezone(timedelta(hours=8))
CHIEF_LIST_URL = "https://www.chiefgroup.com.hk/cn/securities/hk-ipo/dp"
CHIEF_DETAIL_URL = "https://www.chiefgroup.com.hk/cn/securities/hk-ipo-detail/dp?symbol={}"

# OpenD 连接配置（可通过环境变量覆盖）
OPEND_HOST = os.getenv("FUTU_OPEND_HOST", "127.0.0.1")
OPEND_PORT = int(os.getenv("FUTU_OPEND_PORT", "11111"))


def ensure_opend_running():
    """确保 OpenD 服务正在运行，未运行则自动启动并等待就绪"""
    try:
        result = subprocess.run(
            ["systemctl", "--user", "is-active", "futuopend.service"],
            capture_output=True, text=True, timeout=5
        )
        if result.stdout.strip() == "active":
            return True
    except Exception:
        pass

    # 服务未运行，尝试启动
    try:
        subprocess.run(
            ["systemctl", "--user", "start", "futuopend.service"],
            capture_output=True, timeout=30
        )
        # 等待 OpenD 就绪（最多 30 秒）
        for _ in range(10):
            time.sleep(3)
            try:
                from futu import OpenQuoteContext, RET_OK
                ctx = OpenQuoteContext(host=OPEND_HOST, port=OPEND_PORT, ai_type=1)
                ret, _ = ctx.get_global_state()
                ctx.close()
                if ret == RET_OK:
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


def fetch_url(url, timeout=15):
    """抓取网页内容"""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_chief_detail(symbol):
    """从 chiefgroup 抓取单只 IPO 的认购倍数和市盈率"""
    try:
        html = fetch_url(CHIEF_DETAIL_URL.format(symbol))
        sub_mult = None
        pe_ratio = None

        # 认购倍数
        m = re.search(r'认购倍数.*?<span>([^<]+)</span>', html, re.DOTALL)
        if m:
            val = m.group(1).strip().replace(",", "")
            try:
                sub_mult = float(val)
            except ValueError:
                pass

        # 市盈率
        m = re.search(r'市盈率.*?<span>([^<]+)</span>', html, re.DOTALL)
        if m:
            val = m.group(1).strip().replace(",", "")
            try:
                pe_ratio = float(val)
            except ValueError:
                pass

        return symbol, sub_mult, pe_ratio
    except Exception:
        return symbol, None, None


def fetch_chief_extra_data():
    """从 chiefgroup 列表页获取正在招股的股票代码，并并发抓取详情"""
    try:
        html = fetch_url(CHIEF_LIST_URL)
        symbols = list(set(re.findall(r'symbol=(\d+)', html)))
        if not symbols:
            return {}
    except Exception:
        return {}

    results = {}
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(fetch_chief_detail, s): s for s in symbols}
        for future in as_completed(futures):
            symbol, sub_mult, pe_ratio = future.result()
            results[symbol] = {"sub_mult": sub_mult, "pe_ratio": pe_ratio}
    return results


def main():
    from futu import OpenQuoteContext, RET_OK, Market

    # 确保 OpenD 在线
    if not ensure_opend_running():
        print("❌ OpenD 服务无法启动，请手动检查", file=sys.stderr)
        sys.exit(1)

    ctx = None
    try:
        ctx = OpenQuoteContext(host=OPEND_HOST, port=OPEND_PORT, ai_type=1)
        ret, data = ctx.get_ipo_list(Market.HK)
        if ret != RET_OK:
            print(f"❌ 获取 IPO 列表失败: {data}", file=sys.stderr)
            sys.exit(1)

        if data is None or data.empty:
            return  # 无数据，静默退出

        now = datetime.now(CST).date()

        # 过滤：正在招股 = 截止日期 >= 今天 且 招股价有效
        rows = []
        for _, row in data.iterrows():
            end_str = str(row.get("apply_end_time", ""))
            ipo_min = row.get("ipo_price_min", 0)
            ipo_max = row.get("ipo_price_max", 0)
            try:
                end_date = datetime.strptime(end_str, "%Y-%m-%d").date()
            except (ValueError, TypeError):
                continue
            if end_date >= now and float(ipo_min) > 0:
                rows.append({
                    "code": str(row["code"]),
                    "name": str(row["name"]),
                    "list_time": str(row.get("list_time", "")),
                    "price_min": float(ipo_min),
                    "price_max": float(ipo_max),
                    "lot_size": int(row.get("lot_size", 0)),
                    "entrance": float(row.get("entrance_price", 0)),
                    "end_date": end_str,
                })

        if not rows:
            return  # 无正在招股的 IPO，静默退出

        # 并发抓取 chiefgroup 的认购倍数和市盈率
        chief_data = fetch_chief_extra_data()

        # 合并数据
        for r in rows:
            code = r["code"]
            # futu 格式 "HK.02723" → 提取纯数字 "2723"
            code_num = re.sub(r'^HK\.', '', code).lstrip("0") or "0"
            extra = chief_data.get(code_num) or chief_data.get(code_num.lstrip("0"))
            if extra:
                r["sub_mult"] = extra["sub_mult"]
                r["pe_ratio"] = extra["pe_ratio"]
            else:
                r["sub_mult"] = None
                r["pe_ratio"] = None

        # 按认购倍数降序排序（无数据的排最后）
        rows.sort(key=lambda x: (x["sub_mult"] is None, -(x["sub_mult"] or 0)))

        # 输出 markdown
        lines = [f"📊 **港股打新提醒** ({now.strftime('%m/%d')})", ""]
        for r in rows:
            if r["price_min"] == r["price_max"]:
                price_str = f"{r['price_min']:.2f}"
            else:
                price_str = f"{r['price_min']:.2f} ~ {r['price_max']:.2f}"

            days_left = (datetime.strptime(r["end_date"], "%Y-%m-%d").date() - now).days
            urgency = "🔴" if days_left <= 1 else "🟡" if days_left <= 3 else "🟢"

            lines.append(f"{urgency} **{r['name']}** ({r['code']})")
            lines.append(f"  招股价：{price_str} HKD")
            lines.append(f"  每手：{r['lot_size']} 股 | 入场费：{r['entrance']:.2f} HKD")

            # 认购倍数和市盈率
            if r["sub_mult"] is not None:
                lines.append(f"  🔥 认购倍数：**{r['sub_mult']:.2f}x**")
            if r["pe_ratio"] is not None:
                pe_str = f"{r['pe_ratio']:.2f}"
                lines.append(f"  📈 市盈率：{pe_str}")

            lines.append(f"  上市：{r['list_time']} | 截止：{r['end_date']}")
            if days_left <= 1:
                lines.append(f"  ⚠️ **明天截止认购！**")
            elif days_left <= 3:
                lines.append(f"  ⏳ 剩余 {days_left} 天")
            lines.append("")

        lines.append(f"共 {len(rows)} 只新股正在招股")
        print("\n".join(lines))

    except Exception as e:
        print(f"❌ 港股 IPO 查询失败: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        if ctx:
            ctx.close()


if __name__ == "__main__":
    main()
