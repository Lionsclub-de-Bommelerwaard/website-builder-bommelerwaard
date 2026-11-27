#!/usr/bin/env python3
"""
build.py — bouwt de statische site in site/ vanuit de Claude Design-export.

Gebruik:   python3 build.py

Bron (niet aanpassen):  design/project/*.dc.html, design/asset-map.json, assets/
Handwerk (blijft):      build/pages.json (URL's, titels, SEO), static/ (JS, CSS, overige bestanden)
Uitvoer (wordt gewist): site/

De templates worden gerenderd met static/js/dc-runtime.js. Daarvoor is een JavaScript-engine
nodig: Node.js als die geïnstalleerd is, anders JavaScriptCore (standaard aanwezig op macOS).
Alleen de Python-standaardbibliotheek wordt gebruikt.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import html as htmlmod
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent
DESIGN = ROOT / "design" / "project"
ASSET_MAP = ROOT / "design" / "asset-map.json"
ASSETS = ROOT / "assets"
STATIC = ROOT / "static"
CONFIG = ROOT / "build" / "pages.json"
SITE = ROOT / "site"
RUNTIME = STATIC / "js" / "dc-runtime.js"
NEWS_DATA = STATIC / "data" / "nieuws.json"
JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"

warnings = []


def warn(msg):
    warnings.append(msg)


# --------------------------------------------------------------------------- JS-engine
def js_engine():
    node = shutil.which("node")
    if node:
        return [node]
    if os.path.exists(JSC):
        return [JSC]
    sys.exit("Geen JavaScript-engine gevonden. Installeer Node.js (https://nodejs.org) of draai op macOS.")


def run_js(engine, code):
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write("if (typeof print === 'undefined') { var print = function (s) { process.stdout.write(String(s)); }; }\n")
        f.write(code)
        path = f.name
    try:
        r = subprocess.run(engine + [path], capture_output=True, text=True, encoding="utf-8")
    finally:
        os.unlink(path)
    if r.returncode != 0 or "Exception" in r.stderr or r.stderr.strip():
        raise RuntimeError(r.stderr or r.stdout)
    return r.stdout


# --------------------------------------------------------------------------- ontwerpbestand lezen
def read_dc(path):
    src = path.read_text(encoding="utf-8")
    xdc = re.search(r"<x-dc>(.*)</x-dc>", src, re.S).group(1)
    helmet_m = re.search(r"<helmet>(.*?)</helmet>", xdc, re.S)
    helmet = helmet_m.group(1) if helmet_m else ""
    body = xdc.replace(helmet_m.group(0), "", 1) if helmet_m else xdc
    sm = re.search(r"<script type=\"text/x-dc\" data-dc-script(.*?)>(.*?)</script>", src, re.S)
    props = {}
    code = ""
    if sm:
        pm = re.search(r"data-props='(.*?)'", sm.group(1), re.S)
        if pm:
            for k, v in json.loads(pm.group(1)).items():
                if not k.startswith("$") and isinstance(v, dict) and "default" in v:
                    props[k] = v["default"]
        code = sm.group(2)
    return {"helmet": helmet, "body": body.strip(), "code": code, "props": props}


def parse_news_datetime(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}(?:T(?:[01]\d|2[0-3]):[0-5]\d)?", value):
        raise ValueError("verwacht YYYY-MM-DD of YYYY-MM-DDTHH:mm")
    return datetime.fromisoformat(value)


def active_news_items(used_assets, now=None):
    """Lees de publicatievensters uit nieuws.json en geef de zichtbare berichten terug."""
    data = json.loads(NEWS_DATA.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError(f"{NEWS_DATA}: verwacht een object met een items-array")

    now = now or datetime.now()
    required = ("cat", "title", "text", "date", "img", "alt", "pos", "cta", "href")
    active = []
    for index, item in enumerate(data["items"], start=1):
        if not isinstance(item, dict):
            raise ValueError(f"{NEWS_DATA}: item {index} moet een object zijn")
        missing = [key for key in required if not isinstance(item.get(key), str)]
        if missing:
            raise ValueError(f"{NEWS_DATA}: item {index} mist tekstvelden: {', '.join(missing)}")
        if not re.fullmatch(r"/assets/[A-Za-z0-9._-]+", item["img"]):
            raise ValueError(f"{NEWS_DATA}: item {index} moet een lokale afbeelding onder /assets/ gebruiken")
        asset = item["img"].lstrip("/")
        if (ROOT / asset).is_file():
            used_assets.add(asset)
        elif not (STATIC / asset).is_file():
            # static/assets/ overleeft een nieuwe export en wordt 1-op-1 naar site/ gekopieerd
            raise ValueError(f"{NEWS_DATA}: afbeelding van item {index} bestaat niet: {item['img']}")
        try:
            start = parse_news_datetime(item["visibleFrom"])
            end = parse_news_datetime(item["visibleUntil"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"{NEWS_DATA}: item {index} heeft ongeldige visibleFrom/visibleUntil-datums of -tijden"
            ) from error
        if start > end:
            raise ValueError(f"{NEWS_DATA}: item {index} heeft visibleFrom na visibleUntil")
        if start <= now <= end:
            active.append(item)
    return active


def inject_news_items(code, items):
    """Vervang de ontwerp-export-array zodat de statische HTML ook nieuws.json gebruikt."""
    replacement = "var ITEMS = " + json.dumps(items, ensure_ascii=False) + ";"
    code, count = re.subn(r"var ITEMS = \[.*?\];", lambda _: replacement, code, count=1, flags=re.S)
    if count != 1:
        raise ValueError("Nieuws.dc.html bevat niet precies de verwachte var ITEMS-array")
    return code


def add_club_category(code):
    """Voeg het nieuwslabel 'Club' toe (label en filterknop), naast de categorieën uit het ontwerp."""
    if "club:" in code:
        return code
    code, n1 = re.subn(r"(var cats = \{)", r"\1 club: ['Club', '#00338D', '#FFFFFF'],", code, count=1)
    code, n2 = re.subn(r"(var defs = \[\['alle', 'Alles'\],)", r"\1 ['club', 'Club'],", code, count=1)
    if n1 != 1 or n2 != 1:
        raise ValueError("Nieuws.dc.html bevat niet de verwachte cats/defs om het label Club toe te voegen")
    return code


def guard_featured_news(body):
    """Verberg de uitgelichte kaart als er geen enkel nieuwsbericht actief is."""
    pattern = r"(<!-- UITGELICHT -->\s*)(<section\b.*?</section>)(\s*<!-- OVERZICHT -->)"
    body, count = re.subn(
        pattern,
        lambda match: match.group(1) + '<sc-if value="{{ top }}">' + match.group(2)
        + "</sc-if>" + match.group(3),
        body,
        count=1,
        flags=re.S,
    )
    if count != 1:
        raise ValueError("Nieuws.dc.html bevat niet de verwachte sectie UITGELICHT")
    return body


# --------------------------------------------------------------------------- herschrijven
def make_rewriter(page_map, asset_map, used_assets):
    def link(m):
        name = m.group(1) + ".dc.html"
        if name in page_map:
            return page_map[name]
        warn(f"Link naar niet-gepubliceerd ontwerp {name}")
        return "#"

    def blob(m):
        key = "/_blob/" + m.group(1)
        if key in asset_map:
            used_assets.add(asset_map[key])
            return "/" + asset_map[key]
        warn(f"Ontbrekende asset {key}")
        return key

    def rewrite(text):
        text = re.sub(r"\b([A-Za-z0-9_]+)\.dc\.html", link, text)
        text = re.sub(r"/_blob/([0-9a-f]{32})", blob, text)
        return text

    return rewrite


def slugify(s):
    s = s.lower()
    s = (s.replace("ë", "e").replace("é", "e").replace("ï", "i").replace("ö", "o").replace("ü", "u")
         .replace("€", "euro"))
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "veld"


def extract_ics(body, page_path, out_files):
    """data:text/calendar-links → echte .ics-bestanden naast de pagina."""
    def repl(m):
        before, data = m.group(1), m.group(2)
        ics = unquote(data.split(",", 1)[1])
        summ = re.search(r"SUMMARY:(.*)", ics)
        name = slugify(summ.group(1).strip() if summ else "afspraak") + ".ics"
        out_files[page_path.strip("/") + "/" + name if page_path != "/" else name] = ics.replace("\r\n", "\n").replace("\n", "\r\n")
        return f'{before}href="{page_path}{name}"'
    body = re.sub(r'(<a\b[^>]*?)href="(data:text/calendar[^"]*)"', repl, body)
    # zorg dat .ics-links een download-attribuut hebben
    body = re.sub(r'(<a\b(?=[^>]*href="[^"]*\.ics")(?![^>]*\bdownload\b)[^>]*?)>', r"\1 download>", body)
    return body


def fix_social(body, socials):
    for label, url in socials.items():
        body = re.sub(r'href="#"(\s+aria-label="%s")' % label,
                      'href="%s" target="_blank" rel="noopener"\\1' % url, body)
    return body


def yellow_header_cta(body, page):
    """Maak de blauwe 'Doe mee'-knop in de header geel (Lions-geel, zoals in het mobiele menu)."""
    def repl(m):
        tag = m.group(1).replace("lb-btn--blue", "lb-btn--yellow")
        tag = re.sub(r"background:\s*#00338D", "background: #EBB700", tag, flags=re.I)
        tag = re.sub(r"(?<![-\w])color:\s*#FFFFFF", "color: #00338D", tag, flags=re.I)
        return tag + m.group(2)
    body, count = re.subn(r'(<a\b[^>]*\bclass="[^"]*\blb-btn--blue\b[^"]*"[^>]*>)(\s*Doe mee\s*</a>)', repl, body)
    if count == 0 and re.search(r">\s*Doe mee\s*</a>", body):
        warn(f"{page}: geen blauwe 'Doe mee'-knop in de header gevonden om geel te maken")
    return body


def add_field_names(body, page):
    """Geef formuliervelden een name-attribuut (afgeleid van het label), zodat ze verstuurd worden."""
    seen = {}

    def name_for(label_inner):
        before = re.split(r"<(?:input|select|textarea)\b", label_inner, 1)
        text = re.sub(r"<[^>]+>", " ", before[0])
        if not text.strip() and len(before) > 1:
            text = re.sub(r"<[^>]+>", " ", before[1].split(">", 1)[-1])
        text = htmlmod.unescape(text)
        if "{{" in text:
            expr = re.search(r"\{\{\s*([^}]+?)\s*\}\}", text)
            if "." in expr.group(1):          # binnen een lus: naam = waarde uit de lus (bijv. sponsoroptie)
                return expr.group(0)
            control = re.search(r"<(input|select|textarea)\b", label_inner).group(1)
            return "bericht" if control == "textarea" else slugify(expr.group(1))
        text = re.sub(r"\(optioneel\)|\*", " ", text)
        words = text.split()
        base = slugify(" ".join(words[:5]))
        n = seen.get(base, 0)
        seen[base] = n + 1
        return base if n == 0 else f"{base}-{n + 1}"

    def label_repl(m):
        inner = m.group(2)
        if not re.search(r"<(input|select|textarea)\b", inner) or re.search(r'<(?:input|select|textarea)\b[^>]*\bname=', inner):
            return m.group(0)
        nm = name_for(inner)
        inner = re.sub(r"<(input|select|textarea)\b", lambda x: f'<{x.group(1)} name="{nm}"', inner, 1)
        return m.group(1) + inner + "</label>"

    body = re.sub(r"(<label\b[^>]*>)(.*?)</label>", label_repl, body, flags=re.S)
    for m in re.finditer(r"<(input|select|textarea)\b(?![^>]*\bname=)(?![^>]*type=\"(?:button|submit|hidden)\")[^>]*>", body):
        warn(f"{page}: formulierveld zonder naam: {m.group(0)[:90]}…")
    return body


def lazy_images(body, eager=3):
    count = [0]

    def repl(m):
        count[0] += 1
        tag = m.group(0)
        if count[0] <= eager or "loading=" in tag:
            return tag
        return tag[:-1].rstrip("/").rstrip() + ' loading="lazy" decoding="async">'
    return re.sub(r"<img\b[^>]*>", repl, body)


# --------------------------------------------------------------------------- CSS uit <helmet>
def split_helmet(helmet):
    styles = re.findall(r"<style>(.*?)</style>", helmet, re.S)
    other = re.sub(r"<style>.*?</style>", "", helmet, flags=re.S)
    lines = [l.strip() for s in styles for l in s.splitlines() if l.strip()]
    heads = [l.strip() for l in other.splitlines() if l.strip()]
    return lines, heads


def shared_css(per_page_lines):
    """Regels die op meerdere pagina's identiek voorkomen gaan naar site.css; tegenstrijdige
    regels (zelfde selector, andere inhoud) blijven pagina-specifiek."""
    by_selector = {}
    for lines in per_page_lines.values():
        for l in lines:
            by_selector.setdefault(l.split("{", 1)[0].strip(), set()).add(l)
    conflict = {sel for sel, variants in by_selector.items() if len(variants) > 1}
    shared, local = [], {}
    for page, lines in per_page_lines.items():
        local[page] = []
        for l in lines:
            if l.split("{", 1)[0].strip() in conflict:
                local[page].append(l)
            elif l not in shared:
                shared.append(l)
    return shared, local


# --------------------------------------------------------------------------- pagina-sjabloon
def text_of(html_fragment):
    t = re.sub(r"<[^>]+>", " ", html_fragment)
    return re.sub(r"\s+", " ", htmlmod.unescape(t)).strip()


def page_html(cfg, page, rendered, tpl, code, props, head_links, local_css):
    site_url = cfg["site_url"].rstrip("/")
    title = page["title"] if page["path"] == "/" else f'{page["title"]} | {cfg["site_name"]}'
    desc = page.get("description")
    if not desc:
        for p in re.findall(r"<p\b[^>]*>(.*?)</p>", rendered, re.S):
            t = text_of(p)
            if len(t) > 60:
                desc = t
                break
        desc = desc or cfg["site_name"]
    if len(desc) > 160:
        desc = desc[:157].rsplit(" ", 1)[0] + "…"
    og = page.get("og_image")
    if not og:
        imgs = [s for s in re.findall(r'<img\b[^>]*src="(/assets/[^"]+\.(?:jpe?g|png))"', rendered)]
        og = imgs[1] if len(imgs) > 1 else (imgs[0] if imgs else "")
    canonical = site_url + page["path"]
    esc = lambda s: htmlmod.escape(s, quote=True)
    safe_code = code.replace("</script", "<\\/script")
    page_script = '<script src="/js/nieuws.js"></script>\n' if page["design"] == "Nieuws.dc.html" else ""
    if "</script" in tpl.lower():
        raise RuntimeError(f'{page["design"]}: template bevat </script>')
    head_extra = "\n".join(head_links)
    icon = '<link rel="icon" href="/favicon.png">\n' if (STATIC / "favicon.png").exists() else ""
    local = f"<style>\n{chr(10).join(local_css)}\n</style>\n" if local_css else ""
    return f"""<!doctype html>
<html lang="nl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="nl_NL">
<meta property="og:site_name" content="{esc(cfg["site_name"])}">
<meta property="og:title" content="{esc(page["title"])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
{f'<meta property="og:image" content="{esc(site_url + og)}">' if og else ''}
<meta name="twitter:card" content="summary_large_image">
{icon}{head_extra}
<link rel="stylesheet" href="/css/site.css">
{local}</head>
<body>
<div id="dc-root">{rendered}</div>
<script type="text/x-dc-template" id="dc-tpl">{tpl}</script>
<script src="/js/dc-runtime.js"></script>
<script src="/js/forms-config.js"></script>
<script src="/js/forms.js"></script>
<script>
{safe_code}
DC.mount(document.getElementById('dc-root'), document.getElementById('dc-tpl').textContent, Component, {json.dumps(props)});
</script>
{page_script}
</body>
</html>
"""


# --------------------------------------------------------------------------- main
def main():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    asset_map = json.loads(ASSET_MAP.read_text(encoding="utf-8"))
    page_map = {p["design"]: p["path"] for p in cfg["pages"]}
    for f in sorted(DESIGN.glob("*.dc.html")):
        if f.name not in page_map and f.name not in cfg.get("not_published", []):
            warn(f"Nieuw ontwerpbestand {f.name} staat niet in build/pages.json en wordt niet gepubliceerd")

    used_assets = set()
    rewrite = make_rewriter(page_map, asset_map, used_assets)
    engine = js_engine()
    runtime = RUNTIME.read_text(encoding="utf-8")

    pages = []
    for p in cfg["pages"]:
        dc = read_dc(DESIGN / p["design"])
        if p["design"] == "Nieuws.dc.html":
            try:
                dc["code"] = inject_news_items(dc["code"], active_news_items(used_assets))
                dc["body"] = guard_featured_news(dc["body"])
                dc["code"] = add_club_category(dc["code"])
            except (OSError, ValueError, json.JSONDecodeError) as e:
                sys.exit(f"Nieuwsdata verwerken mislukt:\n{e}")
        dc["body"] = rewrite(dc["body"])
        dc["code"] = rewrite(dc["code"])
        pages.append((p, dc))

    # social-URL's uit de footers verzamelen (het mobiele menu heeft nog href="#")
    socials = {}
    for _, dc in pages:
        for url, label in re.findall(r'href="(https?://[^"]+)"[^>]*?aria-label="(Instagram|Facebook|YouTube)"', dc["body"]):
            socials.setdefault(label, url)

    # CSS
    per_page_lines, head_links = {}, []
    for p, dc in pages:
        lines, heads = split_helmet(dc["helmet"])
        per_page_lines[p["design"]] = lines
        for h in heads:
            if h not in head_links:
                head_links.append(h)
    shared, local = shared_css(per_page_lines)

    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    extra_files = {}

    for p, dc in pages:
        body = extract_ics(dc["body"], p["path"], extra_files)
        body = fix_social(body, socials)
        body = yellow_header_cta(body, p["design"])
        body = add_field_names(body, p["design"])
        body = lazy_images(body)
        js = (runtime + "\n" + dc["code"] + "\n"
              + "print(DC.renderStatic(" + json.dumps(body) + ", Component, " + json.dumps(dc["props"]) + "));\n")
        try:
            rendered = run_js(engine, js)
        except RuntimeError as e:
            sys.exit(f'Renderen van {p["design"]} mislukt:\n{e}')
        out = SITE / p["path"].strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page_html(cfg, p, rendered, body, dc["code"], dc["props"], head_links, local[p["design"]]), encoding="utf-8")
        print(f'  {p["design"]:<22} → {p["path"]}')

    for rel, content in extra_files.items():
        (SITE / rel).parent.mkdir(parents=True, exist_ok=True)
        (SITE / rel).write_bytes(content.encode("utf-8"))
        print(f"  agenda-bestand         → /{rel}")

    # assets (alleen wat gebruikt wordt)
    for rel in sorted(used_assets):
        dst = SITE / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)

    # static/ (JS, extra CSS, favicon, …) en gedeelde CSS
    shutil.copytree(STATIC, SITE, dirs_exist_ok=True)
    css_dir = SITE / "css"
    css_dir.mkdir(exist_ok=True)
    extra_css = STATIC / "css" / "extra.css"
    css = "/* Gegenereerd door build.py uit de <helmet>-stijlen van het ontwerp. Niet handmatig aanpassen; gebruik static/css/extra.css. */\n"
    css += "\n".join(shared) + "\n"
    if extra_css.exists():
        css += "\n/* --- static/css/extra.css --- */\n" + extra_css.read_text(encoding="utf-8")
    (css_dir / "site.css").write_text(css, encoding="utf-8")

    # sitemap.xml en robots.txt
    site_url = cfg["site_url"].rstrip("/")
    urls = "\n".join(f"  <url><loc>{site_url}{p['path']}</loc></url>" for p in cfg["pages"])
    (SITE / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n',
        encoding="utf-8")
    if not (STATIC / "robots.txt").exists():
        (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {site_url}/sitemap.xml\n", encoding="utf-8")

    size = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file())
    print(f"\nKlaar: {len(pages)} pagina's, {len(used_assets)} assets, {size / 1e6:.1f} MB in site/")
    if warnings:
        print(f"\n{len(set(warnings))} waarschuwing(en):")
        for w in sorted(set(warnings)):
            print("  - " + w)


if __name__ == "__main__":
    main()
