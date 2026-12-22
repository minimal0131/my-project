#!/usr/bin/env python3
"""data/facilities.json と site/assets/ の写真から、サイト用のファイルを生成する。

  python3 tools/build.py      (要 Pillow)

生成物:
  site/js/data.js             施設データ(facilities.json の値はそのまま) + 写真の表示順・平均色
  site/thumbs/fNNN-n-{s,m}.webp  一覧用サムネイル(幅320 / 720)
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
THUMBS = SITE / "thumbs"
SIZES = {"s": (320, 70), "m": (720, 72)}

# 1枚目が外観などの施設で、一覧の先頭に出す浴室写真の番号(目視で選定)。
# 表示順だけを変え、facilities.json の images は変更しない。
LEAD = {"f001": 2, "f002": 4, "f011": 2, "f013": 3, "f015": 2, "f018": 3, "f023": 2,
        "f027": 2, "f030": 2, "f040": 2, "f044": 3, "f060": 2, "f079": 2}

# 内観写真はあるが、浴槽が写った写真を確認できていない施設(2026-12-22に目視で確認)
NO_TUB = {"f036", "f081"}

# 確認できた写真が外観だけの施設
EXTERIOR_ONLY = {"f108"}


# 車時間の起点。公開版(build_public.py)には出さない
HOME = {"name": "朝霞駅", "lat": 35.79703, "lng": 139.60022}


def make_thumbs(rel):
    src = SITE / rel
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        for name, (width, quality) in SIZES.items():
            out = THUMBS / f"{src.stem}-{name}.webp"
            if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
                continue
            t = im.copy()
            t.thumbnail((width, width * 2), Image.LANCZOS)
            t.save(out, "WEBP", quality=quality, method=5)
        return rel, "#%02x%02x%02x" % im.resize((1, 1), Image.BOX).getpixel((0, 0))


def main():
    facilities = json.loads((ROOT / "data/facilities.json").read_text("utf-8"))
    THUMBS.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        colors = dict(pool.map(make_thumbs, [i for f in facilities for i in f["images"]]))
    for f in facilities:
        order = list(f.pop("images"))
        if f["id"] in LEAD:
            order.insert(0, order.pop(LEAD[f["id"]] - 1))
        f["photos"] = [[Path(i).stem, colors[i]] for i in order]
        if f["id"] in NO_TUB:
            f["photoNote"] = "no-tub"
        elif f["id"] in EXTERIOR_ONLY:
            f["photoNote"] = "exterior"
    body = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in facilities)
    (SITE / "js/data.js").write_text(
        "// tools/build.py が生成。直接編集せず data/facilities.json を直して再生成する。\n"
        f"window.HOME={json.dumps(HOME, ensure_ascii=False)};\n"
        f"window.FACILITIES=[\n{body}\n];\n", "utf-8")
    print(f"{len(facilities)}施設 / 写真{len(colors)}枚")


if __name__ == "__main__":
    main()
