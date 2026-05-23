# chiefgroup.com.hk IPO 数据抓取

futu-api 的 `get_ipo_list` 不提供**认购倍数**和**市盈率**，这些数据可从致富证券 (chiefgroup.com.hk) 网页抓取补充。

## 数据源 URL

- **列表页**：`https://www.chiefgroup.com.hk/cn/securities/hk-ipo/dp` — 所有正在招股的股票代码
- **详情页**：`https://www.chiefgroup.com.hk/cn/securities/hk-ipo-detail/dp?symbol={code}` — 单只 IPO 详细数据

页面为服务端渲染 HTML（非 SPA），`urllib` 即可抓取，无需浏览器。

## HTML 结构

详情页数据在 `<table class="ipo-detail-table coln-2">` 中，每行格式：

```html
<tr>
    <td>认购倍数</td>
    <td><span>234.59</span></td>
</tr>
<tr>
    <td>市盈率</td>
    <td><span>-23.13</span></td>
</tr>
```

其他可用字段：招股价、上市价、每手股数、入场费、招股日期、上市日期、一手中籤率、申请人数。

## 正则提取

```python
import re

# 认购倍数
m = re.search(r'认购倍数.*?<span>([^<]+)</span>', html, re.DOTALL)
sub_mult = float(m.group(1).strip().replace(",", "")) if m else None

# 市盈率
m = re.search(r'市盈率.*?<span>([^<]+)</span>', html, re.DOTALL)
pe_ratio = float(m.group(1).strip().replace(",", "")) if m else None
```

## 代码匹配（关键陷阱）

futu-api 代码格式 `HK.02723`，chiefgroup 用纯数字 `2723`。匹配时必须：

```python
import re
code_num = re.sub(r'^HK\.', '', futu_code).lstrip("0") or "0"
# "HK.02723" → "2723", "HK.00901" → "901"
```

列表页提取的 symbol 直接就是纯数字，无需转换。

## 并发抓取

详情页需逐只抓取，用 `ThreadPoolExecutor` 并发（max_workers=6 对同一域名较安全）：

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def fetch_chief_detail(symbol):
    html = fetch_url(CHIEF_DETAIL_URL.format(symbol))
    # ... extract sub_mult, pe_ratio ...
    return symbol, sub_mult, pe_ratio

with ThreadPoolExecutor(max_workers=6) as executor:
    futures = {executor.submit(fetch_chief_detail, s): s for s in symbols}
    for future in as_completed(futures):
        symbol, sub_mult, pe_ratio = future.result()
        results[symbol] = {"sub_mult": sub_mult, "pe_ratio": pe_ratio}
```
