import json
import os
import re
import sys
from typing import Dict, List, Optional, Tuple
import time

import requests


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMAGES_DIR = os.path.join(ROOT, "images")
INDEX_PATH = os.path.join(IMAGES_DIR, "index.json")
CARDS_PATH = os.path.join(ROOT, "data", "cards_en.json")

# 使用维基共享的媒体API检索 Rider–Waite 图像
# 参考： https://www.mediawiki.org/wiki/API:Images

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
# 依次尝试多个常见分类名，避免单一分类名变化导致抓取不到
RW_CATEGORIES = [
    "Category:Tarot cards from the Rider–Waite–Smith deck",
    "Category:Tarot cards from the Rider–Waite deck",
    "Category:Rider–Waite tarot cards",
    "Category:Rider-Waite tarot cards",
]


def ensure_dir():
    os.makedirs(IMAGES_DIR, exist_ok=True)


def load_cards() -> List[Dict]:
    if not os.path.exists(CARDS_PATH):
        raise FileNotFoundError("未找到 data/cards_en.json，请先运行 download_tarot_meanings.py")
    with open(CARDS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def list_category_files() -> List[str]:
    print("查询维基共享分类下的文件 ...")
    session = requests.Session()
    session.headers.update(HEADERS)
    for category in RW_CATEGORIES:
        cmcontinue = None
        files: List[str] = []
        while True:
            params = {
                "action": "query",
                "format": "json",
                "list": "categorymembers",
                "cmtitle": category,
                "cmlimit": "500",
                "cmtype": "file",
            }
            if cmcontinue:
                params["cmcontinue"] = cmcontinue
            r = session.get(COMMONS_API, params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
            members = data.get("query", {}).get("categorymembers", [])
            for m in members:
                title = m.get("title")
                if title:
                    files.append(title)
            cmcontinue = data.get("continue", {}).get("cmcontinue")
            if not cmcontinue:
                break
        if files:
            print(f"分类 {category} 找到文件 {len(files)} 个")
            return files
        else:
            print(f"分类 {category} 未找到文件，尝试下一个分类…")

    # 作为兜底：搜索包含 "RWS Tarot" 的文件
    print("分类均为空，使用全文搜索兜底…")
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": "RWS Tarot",
        "gsrlimit": "500",
        "gsrnamespace": "6",  # File
        "prop": "info",
    }
    r = session.get(COMMONS_API, params=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    pages = data.get("query", {}).get("pages", {})
    files = [p.get("title") for _, p in pages.items() if p.get("title")]
    print(f"搜索兜底找到文件 {len(files)} 个")
    return files


HEADERS = {"User-Agent": "TarotGame/1.0 (tarot demo; contact: local)"}


def request_with_retries(method: str, url: str, *, session: Optional[requests.Session] = None, retries: int = 3, backoff_seconds: float = 1.0, **kwargs) -> requests.Response:
    last_exc: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            if session is not None:
                resp = session.request(method=method, url=url, **kwargs)
            else:
                resp = requests.request(method=method, url=url, **kwargs)
            return resp
        except Exception as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(backoff_seconds * attempt)
            else:
                raise
    # Should not reach here
    raise last_exc  # type: ignore[misc]


def get_original_url(title: str) -> Optional[str]:
    params = {
        "action": "query",
        "format": "json",
        "prop": "imageinfo",
        "titles": title,
        "iiprop": "url",
        "iiurlwidth": "2000",
        "iiurlheight": "2000",
    }
    r = request_with_retries("GET", COMMONS_API, session=None, params=params, timeout=30, headers=HEADERS)
    r.raise_for_status()
    data = r.json()
    pages = data.get("query", {}).get("pages", {})
    for _, page in pages.items():
        infos = page.get("imageinfo")
        if not infos:
            continue
        # 优先取原图url
        url = infos[0].get("url") or infos[0].get("descriptionurl")
        if url:
            return url
    return None


def normalize_filename(name: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9_\-]+", "_", name.strip())
    base = re.sub(r"_+", "_", base).strip("_")
    return f"{base}.jpg"


def number_to_word(n: int) -> Optional[str]:
    mapping = {
        1: "Ace",
        2: "Two",
        3: "Three",
        4: "Four",
        5: "Five",
        6: "Six",
        7: "Seven",
        8: "Eight",
        9: "Nine",
        10: "Ten",
    }
    return mapping.get(n)


def rank_to_number_and_titles(rank: Optional[str]) -> Tuple[Optional[str], List[str]]:
    if not rank:
        return None, []
    if isinstance(rank, int):
        if 1 <= rank <= 10:
            num2d = f"{rank:02d}"
            titles = [str(rank)]
            word = number_to_word(rank)
            if word:
                titles.append(word)
            if rank == 1:
                titles.append("Ace")
            return num2d, titles
        return None, [str(rank)]
    r = str(rank).strip().lower()
    mapping_numbers = {
        "ace": "01",
        "two": "02",
        "three": "03",
        "four": "04",
        "five": "05",
        "six": "06",
        "seven": "07",
        "eight": "08",
        "nine": "09",
        "ten": "10",
    }
    court_titles = {
        "page": "Page",
        "knight": "Knight",
        "queen": "Queen",
        "king": "King",
    }
    if r in mapping_numbers:
        # 也加入阿拉伯数字形式方便匹配
        n = int(mapping_numbers[r])
        return mapping_numbers[r], [r.title(), str(n)]
    if r in court_titles:
        return None, [court_titles[r]]
    # 未知：返回首字母大写版本
    return None, [r.title()]


def suit_variants(suit: Optional[str]) -> List[str]:
    if not suit:
        return []
    s = suit.strip().lower()
    base = s.title()
    # "Pentacles" 在部分文件中使用 "Coins" 或 "Pentacles"
    if base == "Pentacles":
        # 常见变体：Coins/Coin/Pentacles/Disks
        return ["Pentacles", "Coins", "Coin", "Disks", "Discs", "Disk", "Disc"]
    return [base]


def normalize_card_name_for_matching(name: str) -> str:
    s = name
    s = s.replace("The Papess/High Priestess", "The High Priestess")
    s = s.replace("The Pope/Hierophant", "The Hierophant")
    return s


def match_image_title(files: List[str], english_name: str, suit: Optional[str] = None, rank: Optional[str] = None) -> Optional[str]:
    # 先尝试直接用卡片英文名匹配（大阿卡纳常见）
    english_name = normalize_card_name_for_matching(english_name)
    slug = english_name.replace("-", " ")
    candidates = [f for f in files if slug.lower() in f.lower()]
    if candidates:
        for c in candidates:
            if "RWS Tarot" in c:
                return c
        return candidates[0]

    # 小阿卡纳：按花色+数字/人物名匹配
    suit_opts = suit_variants(suit)
    num2d, rank_titles = rank_to_number_and_titles(rank)

    lowered = [f.lower() for f in files]
    # 构造多种可能的 token 组合
    token_sets: List[List[str]] = []
    for sopt in suit_opts:
        if num2d:
            token_sets.append(["rws tarot", sopt.lower(), num2d])
            token_sets.append([sopt.lower(), num2d])
            token_sets.append([num2d, sopt.lower()])
        for rt in rank_titles:
            token_sets.append(["rws tarot", sopt.lower(), rt.lower()])
            token_sets.append([sopt.lower(), rt.lower()])
            token_sets.append([rt.lower(), sopt.lower()])
        # 针对 coins/pentacles 以 "of coins" 文本存在的情况，直接用英文名里的短语匹配
        if "coins" in sopt.lower() or "pentacle" in sopt.lower():
            if isinstance(rank, int):
                words = number_to_word(rank)
                if words:
                    token_sets.append([words.lower(), "of", "coins"])  # e.g., "four of coins"
                    token_sets.append([words.lower(), "of", "coin"])   # 单数
            else:
                # rank 可能是字符串，如 "ace"/"king"
                rtxt = str(rank).lower() if rank else ""
                if rtxt:
                    token_sets.append([rtxt, "of", "coins"])
                    token_sets.append([rtxt, "of", "coin"])

    def match_tokens(tokens: List[str]) -> Optional[str]:
        for i, f in enumerate(lowered):
            if all(t in f for t in tokens):
                return files[i]
        return None

    for tokens in token_sets:
        title = match_tokens(tokens)
        if title:
            return title

    # 兜底：匹配最后一个英文单词
    main_token = english_name.split()[-1]
    for f in files:
        if main_token.lower() in f.lower():
            return f
    return None


def download(url: str, out_path: str):
    r = request_with_retries("GET", url, session=None, timeout=60, headers=HEADERS)
    r.raise_for_status()
    with open(out_path, "wb") as f:
        f.write(r.content)


def main() -> int:
    ensure_dir()
    cards = load_cards()
    files = list_category_files()
    # 如果分类/搜索不足，尝试按前缀 allimages 扫描补充
    if len(files) < 78:
        print("分类不足，使用前缀 allimages 扫描补充…")
        session = requests.Session()
        session.headers.update(HEADERS)
        prefixes = ["RWS_Tarot_", "RWS-", "RWS ", "RWS", "Waite", "Rider-Waite"]
        for prefix in prefixes:
            aicont = None
            while True:
                params = {
                    "action": "query",
                    "format": "json",
                    "list": "allimages",
                    "aiprefix": prefix,
                    "ailimit": "500",
                }
                if aicont:
                    params["aicontinue"] = aicont
                r = session.get(COMMONS_API, params=params, timeout=30)
                r.raise_for_status()
                data = r.json()
                items = data.get("query", {}).get("allimages", [])
                for it in items:
                    name = it.get("name")
                    if name and (f"File:{name}" not in files):
                        files.append(f"File:{name}")
                aicont = data.get("continue", {}).get("aicontinue")
                if not aicont:
                    break
        print(f"allimages 扫描后文件总数 {len(files)}")

    name_to_file: Dict[str, str] = {}
    missing: List[str] = []

    for card in cards:
        name = card.get("name") or ""
        suit = card.get("suit")
        rank = card.get("rank")
        title = match_image_title(files, name, suit, rank)
        if not title:
            missing.append(name)
            continue
        url = get_original_url(title)
        if not url:
            missing.append(name)
            continue
        out_file = normalize_filename(name)
        out_path = os.path.join(IMAGES_DIR, out_file)
        if not os.path.exists(out_path):
            print(f"下载 {name} -> {out_file}")
            try:
                download(url, out_path)
            except Exception as e:
                print(f"下载失败 {name}: {e}")
                missing.append(name)
                continue
        name_to_file[name] = out_file

    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(name_to_file, f, ensure_ascii=False, indent=2)
    print(f"已写入 {INDEX_PATH}，映射 {len(name_to_file)} 项。缺失 {len(missing)} 项。")
    if missing:
        print("未匹配到图片的卡：")
        for m in missing:
            print(" - ", m)
    return 0


if __name__ == "__main__":
    sys.exit(main())


