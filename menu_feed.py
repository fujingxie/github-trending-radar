#!/usr/bin/env python3
"""把已完成的 GitHub 日报发布成菜单栏应用可读取的每日快照。"""

import argparse
import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent


class PublishError(Exception):
    pass


def load_json(path):
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise PublishError(f"无法读取 {path}: {exc}") from exc


def publish_day(root, day, allow_fallback=False, replace=False):
    root = Path(root)
    try:
        dt.date.fromisoformat(day)
    except ValueError as exc:
        raise PublishError(f"日期格式错误: {day}") from exc
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise PublishError(f"日期格式错误: {day}")

    target = root / "data" / "menu_feed" / f"{day}.json"
    if target.exists() and not replace:
        return target

    source = load_json(root / "data" / f"{day}.json")
    if source.get("date") != day:
        raise PublishError(f"{day} 原始数据的日期不匹配")
    trending = source.get("trending")
    if not isinstance(trending, list) or not trending:
        raise PublishError(f"{day} 的今日热榜为空")

    insight = load_json(root / "data" / "洞察" / f"{day}.json")
    if not all(isinstance(insight.get(key), list) and insight[key] for key in ("highlights", "trends", "opportunities")):
        raise PublishError(f"{day} 的需求洞察不完整")
    if not (root / "日报" / f"{day}.html").is_file():
        raise PublishError(f"{day} 的 HTML 日报不存在")

    if not allow_fallback:
        pending = load_json(root / "data" / "待翻译.json")
        if pending:
            raise PublishError(f"待翻译仍有 {len(pending)} 条，不能发布 {day}")

    copy_path = root / "data" / "menu_copy" / f"{day}.json"
    copy = load_json(copy_path) if copy_path.exists() else {}
    if not isinstance(copy, dict):
        raise PublishError(f"菜单栏文案格式错误: {copy_path}")
    zh = load_json(root / "data" / "zh.json") if allow_fallback else {}
    entries = []
    if any(not isinstance(item, dict) or not isinstance(item.get("stars_gained"), int) for item in trending):
        raise PublishError(f"{day} 的热榜涨星数据格式错误")
    for item in sorted(trending, key=lambda row: -row["stars_gained"]):
        name = item.get("name", "")
        url = item.get("url", "")
        gained = item.get("stars_gained")
        parsed = urlsplit(url) if isinstance(url, str) else None
        if not isinstance(name, str) or "/" not in name or parsed is None or parsed.scheme != "https" or parsed.hostname != "github.com":
            raise PublishError(f"{day} 的热榜项目格式错误: {name}")
        if not isinstance(gained, int) or gained < 0:
            raise PublishError(f"{day} 的涨星数无效: {name}")

        own_copy = copy.get(name)
        if own_copy is None:
            if not allow_fallback:
                raise PublishError(f"缺少菜单栏文案: {name}")
            description = zh.get(name) or item.get("desc") or ""
            fact = description if re.search(r"[\u4e00-\u9fff]", description) else "暂无可靠中文介绍，请打开项目查看原文"
            analogy = ""
            needs_review = fact.startswith("暂无可靠中文介绍")
        else:
            if not isinstance(own_copy, dict):
                raise PublishError(f"菜单栏文案格式错误: {name}")
            analogy = str(own_copy.get("analogy") or "").strip()
            fact = str(own_copy.get("fact") or "").strip()
            needs_review = own_copy.get("needs_review", False)
            if not fact or not re.search(r"[\u4e00-\u9fff]", fact):
                raise PublishError(f"项目介绍缺失或不是中文: {name}")
            if len(analogy) > 50 or len(fact) > 70:
                raise PublishError(f"菜单栏文案过长: {name}")
            if not isinstance(needs_review, bool):
                raise PublishError(f"needs_review 必须是布尔值: {name}")

        entries.append({
            "name": name,
            "url": url,
            "language": item.get("lang") or "",
            "stars_gained": gained,
            "analogy": analogy,
            "fact": fact,
            "needs_review": needs_review,
        })

    payload = {
        "version": 1,
        "date": day,
        "published_at": dt.datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
        "entries": entries,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, prefix=f".{day}.", suffix=".tmp", delete=False) as file:
            temp = Path(file.name)
            json.dump(payload, file, ensure_ascii=False, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, target)
    except OSError as exc:
        raise PublishError(f"写入菜单栏快照失败: {target}: {exc}") from exc
    finally:
        if temp and temp.exists():
            temp.unlink()
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("publish", "backfill"))
    parser.add_argument("day", nargs="?", help="北京时间 YYYY-MM-DD；publish 默认为今天")
    parser.add_argument("--replace", action="store_true", help="覆盖已发布的当天快照")
    args = parser.parse_args()
    if args.command == "publish":
        day = args.day or dt.datetime.now(ZoneInfo("Asia/Shanghai")).date().isoformat()
        print(publish_day(ROOT, day, replace=args.replace))
        return
    days = sorted(path.stem for path in (ROOT / "data").glob("????-??-??.json"))
    count = 0
    for day in days:
        try:
            path = publish_day(ROOT, day, allow_fallback=True, replace=args.replace)
            print(path)
            count += 1
        except PublishError as exc:
            print(f"跳过 {day}: {exc}")
    print(f"历史快照：{count} 天")


if __name__ == "__main__":
    try:
        main()
    except PublishError as exc:
        raise SystemExit(str(exc)) from exc
