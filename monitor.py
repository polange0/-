import json
import os
from datetime import datetime
from pathlib import Path

import requests

# ================= 配置区域 =================
USER_CODE = "yyktkkw6cx88m6b2056ca"          # 全能的野人
API_URL = "https://c.10jqka.com.cn/user_center/open/api/content/v2/get_by_uid"
WECOM_WEBHOOK = os.getenv("WECOM_WEBHOOK", "")  # 企业微信机器人地址
SEEN_FILE = Path("seen_posts.json")
# ===========================================

HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://c.10jqka.com.cn/",
}


def load_seen() -> set:
    if SEEN_FILE.exists():
        try:
            return set(json.loads(SEEN_FILE.read_text(encoding="utf-8")))
        except Exception:
            return set()
    return set()


def save_seen(seen: set):
    # 只保留最近 500 条，防止文件无限增大
    data = list(seen)[-500:]
    SEEN_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_latest_posts(limit: int = 10) -> list:
    payload = {"user_code": USER_CODE}
    try:
        resp = requests.post(API_URL, headers=HEADERS, json=payload, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status_code") != 0:
            print("接口返回异常:", data.get("status_msg"))
            return []
        return data.get("data", {}).get("contents", [])[:limit]
    except Exception as e:
        print("请求失败:", e)
        return []


def format_time(ms_timestamp: int) -> str:
    try:
        return datetime.fromtimestamp(ms_timestamp / 1000).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return str(ms_timestamp)


def send_wecom(content: str):
    if not WECOM_WEBHOOK:
        print("未配置企业微信 Webhook，仅打印：")
        print(content)
        print("-" * 50)
        return

    data = {
        "msgtype": "markdown",
        "markdown": {"content": content}
    }
    try:
        r = requests.post(WECOM_WEBHOOK, json=data, timeout=10)
        print("企业微信推送结果:", r.status_code, r.text[:120])
    except Exception as e:
        print("推送失败:", e)


def main():
    seen = load_seen()
    posts = fetch_latest_posts(limit=10)

    if not posts:
        print("没有获取到动态")
        return

    new_count = 0
    for post in posts:
        info = post.get("info", {})
        post_id = str(info.get("id", ""))
        
        # 过滤条件
        if not post_id or post_id in seen:
            continue
        if info.get("top") is True:          # 过滤置顶帖
            continue

        # 提取信息
        content = post.get("abstract", {}).get("content", "").strip()
        ctime = format_time(info.get("ctime", 0))
        like = post.get("stat", {}).get("like_num", 0)
        comment = post.get("stat", {}).get("comment_num", 0)
        forward = post.get("stat", {}).get("forward_num", 0)
        jump_url = info.get("pc_jump_url") or info.get("jump_url") or ""

        # 更丰富的 Markdown 格式
        md = f"""### 📢 全能的野人 新发帖

**时间**：{ctime}

{content}

---
👍 **{like}**  |  💬 **{comment}**  |  🔄 **{forward}**

🔗 [点击查看原文]({jump_url})
"""
        send_wecom(md)
        seen.add(post_id)
        new_count += 1
        print(f"发现新帖子并推送: {post_id}")

    if new_count:
        save_seen(seen)
        print(f"本次共推送 {new_count} 条新动态")
    else:
        print("没有新动态")


if __name__ == "__main__":
    main()
