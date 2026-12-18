#!/usr/bin/env python3
"""Regenerate the bilingual READMEs from data/entries.json.

README.md (Simplified Chinese) is the default entry point shown on GitHub;
English readers can switch via README.en.md.

Usage:
    python3 scripts/generate.py
"""
import json
import re
import unicodedata
from collections import Counter
from urllib.parse import quote
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "entries.json"
UPDATED = "2026-12-18"
PREVIEW = 20   # rows shown before the "Show N more" fold
TOP_N = 24     # rows in the "Most popular" table

# Default README.md is Chinese; English lives in README.en.md.
OUTPUT = {"zh": "README.md", "en": "README.en.md"}

# ---------------------------------------------------------------------------
# Taxonomy: (id, English label, 中文标签)
# ---------------------------------------------------------------------------
CATS = {
    "channel": [
        ("ch-official", "Telegram Official", "Telegram 官方"),
        ("ch-clients", "Clients & Themes", "客户端与主题"),
        ("ch-news", "News & Media", "新闻资讯"),
        ("ch-tech", "Tech & AI", "科技与 AI"),
        ("ch-dev", "Development", "编程与开发"),
        ("ch-resources", "Software & Resources", "软件与资源"),
        ("ch-video", "Movies & Music", "影视与音乐"),
        ("ch-books", "Books & Learning", "读书与学习"),
        ("ch-vpn", "VPN & Proxy", "网络与代理"),
        ("ch-crypto", "Crypto & Finance", "加密与金融"),
        ("ch-wallpaper", "Wallpapers & Art", "壁纸与美图"),
        ("ch-fun", "Fun & Entertainment", "搞笑与娱乐"),
        ("ch-deals", "Deals & Freebies", "羊毛与优惠"),
        ("ch-dir", "Directories", "导航与目录"),
        ("ch-jobs", "Jobs & Remote Work", "求职与远程"),
        ("ch-life", "Life & Blogs", "生活与随笔"),
        ("ch-other", "Others", "其他"),
    ],
    "group": [
        ("gr-vpn", "VPN & Proxy", "翻墙与代理"),
        ("gr-software", "Software & Gadgets", "软件与搞机"),
        ("gr-dev", "Dev & Tech", "编程与技术"),
        ("gr-vps", "Hosting & VPS", "主机与服务器"),
        ("gr-media", "Media & Streaming", "影视与流媒体"),
        ("gr-books", "Books & Reading", "读书与阅读"),
        ("gr-crypto", "Crypto & Finance", "加密与金融"),
        ("gr-telegram", "Telegram & Clients", "Telegram 与客户端"),
        ("gr-community", "Communities & Chat", "社区与闲聊"),
        ("gr-region", "Local & Regional", "地区群"),
        ("gr-games", "Games & Anime", "游戏与二次元"),
        ("gr-learning", "Learning & Languages", "学习与语言"),
        ("gr-life", "Life & Hobbies", "生活与兴趣"),
        ("gr-deals", "Deals & Freebies", "羊毛与优惠"),
        ("gr-jobs", "Jobs & Remote Work", "求职与远程"),
        ("gr-other", "Others", "其他"),
    ],
    "bot": [
        ("bot-search", "Search", "综合搜索"),
        ("bot-admin", "Group Admin", "群组管理"),
        ("bot-channel", "Channel Tools", "频道运营"),
        ("bot-giveaway", "Giveaways", "抽奖与活动"),
        ("bot-download", "Media Download", "下载与解析"),
        ("bot-media", "Media & Books", "影音与阅读"),
        ("bot-ai", "AI Assistants", "AI 助手"),
        ("bot-translate", "Translation", "翻译与语言"),
        ("bot-tools", "Utilities", "工具与查询"),
        ("bot-storage", "Files & Storage", "文件与存储"),
        ("bot-rss", "RSS & Feeds", "RSS 订阅"),
        ("bot-crypto", "Crypto & Wallets", "加密与钱包"),
        ("bot-fun", "Games & Fun", "娱乐与游戏"),
        ("bot-official", "Official Bots", "官方机器人"),
        ("bot-other", "Others", "其他"),
    ],
}
CAT_LABEL = {}
for _kind, _rows in CATS.items():
    for _id, _en, _zh in _rows:
        CAT_LABEL[_id] = {"en": _en, "zh": _zh}

KIND_LABEL = {
    "channel": {"en": "channel", "zh": "频道"},
    "group": {"en": "group", "zh": "群组"},
    "bot": {"en": "bot", "zh": "机器人"},
}

# ---------------------------------------------------------------------------
# Hand-curated "Search bots & search groups" table (maintainer-provided copy
# and links). Counts are read live from public t.me preview pages.
# ---------------------------------------------------------------------------
SEARCH_ROWS = [
    {
        "name_en": "SOSO Bot", "name_zh": "SOSO 机器人",
        "link": "https://t.me/soso?start=a_7202424896", "uid": "soso",
        "count": 2511596, "unit": "bot",
        "en": "Switch to a Chinese username, then search groups, channels and videos. "
              "Add the suffix “SOSO” to earn 0.5 USDT. Advertise: "
              "[ad promo](https://t.me/SosoCnBot?start=usecode_ad888)",
        "zh": "先改成中文用户名再搜索群组/频道/视频，带 “SOSO” 后缀可赚取 0.5 USDT，"
              "投放广告：[广告优惠](https://t.me/SosoCnBot?start=usecode_ad888)",
    },
    {
        "name_en": "JISO Bot", "name_zh": "JISO 机器人",
        "link": "https://t.me/jiso?start=a_7202424896", "uid": "jiso",
        "count": 1024004, "unit": "bot",
        "en": "Search groups, channels, movies, music, news and more",
        "zh": "搜索群、频道、影视、音乐、新闻等内容",
    },
    {
        "name_en": "Shenma Search", "name_zh": "神马搜索",
        "link": "https://t.me/smss?start=spread_629488182", "uid": "smss",
        "count": 2782134, "unit": "bot",
        "en": "Send a keyword to find related groups and channels; sign in 7 days in a row to get 3 USDT",
        "zh": "发送词语即可搜索关联群组与频道资源，连续签到一周送 3 USDT",
    },
    {
        "name_en": "Kuai", "name_zh": "快搜",
        "link": "https://t.me/kuai?start=a_3B44YPB", "uid": "kuai",
        "count": 6404390, "unit": "bot",
        "en": "Find interesting groups, channels, videos, music, movies and news: "
              "[ad promo](https://t.me/kuai?start=ad_3B44YPB)",
        "zh": "帮你发现有趣群组、频道、视频、音乐、电影、新闻："
              "[广告优惠](https://t.me/kuai?start=ad_3B44YPB)",
    },
    {
        "name_en": "Super Index (CJSY)", "name_zh": "超级索引",
        "link": "https://t.me/CJSY?start=7202424896", "uid": "cjsy",
        "count": 732133, "unit": "bot",
        "en": "Send a keyword to find related groups and channels",
        "zh": "发送词语即可搜索关联群组与频道资源",
    },
    {
        "name_en": "Chinese Index (TeleTop123)", "name_zh": "中文索引",
        "link": "https://t.me/TeleTop123Bot?start=7202424896", "uid": "teletop123bot",
        "count": 343015, "unit": "bot",
        "en": "Find interesting groups, channels, videos, music, movies and news",
        "zh": "帮你发现有趣群组、频道、视频、音乐、电影、新闻",
    },
    {
        "name_en": "AntSeek", "name_zh": "蚂蚁搜索",
        "link": "https://t.me/antSeekBot?start=ref_NzIwMjQyNDg5Ng", "uid": "antseekbot",
        "count": 2843682, "unit": "bot",
        "en": "Find interesting groups, channels, videos, music, movies and news",
        "zh": "帮你发现有趣群组、频道、视频、音乐、电影、新闻",
    },
    {
        "name_en": "Weiso", "name_zh": "微搜",
        "link": "https://t.me/weiso?start=a_7202424896", "uid": "weiso",
        "count": 868643, "unit": "bot",
        "en": "Find interesting groups, channels, videos, music, movies and news",
        "zh": "帮你发现有趣群组、频道、视频、音乐、电影、新闻",
    },
    {
        "name_en": "JSJS (Jisu)", "name_zh": "极速搜索",
        "link": "https://t.me/jsjs?start=ref294CA1F6", "uid": "jsjs",
        "count": 2640508, "unit": "bot",
        "en": "Find interesting groups, channels, videos, music, movies and news",
        "zh": "帮你发现有趣群组、频道、视频、音乐、电影、新闻",
    },
    {
        "name_en": "RoboSearch", "name_zh": "萝卜搜索",
        "link": "https://t.me/Robosearchbot?start=7202424896", "uid": "robosearchbot",
        "count": 19950, "unit": "bot",
        "en": "Find interesting groups, channels, videos, music, movies and news",
        "zh": "帮你发现有趣群组、频道、视频、音乐、电影、新闻",
    },
    {
        "name_en": "Jimu Search", "name_zh": "积木搜索",
        "link": "https://t.me/jimux?start=ref_7202424896", "uid": "jimux",
        "count": 14201, "unit": "bot",
        "en": "Find interesting groups, channels, videos, music, movies and news",
        "zh": "帮你发现有趣群组、频道、视频、音乐、电影、新闻",
    },
    {
        "name_en": "Search group @sousou20w", "name_zh": "搜索群 @sousou20w",
        "link": "https://t.me/sousou20w",
        "count": 9041, "unit": "group",
        "en": "Search for anything you want inside the group (human verification required to join, to keep spam bots out)",
        "zh": "可以在里面搜索你想要的一切（加群要过人机校验，防止刷子）",
    },
    {
        "name_en": "Search group @jiso5173", "name_zh": "搜索群 @jiso5173",
        "link": "https://t.me/jiso5173",
        "count": 6053, "unit": "group",
        "en": "Search for anything you want inside the group (human verification required to join, to keep spam bots out)",
        "zh": "可以在里面搜索你想要的一切（加群要过人机校验，防止刷子）",
    },
    {
        "name_en": "Search group @seseccavsese", "name_zh": "电报搜索群",
        "link": "https://t.me/seseccavsese",
        "count": 2734, "unit": "group",
        "en": "Search for anything you want inside the group (human verification required to join, to keep spam bots out)",
        "zh": "可以在里面搜索你想要的一切（加群要过人机校验，防止刷子）",
    },
    {
        "name_en": "JiSou (discontinued)", "name_zh": "极搜JiSou",
        "link": "https://t.me/jisou2?start=a_7202424896",
        "count": None, "unit": "bot", "strike": True,
        "en": "Account closed",
        "zh": "已注销",
    },
    {
        "name_en": "Account Planet", "name_zh": "账号星球",
        "link": "https://accboy9tgge.acceboy.com/",
        "count": None, "unit": "web",
        "en": "Overseas accounts: Apple ID, Google, Telegram, X (Twitter), TikTok, Instagram, Facebook and Discord accounts; coupon: tgg666",
        "zh": "海外账号：境外 Apple ID、Google 账号、Telegram、X（推特）、TikTok、Instagram、Facebook、Discord 等社交与通讯账号，优惠券：tgg666",
    },
    {
        "name_en": "🚀 Airport Nav", "name_zh": "🚀机场导航",
        "link": "https://www.vpndaohang.com",
        "count": None, "unit": "web",
        "en": "2026 low-cost high-speed proxy providers, VPN directory and airport navigation",
        "zh": "2026年最新低价高速机场推荐、机场大全、VPN导航、机场导航",
    },
]

# bots that are rendered in the hand-curated search table instead of bot-search
SPECIAL_SEARCH_UIDS = {
    "soso", "jiso", "smss", "kuai", "cjsy", "teletop123bot",
    "antseekbot", "weiso", "jsjs", "robosearchbot", "jimux",
}
SPECIAL_INFO = {r["uid"]: r for r in SEARCH_ROWS if r.get("uid")}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def fmt_count(n):
    """<= 1000 -> exact number; larger -> 1.5k / 12.3k / 2.4M style."""
    if n is None:
        return "—"
    if n <= 1000:
        return str(n)
    if n < 1_000_000:
        v = round(n / 1000, 1)
        if v < 1000:
            return (f"{v:.1f}".rstrip("0").rstrip(".")) + "k"
    v = round(n / 1_000_000, 1)
    return (f"{v:.1f}".rstrip("0").rstrip(".")) + "M"


def char_width(ch):
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def trunc(s, maxw=96):
    if not s:
        return ""
    w = 0
    out = []
    for ch in s:
        cw = char_width(ch)
        if w + cw > maxw:
            return "".join(out).rstrip() + "…"
        out.append(ch)
        w += cw
    return s


def md_escape(s):
    s = s.replace("\\", "\\\\")
    s = s.replace("|", "\\|")
    s = s.replace("[", "\\[").replace("]", "\\]")
    s = s.replace("<", "&lt;").replace(">", "&gt;")
    return s


def md_link(name, url):
    return f"[{md_escape(name)}]({url})"


# ---------------------------------------------------------------------------
# Text resources
# ---------------------------------------------------------------------------
TH = {
    "en": {
        "lang_name": "English",
        "tagline": "A curated list of {total} public Telegram channels, groups and bots — organized by category, "
                   "with subscriber, member and monthly-user counts for every entry.",
        "badges_entries": "entries",
        "badges_updated": "updated",
        "badges_license": "license",
        "blurb": "Every name opens its Telegram page directly. Counts come from public `t.me` preview pages on "
                 "{updated} and change over time: numbers up to 1,000 are shown exactly, larger ones are abbreviated "
                 "(1.5k, 12.3k, 2.4M), and `—` means Telegram does not publish a count for that entry.",
        "stats": "**{channels}** channels · **{groups}** groups · **{bots}** bots · updated {updated}",
        "toc": "Contents",
        "popular": "🔥 Most popular",
        "search": "🔍 Search bots & search groups",
        "search_intro": "Hand-picked Telegram search bots and search groups. Links, descriptions and promo offers "
                        "are provided by the maintainer. **Size** shows monthly users for bots and members for groups; "
                        "`—` means no count is published (closed accounts and external websites).",
        "channels": "Channels",
        "groups": "Groups",
        "bots": "Bots",
        "guide": "Newbie guide (Chinese)",
        "how": "How this list works",
        "how_items": [
            "Entries are compiled from the original `awesome-telegram` README, plus additional public channels, groups "
            "and bots curated with reference to [TGrpg/awesome-telegram](https://github.com/TGrpg/awesome-telegram).",
            "Counts are read from public `t.me/<username>` preview pages on {updated}: bots show **monthly users**, "
            "channels show **subscribers**, groups show **members**.",
            "Dead, private, hijacked, adult, gambling and other low-quality entries were removed during curation.",
            "These files are generated. Edit `data/entries.json` (or open an issue) instead of editing the README by hand.",
        ],
        "contribute": "Contributing",
        "contribute_items": [
            "Want to add a channel, group or bot? Open an issue or a pull request with its `@username` or `t.me` link.",
            "Found a dead, renamed or wrongly categorized entry? Open an issue and mention the current entry name.",
            "Regenerate both READMEs locally with `python3 scripts/generate.py`.",
        ],
        "license": "License",
        "license_text": "[MIT](LICENSE). The list is compiled from public Telegram preview pages and provided as-is; "
                        "counts are snapshots and may be out of date.",
        "col_name": "Name",
        "col_category": "Category",
        "col_size": "Size",
        "col_about": "About",
        "col_subscribers": "Subscribers",
        "col_members": "Members",
        "col_monthly": "Monthly users",
        "col_search_size": "Monthly users / Members",
        "col_desc": "Description",
        "unit_bot": "monthly users",
        "unit_group": "members",
        "unit_channel": "subscribers",
        "unit_web": "",
        "show_more": "Show {n} more",
        "cat_note": "{n} {noun}, sorted by {metric} inside each category.",
        "metric": {"channel": "subscriber count", "group": "member count", "bot": "monthly users"},
        "noun": {"channel": "channels", "group": "groups", "bot": "bots"},
        "footer": "If this list helped you, a ⭐ helps others find it.",
    },
    "zh": {
        "lang_name": "简体中文",
        "tagline": "精选 {total} 个公开的 Telegram 频道、群组与机器人，按类别整理，并标注每个条目的订阅人数、群组成员数或机器人月活人数。",
        "badges_entries": "条目",
        "badges_updated": "更新于",
        "badges_license": "许可",
        "blurb": "点击名称即可直达对应的 Telegram 页面。人数来自 {updated} 抓取的 `t.me` 公开预览页，会随时间变化："
                 "不超过 1000 显示具体数字，超过 1000 使用缩写（1.5k、12.3k、2.4M），`—` 表示 Telegram 未公开该条目的人数。",
        "stats": "**{channels}** 个频道 · **{groups}** 个群组 · **{bots}** 个机器人 · 数据更新于 {updated}",
        "toc": "目录",
        "popular": "🔥 热门推荐",
        "search": "🔍 综合搜索机器人与搜索群",
        "search_intro": "精选的 Telegram 搜索机器人与搜索群，链接、说明文案与广告优惠均按原始表格整理。"
                        "**人数** 列对机器人显示月活、对群组显示成员数；`—` 表示没有公开人数（已注销账号或站外网站）。",
        "channels": "频道",
        "groups": "群组",
        "bots": "机器人",
        "guide": "新手教程",
        "how": "这份列表如何维护",
        "how_items": [
            "条目来自原 `awesome-telegram` 仓库 README，并参考 [TGrpg/awesome-telegram](https://github.com/TGrpg/awesome-telegram) "
            "补充了更多公开的频道、群组与机器人。",
            "人数于 {updated} 读取自公开的 `t.me/<username>` 预览页：机器人显示 **月活人数**，频道显示 **订阅人数**，群组显示 **成员数**。",
            "整理过程中已剔除失效、私有、被抢注、成人、赌博及其他低质量条目。",
            "本文件由脚本生成。如需增删条目，请修改 `data/entries.json` 或提交 issue，不要直接手改 README。",
        ],
        "contribute": "参与贡献",
        "contribute_items": [
            "想收录新的频道、群组或机器人？提交 issue 或 PR，附上 `@username` 或 `t.me` 链接即可。",
            "发现失效、改名或分类错误的条目？提交 issue 并说明当前条目名称。",
            "在本地运行 `python3 scripts/generate.py` 可重新生成中英文两份 README。",
        ],
        "license": "许可协议",
        "license_text": "[MIT](LICENSE)。列表整理自 Telegram 公开预览页，人数为抓取时的快照，可能随时间变化。",
        "col_name": "名称",
        "col_category": "分类",
        "col_size": "人数",
        "col_about": "简介",
        "col_subscribers": "订阅人数",
        "col_members": "成员数",
        "col_monthly": "月活人数",
        "col_search_size": "月活 / 成员",
        "col_desc": "功能描述",
        "unit_bot": "月活",
        "unit_group": "成员",
        "unit_channel": "订阅",
        "unit_web": "",
        "show_more": "展开其余 {n} 个",
        "cat_note": "共 {n} 个{noun}，每个分类内按{metric}从高到低排列。",
        "metric": {"channel": "订阅人数", "group": "成员数", "bot": "月活人数"},
        "noun": {"channel": "频道", "group": "群组", "bot": "机器人"},
        "footer": "如果这份列表对你有帮助，欢迎点个 ⭐。",
    },
}

UNIT_COL = {"channel": "col_subscribers", "group": "col_members", "bot": "col_monthly"}


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def lang_link(lang):
    other = "en" if lang == "zh" else "zh"
    return (f"**[{TH[lang]['lang_name']}]({OUTPUT[lang]})** · "
            f"[{TH[other]['lang_name']}]({OUTPUT[other]})")


def render_search(lang, t):
    rows = []
    for r in SEARCH_ROWS:
        name = r[f"name_{lang}"]
        if r.get("strike"):
            name_md = f"~~{md_escape(name)}~~ ~~{md_link('@jisou', r['link'])}~~"
        else:
            name_md = md_link(name, r["link"])
        size = fmt_count(r["count"])
        desc = r[lang]
        rows.append(f"| {name_md} | {size} | {desc} |")
    header = (f"| {t['col_name']} | {t['col_search_size']} | {t['col_desc']} |\n"
              f"| --- | ---: | --- |")
    return "\n".join([header] + rows)


def render_popular(lang, entries, t):
    top = sorted([e for e in entries if e.get("count")], key=lambda x: -x["count"])[:TOP_N]
    lines = [f"| {t['col_name']} | {t['col_category']} | {t['col_size']} | {t['col_about']} |",
             "| --- | --- | ---: | --- |"]
    for e in top:
        cat = f"{KIND_LABEL[e['kind']][lang]} · {CAT_LABEL[e['cat']][lang]}"
        desc = md_escape(trunc(e.get("desc") or "", 76))
        name, link = e["name"], e["link"]
        sp = SPECIAL_INFO.get(e["uid"])
        if sp:
            name, link = sp[f"name_{lang}"], sp["link"]
        lines.append(f"| {md_link(name, link)} | {cat} | {fmt_count(e['count'])} | {desc} |")
    return "\n".join(lines)


def render_category(lang, kind, cat, rows, t):
    head = [f"| {t['col_name']} | {t[UNIT_COL[kind]]} | {t['col_about']} |",
            "| --- | ---: | --- |"]

    def row(e):
        desc = md_escape(trunc(e.get("desc") or "", 96))
        return f"| {md_link(e['name'], e['link'])} | {fmt_count(e.get('count'))} | {desc} |"

    if len(rows) <= PREVIEW:
        return "\n".join(head + [row(e) for e in rows])
    visible = rows[:PREVIEW]
    rest = rows[PREVIEW:]
    out = head + [row(e) for e in visible]
    out += ["", "<details>", f"<summary>{t['show_more'].format(n=len(rest))}</summary>", ""]
    out += head + [row(e) for e in rest]
    out += ["", "</details>"]
    return "\n".join(out)


def build(lang, entries, visible, counts):
    t = TH[lang]
    total = len(visible)
    ch, gr, bt = counts["channel"], counts["group"], counts["bot"]
    L = []
    a = L.append

    # ---- header ----
    a("<div align=\"center\">")
    a("")
    a("# Awesome Telegram [![Awesome](https://awesome.re/badge.svg)](https://awesome.re)")
    a("")
    a(t["tagline"].format(total=total))
    a("")
    a(lang_link(lang))
    a("")
    a(f"[![Entries](https://img.shields.io/badge/{quote(t['badges_entries'])}-{total}-2AABEE?logo=telegram&logoColor=white)](#contents)")
    a(f"[![Updated](https://img.shields.io/badge/{quote(t['badges_updated'])}-{UPDATED}-brightgreen)](#how-it-works)")
    a(f"[![License](https://img.shields.io/badge/{quote(t['badges_license'])}-MIT-blue.svg)](LICENSE)")
    a("")
    a("</div>")
    a("")
    a(f"> {t['blurb'].format(updated=UPDATED)}")
    a("")
    a(t["stats"].format(channels=ch, groups=gr, bots=bt, updated=UPDATED))
    a("")

    # ---- contents ----
    a("<a id=\"contents\"></a>")
    a("")
    a(f"## {t['toc']}")
    a("")
    a(f"- [{t['search']}](#search-bots)")
    a(f"- [{t['popular']}](#popular)")
    a(f"- [{t['channels']}](#channel) ({ch})")
    for cid, cen, czh in CATS["channel"]:
        n = counts.get(cid, 0)
        if n:
            a(f"  - [{cen if lang == 'en' else czh}](#{cid}) ({n})")
    a(f"- [{t['groups']}](#group) ({gr})")
    for cid, cen, czh in CATS["group"]:
        n = counts.get(cid, 0)
        if n:
            a(f"  - [{cen if lang == 'en' else czh}](#{cid}) ({n})")
    a(f"- [{t['bots']}](#bot) ({bt})")
    for cid, cen, czh in CATS["bot"]:
        n = counts.get(cid, 0)
        if n:
            a(f"  - [{cen if lang == 'en' else czh}](#{cid}) ({n})")
    a(f"- [{t['guide']}](docs/guide.zh-CN.md)")
    a(f"- [{t['how']}](#how-it-works)")
    a(f"- [{t['contribute']}](#contributing)")
    a(f"- [{t['license']}](#license)")
    a("")

    # ---- search bots (top priority) ----
    a("<a id=\"search-bots\"></a>")
    a("")
    a(f"## {t['search']}")
    a("")
    a(t["search_intro"])
    a("")
    a(render_search(lang, t))
    a("")

    # ---- popular ----
    a("<a id=\"popular\"></a>")
    a("")
    a(f"## {t['popular']}")
    a("")
    a(render_popular(lang, visible, t))
    a("")

    # ---- channels / groups / bots ----
    section_ids = [("channel", "channels"), ("group", "groups"), ("bot", "bots")]
    for kind, key in section_ids:
        n = counts[kind]
        a(f"<a id=\"{kind}\"></a>")
        a("")
        a(f"## {t[key]}")
        a("")
        a(f"*{t['cat_note'].format(n=n, noun=t['noun'][kind], metric=t['metric'][kind])}*")
        a("")
        for cid, cen, czh in CATS[kind]:
            rows = [e for e in entries if e["kind"] == kind and e["cat"] == cid and e["uid"] not in SPECIAL_SEARCH_UIDS]
            if not rows:
                continue
            rows.sort(key=lambda e: (-(e.get("count") or 0), e["name"].lower()))
            a(f"<a id=\"{cid}\"></a>")
            a("")
            a(f"### {cen if lang == 'en' else czh}")
            a("")
            a(render_category(lang, kind, cid, rows, t))
            a("")

    # ---- footer ----
    a("<a id=\"how-it-works\"></a>")
    a("")
    a(f"## {t['how']}")
    a("")
    for item in t["how_items"]:
        a(f"- {item.format(updated=UPDATED)}")
    a("")

    a("<a id=\"contributing\"></a>")
    a("")
    a(f"## {t['contribute']}")
    a("")
    for item in t["contribute_items"]:
        a(f"- {item}")
    a("")

    a("<a id=\"license\"></a>")
    a("")
    a(f"## {t['license']}")
    a("")
    a(t["license_text"])
    a("")
    a(f"<div align=\"center\"><sub>{t['footer']}</sub></div>")
    a("")

    # collapse 3+ blank lines
    text = "\n".join(L)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def main():
    entries = json.load(open(DATA, encoding="utf-8"))
    visible = [e for e in entries
               if not (e["kind"] == "bot" and e["uid"] in SPECIAL_SEARCH_UIDS)]
    counts = Counter(e["kind"] for e in visible)
    counts.update(Counter(e["cat"] for e in visible))
    counts.update({cid: 0 for rows in CATS.values() for cid, _, _ in rows})

    for lang in ("zh", "en"):
        text = build(lang, entries, visible, counts)
        out = ROOT / OUTPUT[lang]
        out.write_text(text, encoding="utf-8")
        print(f"{out.name}: {len(text.splitlines())} lines, {len(text)} chars")
    print("entries:", dict(Counter(e["kind"] for e in visible)))


if __name__ == "__main__":
    main()
