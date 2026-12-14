import json, glob, os, re, unicodedata
from html import escape
from urllib.parse import quote

BASE = "https://jegob271828-cpu.github.io"
DIR = "gooditmal"
OUT = os.path.join(DIR, "w")
TODAY = "2026-12-11"

def norm(s): return unicodedata.normalize("NFC", str(s))

def to_entries(d):
    if isinstance(d, dict) and isinstance(d.get("entries"), list): d = d["entries"]
    if isinstance(d, list):
        return [e for e in d if isinstance(e, dict) and "word" in e and isinstance(e.get("senses"), list)]
    if isinstance(d, dict):
        out = []
        for k, v in d.items():
            v = v if isinstance(v, list) else [v]
            out.append({"word": k, "senses": [{"refWord": str(x), "homonymNo": None, "definition": ""} for x in v]})
        return out
    return []

# 1) 사전 합치기
merged = {}
files = [os.path.join(DIR, "words.json")] + sorted(glob.glob(os.path.join(DIR, "words_*.json")))
for f in files:
    if not os.path.exists(f): continue
    with open(f, encoding="utf-8") as fp:
        for e in to_entries(json.load(fp)):
            key = norm(e["word"]).lower()
            if key in merged: merged[key]["senses"] += e["senses"]
            else: merged[key] = {"word": norm(e["word"]), "senses": list(e["senses"])}

def slug(w): return re.sub(r'[\\/?#%:*"<>|\s]+', "_", w)
def url(w): return f"{BASE}/{DIR}/w/{quote(slug(w))}/"

def sense_label(s):
    n = s.get("homonymNo")
    return f'{s.get("refWord","")}{n if n is not None else ""}'

PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="굳있말 큰말긃">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta property="og:locale" content="ko_KR">
<style>
body{{margin:0;padding:40px 16px;line-height:1.7;font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif}}
main{{max-width:640px;margin:0 auto}} .ref{{font-weight:600;margin-right:6px}}
 body{{background:#e3f2fd}}</style>
</head>
<body><main>
<nav><a href="/gooditmal/">굳있말 큰말긃 사전</a> &gt; <a href="/gooditmal/w/">단어 목록</a></nav>
<h1>{word}</h1>
<ol>
{items}
</ol>
<p><a href="/gooditmal/">다른 낱말 검색하기</a></p>
</main></body></html>
"""

os.makedirs(OUT, exist_ok=True)
words = sorted(merged.values(), key=lambda e: e["word"])
urls = []
for e in words:
    items, refs = [], []
    for s in e["senses"]:
        label, d = sense_label(s), s.get("definition") or ""
        refs.append(label)
        items.append(f'<li><span class="ref">{escape(label)}</span>{escape(d)}</li>')
    first = next((s.get("definition") for s in e["senses"] if s.get("definition")), "")
    desc = f'{e["word"]}의 뜻과 대응 고유어: ' + ", ".join(dict.fromkeys(refs)) + (f" - {first}" if first else "")
    html = PAGE.format(title=escape(f'{e["word"]} 뜻 - 굳있말 큰말긃 고유어 사전'),
                       desc=escape(desc[:150]), canon=url(e["word"]),
                       word=escape(e["word"]), items="\n".join(items))
    d = os.path.join(OUT, slug(e["word"]))
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fp: fp.write(html)
    urls.append(url(e["word"]))

# 2) 전체 단어 목록 페이지 (내부 링크용)
links = "\n".join(f'<li><a href="/gooditmal/w/{quote(slug(e["word"]))}/">{escape(e["word"])}</a></li>' for e in words)
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fp:
    fp.write(f'''<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>전체 단어 목록 - 굳있말 큰말긃 고유어 사전</title>
<meta name="description" content="굳있말 큰말긃 고유어 사전에 실린 전체 단어 목록입니다.">
<link rel="canonical" href="{BASE}/{DIR}/w/"><style>body{{margin:0;background:#fbeef0;color:#33232a;font-family:sans-serif}} h1,p{{text-align:center}} a{{color:#a0345a}} ul{{list-style:none;padding:0}} li{{background:#fff;border-radius:8px;padding:12px 20px;margin-bottom:10px}}</style></head>
<body><main style="max-width:800px;margin:0 auto;padding:24px 16px"><h1>전체 단어 목록</h1>
<p><a href="/gooditmal/">사전 검색으로 돌아가기</a></p><ul>{links}</ul></main></body></html>''')

# 3) sitemap.xml
all_urls = [f"{BASE}/{DIR}/", f"{BASE}/{DIR}/w/"] + urls
with open("sitemap.xml", "w", encoding="utf-8") as fp:
    fp.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for u in all_urls:
        fp.write(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>\n")
    fp.write("</urlset>\n")
print(f"단어 페이지 {len(urls)}개 생성, 사이트맵 {len(all_urls)}개 URL")
