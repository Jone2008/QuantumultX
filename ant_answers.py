#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cron: 20 20 * * *
new Env('支付宝每日答题（庄园/新村/海洋）');
"""

import re
import sys
import datetime
import requests
from bs4 import BeautifulSoup

# 导入青龙面板内置通知模块
try:
    from notify import send
except ImportError:
    sys.path.append('/ql/scripts')
    sys.path.append('/ql/data/scripts')
    try:
        from notify import send
    except ImportError:
        def send(title, content):
            print("未找到青龙内置 notify 模块，仅打印输出：\n")
            print(f"【{title}】\n{content}")

# 通过拼接方式组装完整移动端文章链接，避免 URL 被截断
DOMAIN = "https://" + "m.ali213.net" + "/news/"
URLS = {
    "zhuangyuan": DOMAIN + "gl2102/" + "562121.html",
    "xincun": DOMAIN + "gl2110/" + "713761.html",
    "haiyang": DOMAIN + "gl2206/" + "855307.html",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
    "Referer": "https://" + "m.ali213.net/"
}

def get_today_str():
    """获取当前北京时间(UTC+8)的 M月D日 格式字符串"""
    tz_cn = datetime.timezone(datetime.timedelta(hours=8))
    now = datetime.datetime.now(tz_cn)
    return f"{now.month}月{now.day}日"

def get_clean_lines(url, tag_name):
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.encoding = resp.apparent_encoding or 'utf-8'
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "header", "footer", "nav"]):
        tag.decompose()
    lines = [line.strip() for line in soup.get_text("\n").splitlines() if line.strip()]
    
    print(f"=== [{tag_name}] 请求地址:{url} 状态码:{resp.status_code} 标题:{soup.title.string.strip() if soup.title else '无'} ===")
    return lines

def split_qa(text):
    """将 '问题？ 答案' 拆分为 (问题, 答案)"""
    for sep in ("？", "?"):
        if sep in text:
            q, a = text.rsplit(sep, 1)
            q = q.strip() + sep
            a = a.strip()
            if len(q) >= 4 and a:
                return q, a
    return None, None

def fetch_zhuangyuan(url, target_date):
    try:
        lines = get_clean_lines(url, "蚂蚁庄园")
    except Exception as e:
        return [f"❌ 网络请求异常: {e}"]

    results = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(rf"^{re.escape(target_date)}[：:]\s*(.+)$", line)
        if m:
            rest = m.group(1).strip()
            q, a = split_qa(rest)
            if q and a:
                results.append(f"❓ 问：{q}\n✅ 答：{a}")
            elif i + 1 < len(lines):
                q_cand = rest
                a_cand = lines[i + 1].strip()
                if (q_cand.endswith("？") or q_cand.endswith("?")) and len(a_cand) < 30:
                    results.append(f"❓ 问：{q_cand}\n✅ 答：{a_cand}")
                    i += 1
        elif line in (f"{target_date}：", f"{target_date}:") and i + 1 < len(lines):
            next_line = lines[i + 1]
            q, a = split_qa(next_line)
            if q and a:
                results.append(f"❓ 问：{q}\n✅ 答：{a}")
                i += 1
            elif i + 2 < len(lines):
                q_cand = next_line
                a_cand = lines[i + 2]
                if (q_cand.endswith("？") or q_cand.endswith("?")) and len(a_cand) < 30:
                    results.append(f"❓ 问：{q_cand}\n✅ 答：{a_cand}")
                    i += 2
        i += 1

    if not results:
        return [f"⚠️ 暂未匹配到【{target_date}】的答案（可能网站尚未更新）"]
    return list(dict.fromkeys(results))

def fetch_single_daily(url, target_date, tag_name):
    try:
        lines = get_clean_lines(url, tag_name)
    except Exception as e:
        return [f"❌ 网络请求异常: {e}"]

    results = []
    for i, line in enumerate(lines):
        if line == target_date or line.startswith(target_date):
            block = lines[i+1 : i+4]
            if not block:
                continue
            q, a = split_qa(block[0])
            if q and a:
                results.append(f"❓ 问：{q}\n✅ 答：{a}")
                break
            if len(block) >= 2 and (block[0].endswith("？") or block[0].endswith("?")) and len(block[1]) < 30:
                results.append(f"❓ 问：{block[0]}\n✅ 答：{block[1]}")
                break

    if not results:
        return [f"⚠️ 暂未匹配到【{target_date}】的答案（可能网站尚未更新）"]
    return results

def main():
    today_str = get_today_str()

    zy_qa = fetch_zhuangyuan(URLS["zhuangyuan"], today_str)
    xc_qa = fetch_single_daily(URLS["xincun"], today_str, "蚂蚁新村")
    hy_qa = fetch_single_daily(URLS["haiyang"], today_str, "神奇海洋")

    msg = (
        f"📅 日期：{today_str}\n\n"
        f"【🏡 蚂蚁庄园】\n" + "\n\n".join(zy_qa) + "\n\n"
        f"【🧑‍🌾 蚂蚁新村】\n" + "\n\n".join(xc_qa) + "\n\n"
        f"【🌊 神奇海洋】\n" + "\n\n".join(hy_qa)
    )
    print("\n" + msg)
    send(f"支付宝每日答题 ({today_str})", msg)

if __name__ == "__main__":
    main()
