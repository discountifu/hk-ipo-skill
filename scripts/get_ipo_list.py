#!/usr/bin/env python3
"""
获取港股 IPO 列表

功能：获取港股市场的 IPO 信息列表
用法：python get_ipo_list.py [--json]

接口限制：
- 每 30 秒内最多请求 60 次
"""
import argparse
import json
import sys
import os

# OpenD 连接配置
OPEND_HOST = os.getenv("FUTU_OPEND_HOST", "127.0.0.1")
OPEND_PORT = int(os.getenv("FUTU_OPEND_PORT", "11111"))


def get_ipo_list(output_json=False):
    from futu import OpenQuoteContext, RET_OK, Market

    ctx = None
    try:
        ctx = OpenQuoteContext(host=OPEND_HOST, port=OPEND_PORT, ai_type=1)
        ret, data = ctx.get_ipo_list(Market.HK)
        if ret != RET_OK:
            msg = f"获取 IPO 列表失败: {data}"
            if output_json:
                print(json.dumps({"error": msg}, ensure_ascii=False))
            else:
                print(f"错误: {msg}")
            sys.exit(1)

        if data is None or data.empty:
            if output_json:
                print(json.dumps({"market": "HK", "data": []}))
            else:
                print("无 IPO 数据")
            return

        if output_json:
            records = data.to_dict(orient="records")
            print(json.dumps({"market": "HK", "data": records}, ensure_ascii=False, default=str))
        else:
            print("=" * 70)
            print("IPO 列表 - 港股")
            print("=" * 70)
            print(data.to_string(index=False))
            print(f"\n共 {len(data)} 条记录")
            print("=" * 70)

    except Exception as e:
        if output_json:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
        else:
            print(f"错误: {e}")
        sys.exit(1)
    finally:
        if ctx:
            ctx.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="获取港股 IPO 列表")
    parser.add_argument("--json", action="store_true", dest="output_json", help="输出 JSON 格式")
    args = parser.parse_args()
    get_ipo_list(args.output_json)
