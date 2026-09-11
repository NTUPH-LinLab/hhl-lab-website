import json
import re
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "lin lab info.xlsx"
MEMBERS_JS = ROOT / "docs" / "assets" / "members.js"
OUTPUT = ROOT / "docs" / "assets" / "member-info.json"


def clean(value):
    if pd.isna(value):
        return ""
    return re.sub(r"[ \t\u00a0]+", " ", str(value)).strip()


def key(value):
    return re.sub(r"[\s,]+", "", clean(value)).casefold()


if OUTPUT.exists():
    photo_pairs = [(record["name"], record["photo"]) for record in json.loads(OUTPUT.read_text(encoding="utf-8"))]
else:
    source = MEMBERS_JS.read_text(encoding="utf-8")
    photo_pairs = re.findall(r"'([^']+)'\s*:\s*'([0-9]+\.jpg)'", source)
photos_by_chinese = {}
photos_by_full_name = {}
for old_name, filename in photo_pairs:
    photos_by_full_name[key(old_name)] = filename
    chinese = re.match(r"^[\u3400-\u9fff]+", old_name)
    if chinese:
        photos_by_chinese[key(chinese.group(0))] = filename

thesis = pd.read_excel(WORKBOOK, sheet_name="Thesis").fillna("")
thesis_by_chinese = {}
thesis_by_english = {}
for _, row in thesis.iterrows():
    record = {
        "zh": clean(row.get("Thesis title (Chinese)")),
        "en": clean(row.get("Thesis (English)")),
        "href": clean(row.get("Link")),
    }
    if clean(row.get("Name (Chinese)")):
        thesis_by_chinese[key(row.get("Name (Chinese)"))] = record
    if clean(row.get("Name (English)")):
        thesis_by_english[key(row.get("Name (English)"))] = record

category_map = {
    "research staff": "research",
    "master student": "master",
    "doctoral student": "doctoral",
    "former member": "former",
}

intro = pd.read_excel(WORKBOOK, sheet_name="Intro").fillna("")
records = []
for _, row in intro.iterrows():
    chinese = clean(row.get("Chinese Name"))
    english = clean(row.get("English Name"))
    if not chinese and not english:
        continue

    display_name = " ".join(part for part in (chinese, english) if part)
    photo = photos_by_chinese.get(key(chinese), "") if chinese else ""
    if not photo:
        photo = photos_by_full_name.get(key(display_name), photos_by_full_name.get(key(english), ""))

    thesis_match = thesis_by_chinese.get(key(chinese)) if chinese else None
    if thesis_match is None and english:
        thesis_match = thesis_by_english.get(key(english))
    thesis_match = thesis_match or {}

    thesis_zh = clean(row.get("Thesis title (Chinese)")) or thesis_match.get("zh", "")
    thesis_en = clean(row.get("Thesis title (English)")) or thesis_match.get("en", "")
    href = clean(row.get("Link")) or thesis_match.get("href", "")

    paragraphs = [
        clean(row.get("Chinese Introduction")),
        clean(row.get("English Introduction")),
    ]
    if (thesis_zh or thesis_en) and not href:
        paragraphs.extend(["論文題目 Thesis title", thesis_zh, thesis_en])

    links = []
    if href:
        links.append({
            "href": href,
            "text": " ".join(part for part in (thesis_zh, thesis_en) if part) or "View thesis",
        })

    records.append({
        "name": display_name,
        "category": category_map.get(clean(row.get("Role category")).casefold(), "former"),
        "meta": clean(row.get("Position & left year")),
        "photo": photo,
        "detail": "\n\n".join(part for part in paragraphs if part),
        "links": links,
    })

if not records:
    raise RuntimeError("No member records were found in the Intro worksheet")
names = [record["name"] for record in records]
if len(names) != len(set(names)):
    raise RuntimeError("Duplicate member names were found in the Intro worksheet")
if any(not record["photo"] for record in records):
    missing = [record["name"] for record in records if not record["photo"]]
    raise RuntimeError(f"Missing photo mappings: {missing}")

OUTPUT.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {len(records)} members to {OUTPUT}")
