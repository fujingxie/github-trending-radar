#!/usr/bin/env python3
"""每日 GitHub 新项目涨星榜收集。只用标准库。
数据源：
  1) GitHub 搜索 API：近 7 天 / 近 30 天新建、按星数排序
  2) GitHub Trending（日榜）：页面上的 "stars today"
输出：
  日报/YYYY-MM-DD.html 中文 HTML 日报（日报/index.html 为往期目录）
  data/洞察/YYYY-MM-DD.json 需求洞察（Claude 每天写入，渲染进日报）
  data/YYYY-MM-DD.json 当天原始数据
  data/history.json    每个仓库每次采集的星数，用来算相邻采样增星
可选：设置环境变量 GITHUB_TOKEN 提高 API 限额。
中文化：简介翻译存在 data/zh.json（{"owner/repo": "中文简介", "topic:xxx": "中文话题"}）。
  未翻译条目会写到 data/待翻译.json，补进 zh.json 后运行 `python3 collect.py --render` 重新生成日报。
"""
import json, os, re, sys, time, html, datetime as dt, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
TODAY = dt.date.today()
UA = {"User-Agent": "demand-miner/1.0", "Accept": "application/vnd.github+json"}
if os.environ.get("GITHUB_TOKEN"):
    UA["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

def get(url, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            if i == retries - 1:
                print("请求失败:", url, e, file=sys.stderr); return None
            time.sleep(5 * (i + 1))

def search_new(days, n=50):
    since = (TODAY - dt.timedelta(days=days)).isoformat()
    q = urllib.parse.quote(f"created:>={since} stars:>20")
    out = []
    for page in (1, 2):
        txt = get(f"https://api.github.com/search/repositories?q={q}&sort=stars&order=desc&per_page=50&page={page}")
        if not txt: break
        out += json.loads(txt).get("items", [])
        if len(out) >= n: break
        time.sleep(3)
    res = []
    for it in out[:n]:
        created = dt.datetime.strptime(it["created_at"][:10], "%Y-%m-%d").date()
        age = max((TODAY - created).days, 1)
        res.append({
            "name": it["full_name"], "url": it["html_url"],
            "desc": (it.get("description") or "").strip(),
            "lang": it.get("language") or "", "topics": it.get("topics", [])[:6],
            "stars": it["stargazers_count"], "forks": it["forks_count"],
            "created": str(created), "age_days": age,
            "stars_per_day": round(it["stargazers_count"] / age, 1),
            "homepage": it.get("homepage") or "",
        })
    return res

def trending(since="daily"):
    txt = get(f"https://github.com/trending?since={since}")
    if not txt: return []
    res = []
    for art in txt.split('<article class="Box-row">')[1:]:
        m = re.search(r'<h2[^>]*>\s*<a[^>]*href="/([^"]+)"', art)
        if not m: continue
        name = m.group(1).strip()
        d = re.search(r'<p class="col-9[^"]*">(.*?)</p>', art, re.S)
        desc = html.unescape(re.sub(r"<[^>]+>", "", d.group(1))).strip() if d else ""
        lang = re.search(r'itemprop="programmingLanguage">([^<]+)<', art)
        tot = re.search(r'href="/[^"]+/stargazers"[^>]*>.*?</svg>\s*([\d,]+)', art, re.S)
        today = re.search(r'([\d,]+)\s+stars? (today|this week|this month)', art)
        res.append({
            "name": name, "url": "https://github.com/" + name, "desc": desc,
            "lang": lang.group(1).strip() if lang else "",
            "stars": int(tot.group(1).replace(",", "")) if tot else None,
            "stars_gained": int(today.group(1).replace(",", "")) if today else 0,
        })
    return res

def main():
    print("收集中…")
    new7 = search_new(7); time.sleep(3)
    new30 = search_new(30)
    trend = trending("daily")

    # 历史 & 相邻采样增星
    hp = os.path.join(ROOT, "data", "history.json")
    hist = json.load(open(hp)) if os.path.exists(hp) else {}
    yday = (TODAY - dt.timedelta(days=1)).isoformat()
    def delta(name, stars):
        h = hist.get(name, {})
        prev = [d for d in sorted(h) if d < TODAY.isoformat()]
        return (stars - h[prev[-1]]) if prev and stars is not None else None
    for lst in (new7, new30, trend):
        for r in lst:
            r["delta"] = delta(r["name"], r.get("stars"))
    for lst in (new7, new30, trend):
        for r in lst:
            if r.get("stars") is not None:
                hist.setdefault(r["name"], {})[TODAY.isoformat()] = r["stars"]
    json.dump(hist, open(hp, "w"), ensure_ascii=False)
    json.dump({"date": str(TODAY), "new_7d": new7, "new_30d": new30, "trending": trend},
              open(os.path.join(ROOT, "data", f"{TODAY}.json"), "w"), ensure_ascii=False, indent=1)
    render()

def load_zh():
    zp = os.path.join(ROOT, "data", "zh.json")
    return json.load(open(zp)) if os.path.exists(zp) else {}

def render():
    """用当天数据 + 翻译缓存 data/zh.json 生成中文日报；没翻译的写到 data/待翻译.json"""
    from collections import Counter
    dp = os.path.join(ROOT, "data", f"{TODAY}.json")
    D = json.load(open(dp)); new7, new30, trend = D["new_7d"], D["new_30d"], D["trending"]
    hist = json.load(open(os.path.join(ROOT, "data", "history.json")))
    zh = load_zh(); todo = {}
    def tr(key, en):
        if not en: return "（作者未写简介）"
        if key in zh: return zh[key]
        if re.search(r"[\u4e00-\u9fff]", en) and not re.search(r"[a-zA-Z]{4,}.*[a-zA-Z]{4,}.*[a-zA-Z]{4,}", en):
            return en
        todo[key] = en; return en

    first_seen = {n for n, h in hist.items() if min(h) == TODAY.isoformat()}
    if not any(d < TODAY.isoformat() for h in hist.values() for d in h):
        first_seen = None  # 第一天建档，没有可比较的历史
    c = Counter(t for r in new7 + new30 for t in r["topics"])
    for t, n in c.most_common(40):
        if "topic:" + t not in zh: todo["topic:" + t] = t
    cz = Counter()
    for t, n in c.items(): cz[zh.get("topic:" + t, t)] += n
    from report_html import render_day
    out = render_day(ROOT, TODAY.isoformat(), new7, new30, trend, tr, zh, first_seen, cz.most_common(30))
    json.dump(todo, open(os.path.join(ROOT, "data", "待翻译.json"), "w"), ensure_ascii=False, indent=1)
    print("完成:", out, f"trending={len(trend)} new7={len(new7)} new30={len(new30)} 待翻译={len(todo)}")

if __name__ == "__main__":
    if "--render" in sys.argv:
        if len(sys.argv) > 2 and sys.argv[-1] != "--render":
            TODAY = dt.date.fromisoformat(sys.argv[-1])
        render()
    else:
        main()
