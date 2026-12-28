import json, glob, os, re, unicodedata
from datetime import date
from html import escape
from urllib.parse import quote

BASE = "https://jegob271828-cpu.github.io"
DIR = "gooditmal"
OUT = os.path.join(DIR, "w")
TODAY = date.today().isoformat()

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
TRACK_JS = """<script>
(function () {
  var KEY = 'gooditmal-w-state';

  function save() {
    try {
      localStorage.setItem(KEY, JSON.stringify({
        path: location.pathname + location.hash,
        scrollY: window.scrollY,
        t: Date.now()
      }));
    } catch (e) {}
  }

    function restore() {
    try {
      var s = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (!s || s.path !== location.pathname + location.hash || !s.scrollY) return;
      history.scrollRestoration = 'manual';
      setTimeout(function () { window.scrollTo(0, s.scrollY); }, 100);
    } catch (e) {}
  }

  var timer = null;
  window.addEventListener('scroll', function () {
    if (timer) return;
    timer = setTimeout(function () { timer = null; save(); }, 300);
  }, { passive: true });
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') save();
  });
  window.addEventListener('pagehide', save);
  window.addEventListener('load', function () { restore(); });
})();
</script>"""
LAST_JS = r"""<script>
(function () {
  try {
    var p = location.pathname;
    var last = localStorage.getItem('lastWord');
    var first = !sessionStorage.getItem('seen');
    sessionStorage.setItem('seen', '1');
    if (first && p === '/gooditmal/' && !location.search && last && last !== p) {
      location.replace(last);
      return;
    }
        function remember() {
      try { localStorage.setItem('lastWord', location.pathname + location.hash); } catch (e) {}
    }
    window.addEventListener('pageshow', remember);
    window.addEventListener('hashchange', remember);
  } catch (e) {}
})();
</script>"""
PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
{lastword}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta property="og:site_name" content="굳있말 큰말긃">
<meta property="og:locale" content="ko_KR">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<style>
body{{margin:0;padding:40px 16px;background:#e6f1ec;color:#1f2d28;line-height:1.7;text-align:center;
  font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif}}
main{{max-width:640px;margin:0 auto}}
a{{color:#2f7d62;text-decoration:none}}
a:hover{{text-decoration:underline}}
nav{{font-size:.9rem;color:#6b8a7d}}
h1{{margin:20px 0 24px;font-size:2.2rem;color:#1f5c47}}
.box{{background:#fff;border-radius:16px;padding:12px 24px;box-shadow:0 6px 20px rgba(31,92,71,.12)}}
ol{{list-style:none;margin:0;padding:0;counter-reset:n}}
li{{counter-increment:n;padding:14px 0;border-bottom:1px solid #e3eee9;text-align:left}}
li:last-child{{border-bottom:0}}
li::before{{content:counter(n) ".";margin-right:8px;font-weight:700;color:#2f7d62}}
.ref{{display:inline-block;margin-right:8px;padding:2px 12px;font-weight:700;color:#1f5c47;
  background:#e6f1ec;border-radius:999px}}li{{position:relative;padding-left:calc(1.8em + 12px)}}
li::before{{position:absolute;left:0}}
.ref{{margin-left:-12px}}
.more{{margin-top:28px}}
.more a{{display:inline-block;padding:12px 24px;color:#fff;background:#2f7d62;border-radius:8px}}
.more a:hover{{text-decoration:none;background:#1f5c47}}
</style>
</head>
<body><main>
<nav><a href="/gooditmal/">굳있말 큰말긃 사전</a> &gt; <a href="/gooditmal/w/">단어 목록</a></nav>
<h1>{word}</h1>
<div class="box">
<ol>
{items}
</ol>
</div>
<p class="more"><a href="/gooditmal/w/" onclick="if (history.length > 1) {{ history.back(); return false; }}">돌아가기</a></p>
</main>
{track}
</body></html>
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
                       word=escape(e["word"]), items="\n".join(items), track=TRACK_JS, lastword=LAST_JS)
    d = os.path.join(OUT, slug(e["word"]))
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fp: fp.write(html)
    urls.append(url(e["word"]))

# 2) 전체 단어 목록 페이지 (내부 링크용)
with open(os.path.join(DIR, "jaeum-index.html"), encoding="utf-8") as fp:
    JAUM = fp.read()
links = "\n".join(f'<li><a href="/gooditmal/w/{quote(slug(e["word"]))}/">{escape(e["word"])}</a></li>' for e in words)
with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fp:
    fp.write(f'''<!DOCTYPE html><html lang="ko"><head>{LAST_JS}<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>전체 단어 목록 - 굳있말 큰말긃 고유어 사전</title>
<meta name="description" content="굳있말 큰말긃 고유어 사전에 실린 전체 단어 목록입니다.">
<link rel="canonical" href="{BASE}/{DIR}/w/"><style>body{{margin:0;background:#fbeef0;color:#33232a;font-family:sans-serif}} h1,p{{text-align:center}} a{{color:#a0345a}} ul{{list-style:none;padding:0}} li{{background:#fff;border-radius:8px;padding:12px 20px;margin-bottom:10px}}</style></head>
<body><main style="max-width:800px;margin:0 auto;padding:24px 16px"><h1>전체 단어 목록</h1>
<p><a href="/gooditmal/">사전 검색으로 돌아가기</a></p><ul>{links}</ul></main>{JAUM}{TRACK_JS}</body></html>''')
# 옛 주소 → 새 주소 리디렉션
REDIRECTS = {"푸르곳,온곳": "푸르곳, 온곳"}
for old, new in REDIRECTS.items():
    target = url(new)
    d = os.path.join(OUT, slug(old))
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fp:
        fp.write(f'''<!DOCTYPE html>
<html lang="ko"><head><meta charset="UTF-8">
<meta http-equiv="refresh" content="0; url={target}">
<link rel="canonical" href="{target}">
<title>페이지 이동</title></head>
<body><a href="{target}">새 주소로 이동</a></body></html>''')
# 3) sitemap.xml
all_urls = [f"{BASE}/{DIR}/", f"{BASE}/{DIR}/w/"] + urls
for path in ["sitemap.xml", os.path.join(DIR, "sitemap.xml")]:
    with open(path, "w", encoding="utf-8") as fp:
        fp.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in all_urls:
            fp.write(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>\n")
        fp.write("</urlset>\n")
print(f"단어 페이지 {len(urls)}개 생성, 사이트맵 {len(all_urls)}개 URL")
