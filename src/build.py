#!/usr/bin/env python3
"""Baut die statische Website von Hinnerk – Entrümpelung Hamburg.

Aufruf:  python3 src/build.py            -> schreibt ins Hauptverzeichnis (= live über GitHub Pages)
         python3 src/build.py --out DIR  -> schreibt in einen anderen Ordner (Vorschau)
Daten:   src/site.json (Firma), src/stadtteile.json (Ortsseiten), src/leistungen.json (Leistungsseiten),
         src/fotos.json (Fotos)
Gestaltung: warm und weich – heller Sandgrund, Nachtblau, Gelb aus dem Logo, runde Karten (Schrift Figtree).
"""
import json, html, re, sys, hashlib, shutil
from pathlib import Path
from datetime import date
from urllib.parse import quote

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
OUT = ROOT
if "--out" in sys.argv:
    OUT = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
    OUT.mkdir(parents=True, exist_ok=True)

SITE = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
F = SITE["firma"]
BASE = SITE["base_url"]
ORTE = json.loads((SRC / "stadtteile.json").read_text(encoding="utf-8"))
LEIST = json.loads((SRC / "leistungen.json").read_text(encoding="utf-8"))
FOTOS = json.loads((SRC / "fotos.json").read_text(encoding="utf-8"))
AUFTR = json.loads((SRC / "auftraege.json").read_text(encoding="utf-8"))
RAT = json.loads((SRC / "ratgeber.json").read_text(encoding="utf-8"))
_KURZ = {l["slug"]: l for l in SITE["leistungen"]}
for _l in LEIST:
    _l["kurz"] = _KURZ[_l["slug"]]["kurz"]
    _l["plakat"] = _KURZ[_l["slug"]].get("plakat", _l["name"])
HEUTE = date.today().isoformat()
E = html.escape
BEZIRKE = ["Hamburg-Mitte", "Altona", "Eimsbüttel", "Hamburg-Nord", "Wandsbek", "Bergedorf", "Harburg"]

# Foto und Icon je Leistung
L_FOTO = {"hausaufloesung-hamburg": "hero", "dachboden-entruempeln-hamburg": "speicher", "garage-entruempeln-hamburg": "keller",
          "firmenaufloesung-hamburg": "transporter", "entruempelung-fuer-vermieter-hamburg": "kartons","haushaltsaufloesung-hamburg": "haushalt", "wohnungsaufloesung-hamburg": "wohnung",
          "keller-entruempeln-hamburg": "keller", "nachlassaufloesung-hamburg": "nachlass",
          "messie-wohnung-raeumen-hamburg": "messie", "bueroaufloesung-hamburg": "buero",
          "sperrmuell-abholen-hamburg": "sperrmuell", "tapeten-teppich-entfernen-hamburg": "hero", "endreinigung-hamburg": "wohnung",
          "umzug-hamburg": "transporter", "einlagerung-hamburg": "kartons",
          "renovierung-hamburg": "wohnung", "grundreinigung-hamburg": "hero", "rueckbau-demontage-hamburg": "kartons",
          "schwermuell-abholen-hamburg": "sperrmuell", "moebeltaxi-hamburg": "transporter"}
L_ICON = {"hausaufloesung-hamburg": "haus", "dachboden-entruempeln-hamburg": "dach", "garage-entruempeln-hamburg": "rad",
          "firmenaufloesung-hamburg": "kisten", "entruempelung-fuer-vermieter-hamburg": "schluessel","haushaltsaufloesung-hamburg": "lampe", "wohnungsaufloesung-hamburg": "haus",
          "keller-entruempeln-hamburg": "treppe", "nachlassaufloesung-hamburg": "rahmen",
          "messie-wohnung-raeumen-hamburg": "kisten", "bueroaufloesung-hamburg": "koffer",
          "sperrmuell-abholen-hamburg": "sofa", "tapeten-teppich-entfernen-hamburg": "rolle", "endreinigung-hamburg": "besen",
          "umzug-hamburg": "kisten", "einlagerung-hamburg": "koffer",
          "renovierung-hamburg": "rolle", "grundreinigung-hamburg": "besen", "rueckbau-demontage-hamburg": "werkzeug",
          "schwermuell-abholen-hamburg": "kisten", "moebeltaxi-hamburg": "lkw"}
ZUSATZ = {"tapeten-teppich-entfernen-hamburg", "endreinigung-hamburg", "umzug-hamburg", "einlagerung-hamburg",
          "renovierung-hamburg", "grundreinigung-hamburg", "rueckbau-demontage-hamburg", "schwermuell-abholen-hamburg", "moebeltaxi-hamburg"}
# Stadtteilseiten bei Google: Talal (27.10.2026) wollte zuerst alle 99 bei Google lassen.
# Neu seit 18.12.2026 (SEO-Plan Phase 1, Talal: „jetzt absofort“): Google nahm nur 12 von rund 160 Seiten auf, deshalb sind
# nur noch Stadtteile in src/index_orte.json indexierbar (Stadtteile mit Google-Impressionen in der Search Console,
# 90 Tage bis 16.12.2026, plus Barmbek). Alle anderen bleiben online (noindex,follow, nicht in der Sitemap) und kommen
# in Wellen zurück, sobald ihre Seite mindestens 3 praktische Ortsinfos hat (Parken, Bauart, Recyclinghof, typische
# Aufträge) -> dann den Slug in src/index_orte.json eintragen. True = wieder alle indexierbar.
ALLE_ORTE_INDEXIEREN = False
INDEX_ORTE = set(json.loads((SRC / "index_orte.json").read_text(encoding="utf-8"))["slugs"])
# Bezirks-Seiten (Leistung × Bezirk): seit 14.11.2026 auf noindex (Talals Entscheidung), bleiben online
BEZIRKE_INDEXIEREN = False
# Ab-Preis je Leistung (aus PREISE, siehe preise()). None = nur Link zum Rechner.
L_PREIS = {"keller-entruempeln-hamburg": 190, "dachboden-entruempeln-hamburg": 190, "garage-entruempeln-hamburg": 190,
           "wohnungsaufloesung-hamburg": 300, "haushaltsaufloesung-hamburg": 300, "nachlassaufloesung-hamburg": 300,
           "hausaufloesung-hamburg": 1000, "messie-wohnung-raeumen-hamburg": 790, "sperrmuell-abholen-hamburg": 129}
ORT_FOTOS = ["hero", "wohnung", "kartons", "haushalt", "transporter", "speicher"]


def slugify(s):
    s = s.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss"), (".", ""), ("–", "-")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def ortslug(name):
    return "entruempelung-hamburg-" + slugify(name.replace("Hamburg-", ""))


for o in ORTE:
    o["slug"] = ortslug(o["name"])
SLUG_BY_NAME = {o["name"]: o["slug"] for o in ORTE}
_fehlt = INDEX_ORTE - {o["slug"] for o in ORTE}
assert not _fehlt, f"index_orte.json: unbekannte Slugs {sorted(_fehlt)}"


def ort_indexiert(o):
    return ALLE_ORTE_INDEXIEREN or o["slug"] in INDEX_ORTE

BEZ_SLUG = {"Hamburg-Mitte": "hamburg-mitte", "Altona": "altona", "Eimsbüttel": "eimsbuettel", "Hamburg-Nord": "hamburg-nord",
            "Wandsbek": "wandsbek", "Bergedorf": "bergedorf", "Harburg": "harburg"}
L_BY_SLUG = {l["slug"]: l for l in LEIST}


def bz_slug(leistung, bezirk):
    return leistung.replace("-hamburg", "") + "-bezirk-" + BEZ_SLUG[bezirk]


BZ = []
for _f in sorted((SRC / "bezirke").glob("*.json")):
    for _e in json.loads(_f.read_text(encoding="utf-8")):
        assert _e["leistung"] in L_BY_SLUG, f"{_f.name}: unbekannte Leistung {_e['leistung']}"
        assert _e["bezirk"] in BEZ_SLUG, f"{_f.name}: unbekannter Bezirk {_e['bezirk']}"
        _e["slug"] = bz_slug(_e["leistung"], _e["bezirk"])
        BZ.append(_e)
BZ_BY = {(e["leistung"], e["bezirk"]): e for e in BZ}
UMLAND = []
for _f in sorted((SRC / "umland").glob("*.json")) if (SRC / "umland").exists() else []:
    UMLAND += json.loads(_f.read_text(encoding="utf-8"))
UMLAND.sort(key=lambda u: u["ort"])


def pick(key, options):
    h = int(hashlib.md5(key.encode()).hexdigest(), 16)
    return options[h % len(options)]


# ---------------------------------------------------------------- kleine Bausteine
def mascot(size=40, label=None):
    a = f'role="img" aria-label="{E(label)}"' if label else 'aria-hidden="true"'
    return (f'<svg viewBox="0 0 120 120" width="{size}" height="{size}" {a}>'
            '<circle cx="60" cy="70" r="36" fill="#FBF6EA" stroke="#1F2A44" stroke-width="6"/>'
            '<path d="M22 56 Q24 26 60 24 Q96 26 98 56 Z" fill="#1F2A44"/>'
            '<path d="M18 57 Q60 69 102 57 L102 63 Q60 77 18 63 Z" fill="#1F2A44"/>'
            '<circle cx="60" cy="37" r="5" fill="#F2C230"/>'
            '<circle cx="47" cy="81" r="4.5" fill="#1F2A44"/><circle cx="73" cy="81" r="4.5" fill="#1F2A44"/>'
            '<path d="M46 92 Q60 103 74 92" fill="none" stroke="#1F2A44" stroke-width="5" stroke-linecap="round"/></svg>')


ICONS = {
    "chat": "M4 5h16a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H9l-5 4v-4H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zM8 10h8M8 13h5",
    "haus": "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z",
    "lampe": "M8 3h8l3 8H5zM12 11v8M8 21h8",
    "treppe": "M3 20h4v-4h4v-4h4V8h4V4h2",
    "dach": "M2 20L12 4l10 16M7 20v-5h10v5",
    "rahmen": "M4 4h16v16H4zM4 16l5-5 4 4 3-3 4 4M15 8.5a1 1 0 1 0 0 .01",
    "kisten": "M3 13h8v8H3zM13 13h8v8h-8zM8 4h8v9H8zM6 16h2M16 16h2M11 7h2",
    "koffer": "M3 8h18v12H3zM8 8V5h8v3M3 13h18M11 13v2h2v-2",
    "sofa": "M5 10V8a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v2M3 12a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v5H3zM5 17v2M19 17v2",
    "auge": "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5",
    "euro": "M17 6.5A7 7 0 1 0 17 17.5M4 10h9M4 14h9",
    "pin": "M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11zM12 8a2 2 0 1 0 0 4a2 2 0 1 0 0-4",
    "kreis": "M20 12a8 8 0 0 1-14.3 5M4 12a8 8 0 0 1 14.3-5M18 3v4h-4M6 21v-4h4",
    "tv": "M3 6h18v12H3zM8 21h8M12 18v3",
    "bett": "M2 11h20v6H2zM2 17v3M22 17v3M5 11V8h6v3",
    "akten": "M3 8h18v12H3zM3 8l2-4h14l2 4M9 13h6",
    "rolle": "M5 5h11v14H5zM16 5a2.5 7 0 0 1 0 14M5 9h11M5 15h11",
    "stuhl": "M7 3v18M7 13h10v8M17 13l1-5H7",
    "shirt": "M8 3L3 6l2 4 3-1v12h8V9l3 1 2-4-5-3a4 4 0 0 1-8 0z",
    "tasse": "M4 9h13v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM17 10h2a2.5 2.5 0 0 1 0 5h-2M8 3v3M12 3v3",
    "rad": "M5.5 14a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7M18.5 14a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7M5.5 17.5L9 10h7l2.5 7.5M8 7h3M16 10l-4.5 7.5",
    "schluessel": "M15 3a5 5 0 1 0 0 10a5 5 0 1 0 0-10M11.5 11.5L3 20M6 17l2 2M8.5 14.5l2 2",
    "kalender": "M3 5h18v16H3zM3 10h18M8 3v4M16 3v4",
    "post": "M3 5h18v14H3zM3 6l9 7 9-7",
    "besen": "M14 3l-4 10M6 13h8l2 8H4zM8 17v4M12 17v4",
    "schild": "M12 3l7 3v5c0 4.5-3 8.2-7 10-4-1.8-7-5.5-7-10V6zM9 12l2 2 4-4",
    "uhr": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2",
    "werkzeug": "M14.7 6.3a4 4 0 0 0-5.4 5.1L4 16.7 7.3 20l5.3-5.3a4 4 0 0 0 5.1-5.4l-2.4 2.4-2.6-.7-.7-2.6z",
    "lkw": "M3 7h11v9H3zM14 10h4l3 3v3h-7M7 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM17 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "telefon": "M5 3h4l2 5-2.5 1.5a12 12 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z",
}


def icon(name, size=28, cls="ic"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" width="{size}" height="{size}" aria-hidden="true">'
            f'<path d="{ICONS[name]}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


HAKEN = '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="#1F2A44"/><path d="M7 12.5l3.2 3L17 9" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
KREUZ = '<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true"><circle cx="12" cy="12" r="10.2" fill="none" stroke="#1F2A44" stroke-width="1.6"/><path d="M8.5 8.5l7 7M15.5 8.5l-7 7" stroke="#1F2A44" stroke-width="1.6" stroke-linecap="round"/></svg>'
PFEIL = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def foto(key, cls="", lazy=True, sizes="100vw"):
    b = FOTOS[key]
    c = f' class="{cls}"' if cls else ""
    return (f'<img src="img/{b["datei"]}" width="{b["w"]}" height="{b["h"]}" alt="{E(b["alt"])}"'
            f'{c}{" loading=\"lazy\"" if lazy else " fetchpriority=\"high\""} decoding="async">')


# ---------------------------------------------------------------- Echte Fotos aus Aufträgen
def _vn_img(b, label=None):
    form = "quer" if b["w"] > b["h"] * 1.1 else ("hoch" if b["h"] > b["w"] * 1.1 else "quadrat")
    lab = f'<span class="vn-label{" nach" if label == "Nachher" else ""}">{label}</span>' if label else ""
    return (f'<div class="vn-bild {form}"><img src="img/{b["datei"]}" width="{b["w"]}" height="{b["h"]}" alt="{E(b["alt"])}" '
            f'loading="lazy" decoding="async">{lab}</div>')


def auftrag_figur(e):
    if "bild" in e:
        inner = _vn_img(e["bild"])
        cls = "vn einzel"
    else:
        inner = f'<div class="vn-paar{" hoch" if e.get("hoch") else ""}">{_vn_img(e["vorher"], "Vorher")}{_vn_img(e["nachher"], "Nachher")}</div>'
        cls = "vn"
    return f'<figure class="{cls}">{inner}<figcaption>{E(e["text"])}</figcaption></figure>'


def auftraege(eintraege, titel="Vorher und nachher", hid="auf-h"):
    if not eintraege:
        return ""
    figs = "".join(auftrag_figur(e) for e in eintraege)
    return f"""<section class="abschnitt auftraege" aria-labelledby="{hid}">
<p class="eyebrow">Aus unseren Aufträgen</p><h2 id="{hid}" data-auf>{E(titel)}</h2>
<div class="vn-liste">{figs}</div>
</section>
"""


def wa_link(text="Hallo Hinnerk, hier sind Fotos von dem, was geräumt werden soll. Ort: "):
    return f"https://wa.me/{F['telefon_link'].lstrip('+')}?text={quote(text)}"


def wa_knopf(cls="knopf knopf-wa"):
    return f'<a class="{cls}" href="{wa_link()}" target="_blank" rel="noopener">{icon("chat", 22)}<span>Fotos per WhatsApp schicken</span></a>'


DS_WHATSAPP = """<h2>4a. WhatsApp</h2><p>Auf dieser Website gibt es einen Link zu WhatsApp. Beim Aufruf der Seite werden dadurch keine Daten an WhatsApp übertragen; erst wenn Sie den Link anklicken, öffnet sich WhatsApp. Schreiben Sie uns dort, verarbeitet auch WhatsApp (WhatsApp Ireland Limited, ein Unternehmen der Meta-Gruppe) Ihre Daten nach den eigenen Datenschutzbestimmungen; dabei können Daten in die USA übermittelt werden. Wir nutzen Ihre Nachricht und Fotos nur, um Ihre Anfrage zu bearbeiten (Art. 6 Abs. 1 lit. b DSGVO). Wenn Sie das nicht möchten, erreichen Sie uns per E-Mail oder Telefon.</p>"""


def _wa_box():
    return ('<div class="wa-box"><p><b>Schneller mit Fotos:</b> Schicken Sie uns ein paar Bilder der Räume per WhatsApp. '
            'Dann können wir den Aufwand vorab einschätzen.</p>' + wa_knopf() + '</div>')


def tel_link(text=None):
    return f'<a href="tel:{F["telefon_link"]}">{E(text or F["telefon"])}</a>' if F["telefon"] else ""


def mailto(betreff, text):
    return f"mailto:{F['email']}?subject={quote(betreff)}&body={quote(text)}"


ANFRAGE_TEXT = "Moin Hinnerk,\n\nich möchte eine kostenlose Besichtigung.\nWas soll geräumt werden: \nStadtteil: \nWunschtermin: \nRückrufnummer: \n"


def firma_schema():
    s = {"@type": "HomeAndConstructionBusiness", "@id": BASE + "#firma", "name": "Hinnerk Entrümpelung", "alternateName": F["name"], "url": BASE,
         "email": F["email"], "logo": BASE + "logo.png", "image": BASE + "img/" + FOTOS["hero"]["datei"], "description": F["beschreibung"],
         "priceRange": f"ab {PREISE[0][2]} € – Festpreis nach kostenloser Besichtigung",
         "address": {"@type": "PostalAddress", "streetAddress": F["strasse"], "postalCode": F["plz"],
                     "addressLocality": F["ort"], "addressCountry": "DE"},
         "areaServed": [{"@type": "City", "name": "Hamburg"}] + [{"@type": "AdministrativeArea", "name": f"Bezirk {b}"} for b in BEZIRKE],
         "knowsAbout": ["Entrümpelung", "Haushaltsauflösung", "Wohnungsauflösung", "Nachlassauflösung", "Messie-Wohnung räumen",
                        "Büroauflösung", "Keller entrümpeln", "Sperrmüll abholen", "Recyclinghöfe Hamburg"],
         "makesOffer": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": l["name"], "url": BASE + l["slug"] + ".html"},
                        **({"priceSpecification": {"@type": "PriceSpecification", "minPrice": L_PREIS[l["slug"]], "priceCurrency": "EUR", "valueAddedTaxIncluded": True}}
                           if L_PREIS.get(l["slug"]) else {})} for l in LEIST],
         "slogan": "Erst kostenlos besichtigen, dann ein fester Preis."}
    if F["telefon"]:
        s["telephone"] = F["telefon_link"]
    if F.get("erreichbar"):
        z = F["erreichbar"]["schema"]
        s["openingHoursSpecification"] = [{"@type": "OpeningHoursSpecification", "dayOfWeek": z["tage"], "opens": z["von"], "closes": z["bis"]}]
    if SITE.get("profile"):
        s["sameAs"] = SITE["profile"]
    return s


def kurz_titel(t, grenze=62):
    """Google schneidet Titel ab ca. 60 Zeichen ab – dann lieber den Marken-Anhang weglassen als das Keyword."""
    if len(t) > grenze and t.endswith(" | Hinnerk"):
        t = t[:-len(" | Hinnerk")]
    return t


def kurz_beschreibung(d, grenze=158):
    """Beschreibung bis ca. 158 Zeichen: am letzten Satzende kürzen, sonst am letzten Wort mit …"""
    if len(d) <= grenze:
        return d
    cut = d[:grenze]
    ende = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    if ende >= 90:
        return cut[:ende + 1]
    return cut[:cut.rfind(" ")].rstrip(" ,;:–-") + " …"


def head(title, desc, path, schema=None, robots="index,follow", preload=None, stile=None, viewport="width=device-width, initial-scale=1"):
    """stile: eigene Vorlade- und CSS-Zeilen (nur Startseite „Haus bei Nacht“), sonst Figtree + assets/site.css."""
    title, desc = kurz_titel(title), kurz_beschreibung(desc)
    graph = [firma_schema()] + (schema or [])
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    canon = BASE + ("" if path == "index.html" else path)
    pre = f'<link rel="preload" href="img/{FOTOS[preload]["datei"]}" as="image">\n' if preload else ""
    if stile is None and NACHT_UNTER:
        stile = ('<link rel="preload" href="assets/nacht/schrift/inter-tight-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
                 '<link rel="stylesheet" href="assets/nacht/e1.css">\n<link rel="stylesheet" href="assets/nacht/hinnerk.css">\n'
                 '<link rel="stylesheet" href="assets/nacht/alt.css">\n<link rel="stylesheet" href="assets/nacht/unter.css">')
        viewport = "width=device-width,initial-scale=1,viewport-fit=cover"
    if stile is None:
        stile = f'<link rel="preload" href="assets/fonts/figtree-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>\n{pre}<link rel="stylesheet" href="assets/site.css">'
    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="{viewport}">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:locale" content="de_DE">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{BASE}img/{FOTOS[preload or 'hero']['datei']}">
<meta name="theme-color" content="#1F2A44">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="logo.png">
{stile}
<script type="application/ld+json">{ld}</script>
<!--gc--><script data-goatcounter="https://hinnerk-entruempelung.goatcounter.com/count" async src="/goatcounter-count.js"></script><script>document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a[href]');if(!a||!window.goatcounter||!window.goatcounter.count)return;var h=a.getAttribute('href'),n='';if(h.indexOf('tel:')===0)n='klick-telefon';else if(h.indexOf('https://wa.me/')===0)n='klick-whatsapp';else if(h.indexOf('mailto:')===0)n='klick-email';if(n)window.goatcounter.count({{path:n,title:location.pathname,event:true}});}});</script><!--/gc-->
</head>
<body>
<a class="skip" href="#inhalt">Zum Inhalt springen</a>
"""


VORTEILE_BAND = ["Kostenlose Besichtigung", "Festpreis vor Beginn", "Vollversichert", "Wertanrechnung", "Rückmeldung meist in unter 2 Std.",
                 "Auch am Wochenende ohne Aufpreis", "In allen 99 Hamburger Stadtteilen", "Getrennte Entsorgung"]


def bar():
    if NACHT_UNTER:
        return '<div class="seite e1">\n' + NACHT_BLOECKE["fest"] + "\n"
    band = "".join(f'<span>✓ {E(v)}</span><i aria-hidden="true">•</i>' for v in VORTEILE_BAND)
    nav = (f'<a href="./#leistungen">Leistungen</a><a href="./#ablauf">So läuft’s</a>'
           f'<a href="preise.html">Preise</a><a href="einsatzgebiet.html">Stadtteile</a><a href="ratgeber.html">Ratgeber</a>')
    kopf = (f'<a class="kopf-knopf" href="tel:{F["telefon_link"]}" aria-label="Hinnerk anrufen: {F["telefon"]}">{icon("telefon", 22)}<span>{F["telefon"]}</span></a>'
            if F["telefon"] else f'<a class="kopf-knopf" href="#anfrage" aria-label="Anfrage an Hinnerk">{icon("post", 22)}<span>Anfrage</span></a>')
    menue_tel = f'<a class="knopf knopf-gelb" href="tel:{F["telefon_link"]}">Anrufen: {F["telefon"]}</a>' if F["telefon"] else ""
    menue_leist = "".join(f'<a href="{l["slug"]}.html">{E(l["name"])}</a>' for l in LEIST)
    return f"""<div class="laufband" role="region" aria-label="Unsere Versprechen"><div class="lauf">{band}{band.replace('<span>', '<span aria-hidden="true">')}</div></div>
<header class="kopf">
<details class="menue"><summary aria-label="Menü öffnen"><span></span><span></span><span></span></summary>
<nav aria-label="Menü">{nav}<a href="ueber-hinnerk.html">Über Hinnerk</a><a href="kontakt.html">Kontakt</a><hr>{menue_leist}<a class="knopf" href="{mailto('Anfrage Entrümpelung', ANFRAGE_TEXT)}">Kostenlos anfragen</a>{menue_tel}</nav></details>
<nav class="haupt" aria-label="Hauptmenü">{nav}</nav>
<a class="wort" href="./" aria-label="Hinnerk – Entrümpelung Hamburg, zur Startseite">{mascot(34)}<span>HINNERK</span></a>
{kopf}
</header>
<main id="inhalt">
"""


def held_preise():
    p = {n: v for n, _, v in PREISE}
    teile = [("Keller", p["Keller, Dachboden oder Garage"]), ("1-Zimmer-Wohnung", p["1-Zimmer-Wohnung"]), ("Haus", p["Haus"])]
    return '<p class="held-preise">' + " · ".join(f'{E(n)} <b>ab {v:,} €</b>'.replace(",", ".") for n, v in teile) + '</p>'


def held(h1, satz, knopf, href, bild_key, eyebrow=None, klein=False, chip=None, preise="", wa=True):
    if NACHT_UNTER:
        return nacht_held(h1, satz, knopf, href, eyebrow, klein)
    # Seit 18.12.2026 (SEO-Plan Phase 1, Vorbild der Top-Entrümpler): Google-Sterne und WhatsApp-Foto-Anfrage
    # stehen auf jeder Seite ganz oben. chip=None -> Google-Chip automatisch, chip="" -> keiner.
    eb = f'<p class="eyebrow hell">{E(eyebrow)}</p>' if eyebrow else ""
    if chip is None:
        chip = google_chip("g-chip g-chip-held")
    wa_k = (f'<a class="knopf knopf-wa" href="{wa_link()}" target="_blank" rel="noopener">{icon("chat", 22)}<span>Fotos per WhatsApp</span></a>'
            if (wa and F.get("whatsapp") and F.get("telefon_link")) else "")
    hinweis = ('<p class="held-hinweis">Fotos schicken, erste Einschätzung bekommen – Antwort meist in unter 2 Stunden.</p>'
               if wa_k else "")
    return f"""<section class="held{' held-klein' if klein else ''}" aria-labelledby="h1">
<div class="held-karte">
{foto(bild_key, lazy=False)}
<div class="held-text">{eb}<h1 id="h1">{h1}</h1><p>{E(satz)}</p>{preise}<div class="held-knoepfe"><a class="knopf knopf-weiss" href="{href}">{E(knopf)}</a>{wa_k}</div>{hinweis}{chip}</div>
</div>
</section>
"""


GOOGLE = SITE.get("google")
STIMMEN = SITE.get("stimmen", [])
STERNE = '<span class="sterne" aria-hidden="true">★★★★★</span>'


def google_chip(cls="g-chip"):
    """Google-Bewertung als Link zum Profil – Zahlen kommen aus site.json und werden dort gepflegt."""
    if not GOOGLE:
        return ""
    n = GOOGLE.get("anzahl")
    anz = f' · {n} {"Bewertung" if n == 1 else "Bewertungen"}' if n else ""
    return (f'<a class="{cls}" href="{E(GOOGLE["profil"])}" target="_blank" rel="noopener">{STERNE}'
            f'<span><b>{E(GOOGLE["sterne"])}</b> bei Google{anz}</span></a>')


def stimmen(hid="st-h"):
    if NACHT_UNTER:
        return (NACHT_ZU + NACHT_BLOECKE["stimmen"] + NACHT_AUF) if NACHT_BLOECKE.get("stimmen") else ""
    if not (GOOGLE and STIMMEN):
        return ""
    karten = "".join(
        f'<figure class="stimme" data-auf>{STERNE}<blockquote><p>„{E(s["text"])}“</p></blockquote>'
        f'<figcaption><b>{E(s["name"])}</b> · {E(s["auftrag"])} · {E(s["quelle"])}, {E(s["monat"])}</figcaption></figure>'
        for s in STIMMEN)
    return f"""<section class="abschnitt stimmen" aria-labelledby="{hid}">
<div class="stimmen-kopf"><div><p class="eyebrow">Bewertungen</p><h2 id="{hid}" data-auf>Was Kunden sagen</h2></div>
<p data-auf>Echte Bewertungen stehen öffentlich auf Google – dort können Sie alle nachlesen.</p></div>
<div class="stimmen-liste">{karten}
<div class="stimme stimme-g" data-auf>{google_chip("g-chip g-chip-gross")}
<a class="knopf" href="{E(GOOGLE["profil"])}" target="_blank" rel="noopener">Alle Bewertungen auf Google</a>
<a class="knopf knopf-gelb" href="{E(GOOGLE["bewerten"])}" target="_blank" rel="noopener">Hinnerk bewerten</a></div>
</div>
</section>
"""


def zwei_karten(items):
    k = "".join(f'<a class="bildkarte" href="{href}">{foto(f, sizes="50vw")}<span class="oben">{E(o)}</span><span class="unten">{E(u)}</span></a>'
                for href, f, o, u in items)
    return f'<section class="zwei" aria-label="Beliebte Leistungen">{k}</section>\n'


def vorteile(ab_preis=False):
    v = [("auge", "Kostenlose Besichtigung", "Hinnerk sieht sich alles vor Ort an. Das kostet nichts und verpflichtet zu nichts."),
         ("euro", f"Ab {PREISE[0][2]} €, fester Preis" if ab_preis else "Fester Preis vorher", "Sie kennen den Preis, bevor jemand eine Kiste anfasst."),
         ("kreis", "Getrennt entsorgt", "Sperrmüll, Holz, Metall und Elektrogeräte gehen getrennt zu den Recyclinghöfen."),
         ("pin", "Ganz Hamburg", "In allen 99 Stadtteilen und im Umland unterwegs." if UMLAND else "In allen 99 Stadtteilen und 7 Bezirken unterwegs."),
         ("schild", "Vollversichert", "Mit Betriebshaftpflicht – falls doch einmal etwas zu Bruch geht."),
         ("euro", "Wertanrechnung", "Was noch Wert hat, rechnen wir an. Das senkt Ihren Festpreis."),
         ("uhr", "Schnelle Rückmeldung", "Meist in unter 2 Stunden – rund um die Uhr, 7 Tage die Woche."),
         ("kalender", "Auch am Wochenende", "Termine auch am Wochenende – ohne Aufpreis.")]
    k = "".join(f'<li data-auf style="--d:{i * 70}ms"><span class="kreisicon">{icon(ic, 46)}</span><h3>{E(t)}</h3><p>{E(p)}</p></li>' for i, (ic, t, p) in enumerate(v))
    return f'<section class="abschnitt vorteile" aria-labelledby="vorteile-h"><h2 id="vorteile-h" class="sr">Was Sie bei Hinnerk bekommen</h2><ul>{k}</ul></section>\n'


def leistungs_reihe(titel="Was Hinnerk räumt", ausser=None):
    if NACHT_UNTER:
        return nacht_leist(titel, ausser)
    karten = []
    for l in LEIST:
        if l["slug"] == ausser:
            continue
        karten.append(f'<li><a class="karte" href="{l["slug"]}.html">{foto(L_FOTO[l["slug"]], sizes="300px")}'
                      f'<span class="karte-text"><b>{E(l["name"])}</b><span>{E(l["kurz"])}</span><em>Mehr erfahren {PFEIL}</em></span></a></li>')
    return f"""<section class="abschnitt" id="leistungen" aria-labelledby="leist-h">
<div class="kopfzeile"><h2 id="leist-h" data-auf>{E(titel)}</h2><div class="pfeile"><button type="button" data-schieb="-1" aria-label="Zurück blättern">‹</button><button type="button" data-schieb="1" aria-label="Weiter blättern">›</button></div></div>
<ul class="reihe" data-reihe>{''.join(karten)}</ul>
</section>
"""


AUSWAHL = [("haus", "Ganze Wohnung", "wohnungsaufloesung-hamburg"), ("haus", "Ganzes Haus", "hausaufloesung-hamburg"),
           ("lampe", "Haushalt", "haushaltsaufloesung-hamburg"), ("rahmen", "Nachlass", "nachlassaufloesung-hamburg"),
           ("treppe", "Keller", "keller-entruempeln-hamburg"), ("dach", "Dachboden", "dachboden-entruempeln-hamburg"),
           ("rad", "Garage", "garage-entruempeln-hamburg"), ("kisten", "Messie-Wohnung", "messie-wohnung-raeumen-hamburg"),
           ("koffer", "Büro", "bueroaufloesung-hamburg"), ("akten", "Laden & Lager", "firmenaufloesung-hamburg"),
           ("sofa", "Sperrmüll", "sperrmuell-abholen-hamburg"), ("schluessel", "Für Vermieter", "entruempelung-fuer-vermieter-hamburg")]


def auswahl():
    k = "".join(f'<a href="{s}.html">{icon(ic, 34)}<span>{E(t)}</span></a>' for ic, t, s in AUSWAHL)
    return f"""<section class="abschnitt" aria-labelledby="wahl-h">
<div class="wahl">{foto("kartons")}<div class="wahl-innen"><h2 id="wahl-h" data-auf>Was soll raus?</h2><p data-auf>Wählen Sie eins aus</p>
<div class="wahl-knoepfe" data-auf style="--d:100ms">{k}</div></div></div>
</section>
"""


DINGE = [("sofa", "Möbel"), ("tv", "Elektrogeräte"), ("bett", "Matratzen"), ("akten", "Akten & Kartons"), ("rolle", "Teppiche"),
         ("stuhl", "Gartenmöbel"), ("shirt", "Kleidung"), ("tasse", "Hausrat"), ("rad", "Fahrräder")]


def dinge():
    k = "".join(f'<li data-auf style="--d:{i * 40}ms"><span class="kreisicon">{icon(ic, 44)}</span>{E(t)}</li>' for i, (ic, t) in enumerate(DINGE))
    return f"""<section class="abschnitt dinge" aria-labelledby="dinge-h">
<p class="eyebrow">Hinnerk nimmt mit</p><h2 id="dinge-h" data-auf>Vom Sofa bis zur letzten Kiste</h2>
<ul>{k}</ul>
</section>
"""


ABLAUF = [("post", "Anfrage", "Sie schreiben kurz, was raus soll: Wohnung, Haus, Keller oder ein paar Möbel. Ein Foto hilft, ist aber kein Muss" + (" – am schnellsten per WhatsApp." if F.get("whatsapp") else ".")),
          ("auge", "Besichtigung", "Hinnerk kommt vorbei und sieht sich Räume, Treppen und den Weg zum Wagen an. Kostenlos und unverbindlich."),
          ("euro", "Festpreis", "Sie bekommen einen festen Preis, bevor wir anfangen. Was wir gesehen haben, ist darin enthalten."),
          ("kisten", "Räumung", "Am vereinbarten Tag räumen wir. Was Sie behalten möchten, bleibt stehen – vorher klar abgesprochen."),
          ("kreis", "Entsorgung", "Sperrmüll, Holz, Metall und Elektrogeräte gehen getrennt zu den Recyclinghöfen der Stadtreinigung.")]


def ablauf(titel, text):
    if NACHT_UNTER:
        return NACHT_ZU + NACHT_BLOECKE["ablauf"] + NACHT_AUF
    k = "".join(f'<li data-auf style="--d:{i * 60}ms"><span class="nr">{i + 1}</span><span class="kreisicon klein">{icon(ic, 30)}</span><h3>{E(n)}</h3><p>{E(t)}</p></li>'
                for i, (ic, n, t) in enumerate(ABLAUF))
    return f"""<section class="abschnitt" id="ablauf" aria-labelledby="ablauf-h">
<div class="ablauf-kopf"><div><p class="eyebrow">So läuft’s</p><h2 id="ablauf-h" data-auf>{E(titel)}</h2></div><p data-auf>{E(text)}</p></div>
<ol class="schritte" tabindex="0" aria-label="Ablauf in Schritten">{k}</ol>
</section>
"""


VERGLEICH = ["Kein Transporter mieten", "Kein Schleppen durchs Treppenhaus", "Keine Fahrten zum Recyclinghof",
             "Kosten vorher klar", "Ein Termin, dann ist es leer"]


def start_preise():
    zeilen = "".join(f'<tr><th scope="row">{E(n)}<span class="klein-zeile">{E(z)}</span></th><td>ab {f"{p:,}".replace(",", ".")} €</td></tr>' for n, z, p in PREISE[:6])
    return f"""<section class="abschnitt vergleich" aria-labelledby="pr-h">
<div class="vgl-kopf"><h2 id="pr-h" data-auf>Was kostet eine Entrümpelung in Hamburg?</h2><p data-auf>Richtpreise inklusive Arbeit, Transport und Entsorgung. Den festen Preis nennen wir nach der kostenlosen Besichtigung.</p>
<a class="knopf" href="preise.html#rechner">Preis berechnen</a></div>
<div class="tabelle preis-tabelle" data-auf><table><thead><tr><th scope="col">Was</th><th scope="col">Preis</th></tr></thead><tbody>{zeilen}</tbody></table></div>
</section>
"""


def vergleich():
    rows = "".join(f'<tr><th scope="row">{E(r)}</th><td class="wir">{HAKEN}<span class="sr">Ja</span></td><td>{KREUZ}<span class="sr">Nein</span></td></tr>' for r in VERGLEICH)
    return f"""<section class="abschnitt vergleich" aria-labelledby="vgl-h">
<div class="vgl-kopf"><h2 id="vgl-h" data-auf>Hinnerk oder selbst machen?</h2><p data-auf>Selbst räumen klingt günstig – bis man Wagen, Helfer und Fahrten zusammenrechnet.</p>
<a class="knopf" href="#anfrage">Kostenlos besichtigen lassen</a></div>
<div class="tabelle" data-auf><table>
<thead><tr><td></td><th scope="col" class="wir"><span class="wort klein">{mascot(26)}HINNERK</span></th><th scope="col">Selbst machen</th></tr></thead>
<tbody>{rows}</tbody></table></div>
</section>
"""


RECYCLINGHOEFE = [
    ("West", [("St. Pauli", "Feldstraße 69"), ("Bahrenfeld", "Rondenbarg 52 a"), ("Osdorf", "Brandstücken 36"), ("Niendorf", "Krähenweg 22")]),
    ("Nord und Ost", [("Hummelsbüttel", "Lademannbogen 32"), ("Steilshoop", "Schwarzer Weg 10"), ("Sasel", "Volksdorfer Weg 196"), ("Wandsbek", "Wilma-Witte-Stieg 6")]),
    ("Süd und Südost", [("Billbrook", "Liebigstraße 66"), ("Bergedorf", "Kampweg 9"), ("Harburg", "Neuländer Kamp 6"), ("Neugraben-Fischbek", "Am Aschenland 11")]),
]


def finder():
    daten = {o["name"]: {"b": o["bezirk"], "r": f'{o["recyclinghof"]["ort"]}, {o["recyclinghof"]["adresse"]}', "s": o["slug"]} for o in ORTE}
    opts = []
    for b in BEZIRKE:
        os_ = "".join(f'<option>{E(o["name"])}</option>' for o in sorted([o for o in ORTE if o["bezirk"] == b], key=lambda x: x["name"]))
        opts.append(f'<optgroup label="Bezirk {E(b)}">{os_}</optgroup>')
    gruppen = "".join(f'<div><h3>{E(g)}</h3><ul>' + "".join(f'<li><b>{E(n)}</b>{E(a)}</li>' for n, a in items) + '</ul></div>' for g, items in RECYCLINGHOEFE)
    return f"""<section class="abschnitt" id="stadtteile" aria-labelledby="finder-h">
<div class="finder-raster">
<div class="finder" id="finder" data-mail="{F['email']}" data-auf>
<span class="kreisicon">{icon('pin', 40)}</span>
<h2 id="finder-h">Wo wohnen Sie?</h2>
<p>Hinnerk ist in allen 99 Hamburger Stadtteilen unterwegs.</p>
<label for="ort-wahl" class="sr">Ihr Stadtteil</label>
<select id="ort-wahl"><option value="">Stadtteil wählen …</option>{''.join(opts)}</select>
<div class="ergebnis" aria-live="polite"><noscript><p><a href="einsatzgebiet.html">Alle Stadtteile ansehen</a></p></noscript></div>
</div>
<div class="hoefe" data-auf style="--d:100ms">
<p class="eyebrow">Hier landet, was Hinnerk trägt</p>
<h2>Die zwölf Recyclinghöfe</h2>
<div class="hoefe-spalten">{gruppen}</div>
<p class="klein">Quelle: Stadtreinigung Hamburg, INFO 2026</p>
</div>
</div>
<script type="application/json" id="finder-daten">{json.dumps(daten, ensure_ascii=False)}</script>
</section>
"""


def faq_schema(faq):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q["q"],
            "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in faq]}


def fragen(titel, faq, n=6):
    if NACHT_UNTER:
        return nacht_fragen(titel, faq[:n] if n else faq)
    k = "".join(f'<details name="faq"{" open" if i == 0 else ""}><summary>{E(q["q"])}<span class="plus" aria-hidden="true"></span></summary><p>{E(q["a"])}</p></details>'
                for i, q in enumerate(faq[:n]))
    return f"""<section class="abschnitt" id="fragen" aria-labelledby="faq-h">
<div class="fragen"><div><p class="eyebrow">Gut zu wissen</p><h2 id="faq-h" data-auf>{E(titel)}</h2>
<p>Ihre Frage ist nicht dabei? <a href="mailto:{F['email']}">Schreiben Sie uns.</a></p></div>
<div class="faq" data-auf>{k}</div></div>
</section>
"""


def anfrage(seite, ort=""):
    return f"""<section class="abschnitt" id="anfrage" aria-labelledby="anfrage-h">
<div class="anfrage">
<div class="anfrage-links">
<span class="kreisicon">{mascot(64)}</span>
<h2 id="anfrage-h" data-auf>Erst ansehen, dann Festpreis.</h2>
<p data-auf>Schreiben Sie kurz, was geräumt werden soll. Hinnerk meldet sich, besichtigt kostenlos und nennt Ihnen einen festen Preis.</p>
<ul class="haken"><li>{HAKEN}Kostenlose Besichtigung</li><li>{HAKEN}Festpreis vor Beginn</li><li>{HAKEN}Vollversichert, mit Wertanrechnung</li><li>{HAKEN}Rückmeldung meist in unter 2 Stunden</li></ul>
<p class="ansprech"><span>Ihr Ansprechpartner</span><b>{E(F['inhaber'])}</b>Inhaber{(' · erreichbar ' + E(F['erreichbar']['text'])) if F.get('erreichbar') else ''}</p>
<p class="klein">{('Telefon: ' + tel_link() + '<br>') if F['telefon'] else ''}E-Mail: <a href="mailto:{F['email']}">{F['email']}</a></p>
{_wa_box() if F.get("whatsapp") else ""}
</div>
<form id="anfrage-form" data-mail="{F['email']}" data-seite="{E(seite)}">
<label>Was soll geräumt werden?<select name="was"><option>Ganze Wohnung</option><option>Ganzes Haus</option><option>Haushaltsauflösung</option><option>Nachlass</option><option>Messie-Wohnung</option><option>Büro</option><option>Laden, Lager oder Werkstatt</option><option>Keller</option><option>Dachboden</option><option>Garage oder Schuppen</option><option>Sperrmüll</option><option>Tapeten oder Teppich entfernen</option><option>Endreinigung</option><option>Umzug</option><option>Einlagerung</option><option>Renovierung</option><option>Grundreinigung</option><option>Rückbau oder Demontage</option><option>Schwermüll (Bauschutt, Steine)</option><option>Möbeltaxi oder Transport</option></select></label>
<label>Ort oder Stadtteil<input name="ort" value="{E(ort)}" autocomplete="address-level2"></label>
<label>Wunschtermin<input name="termin" placeholder="z. B. Ende November"></label>
<label class="breit">Kurze Beschreibung<textarea name="nachricht" placeholder="Wie viele Zimmer? Welches Stockwerk? Gibt es einen Aufzug?"></textarea></label>
<label>Ihr Name<input name="name" autocomplete="name" required></label>
<label>Telefon für Rückruf<input name="telefon" type="tel" autocomplete="tel"></label>
<button class="knopf breit" type="submit">Anfrage per E-Mail senden</button>
<p class="klein breit">Das Formular öffnet Ihr E-Mail-Programm. Auf dieser Website wird nichts gespeichert.</p>
</form>
</div>
</section>
"""


def fuss():
    if NACHT_UNTER:
        return nacht_fuss()
    leist = "".join(f'<li><a href="{l["slug"]}.html">{E(l["name"])}</a></li>' for l in LEIST)
    bez = "".join(f'<li><a href="einsatzgebiet.html#{slugify(b)}">{E(b)}</a></li>' for b in BEZIRKE)
    rat = "".join(f'<li><a href="{r["slug"]}.html">{E(r["kurz_titel"])}</a></li>' for r in RAT[:5]) + '<li><a href="ratgeber.html">Alle Fragen</a></li>'
    return f"""</main>
<footer class="fuss">
<div class="fuss-oben">
<div class="fuss-marke"><span class="wort">{mascot(34)}HINNERK</span><p>Entrümpelung in Hamburg. Erst kostenlos besichtigen, dann ein fester Preis.</p>
<a class="knopf knopf-gelb" href="{mailto('Anfrage Entrümpelung', ANFRAGE_TEXT)}">Kostenlos anfragen</a></div>
<ul><li class="titel">Leistungen</li><li><a href="./">Entrümpelung Hamburg</a></li>{leist}</ul>
<ul><li class="titel">Bezirke</li>{bez}<li><a href="einsatzgebiet.html">Alle 99 Stadtteile</a></li></ul>
<ul><li class="titel">Ratgeber</li>{rat}</ul>
<ul><li class="titel">Kontakt</li><li>Inh. {E(F['inhaber'])}</li><li>{E(F['strasse'])}</li><li>{F['plz']} {E(F['ort'])}</li>{('<li>' + tel_link() + '</li>') if F['telefon'] else ''}<li><a href="mailto:{F['email']}">{F['email']}</a></li></ul>
</div>
<div class="fuss-unten"><span>© {date.today().year} Hinnerk – Entrümpelung Hamburg{''.join(f' · {E(x["text"])}: <a href="{E(x["url"])}">{E(x["name"])}</a>' for x in SITE.get("partner", []))}</span><span><a href="preise.html">Preise</a> · <a href="ueber-hinnerk.html">Über Hinnerk</a> · <a href="kontakt.html">Kontakt</a> · <a href="impressum.html">Impressum</a> · <a href="datenschutz.html">Datenschutz</a></span></div>
</footer>
{handy_leiste()}<script src="assets/site.js" defer></script>
</body>
</html>
"""


def handy_leiste():
    if not F["telefon"]:
        return ""
    return (f'<nav class="handy-leiste{" drei" if F.get("whatsapp") else ""}" aria-label="Schnellkontakt"><a href="tel:{F["telefon_link"]}">{icon("telefon", 20)}Anrufen</a>'
            + (f'<a class="wa" href="{wa_link()}" target="_blank" rel="noopener">{icon("chat", 20)}WhatsApp</a>' if F.get("whatsapp") else "")
            + f'<a href="kontakt.html#anfrage">{icon("post", 20)}Anfrage</a></nav>\n')


def krumen(items):
    lis, ld = [], []
    # Erste Brotkrume heißt überall „Entrümpelung Hamburg“ statt „Startseite“ (sprechender Link zur Startseite)
    items = [("Entrümpelung Hamburg", u) if (n == "Startseite" and u == "./") else (n, u) for n, u in items]
    for i, (name, url) in enumerate(items, 1):
        lis.append(f'<li><a href="{url}">{E(name)}</a></li>' if url else f'<li aria-current="page">{E(name)}</li>')
        it = {"@type": "ListItem", "position": i, "name": name}
        if url:
            it["item"] = BASE + ("" if url == "./" else url)
        ld.append(it)
    return (f'<nav class="krumen" aria-label="Brotkrumen"><ol>{"".join(lis)}</ol></nav>',
            {"@type": "BreadcrumbList", "itemListElement": ld})


def seitenkasten(titel, knopf, preis_ab=None):
    preis = (f'<p class="kasten-preis">{"ab " + f"{preis_ab:,}".replace(",", ".") + " € · " if preis_ab else ""}<a href="preise.html#rechner">Preise &amp; Kostenrechner</a></p>')
    return f"""<aside class="kasten" aria-label="Kostenlose Besichtigung">
<p class="kasten-titel">{E(titel)}</p>{preis}
<ul class="haken"><li>{HAKEN}Besichtigung kostenlos</li><li>{HAKEN}Festpreis vor Beginn</li><li>{HAKEN}Vollversichert</li><li>{HAKEN}Wertanrechnung</li></ul>
<a class="knopf breit" href="#anfrage">{E(knopf)}</a>
<p class="klein">{('oder anrufen: ' + tel_link() + '<br>') if F['telefon'] else ''}oder per E-Mail: <a href="mailto:{F['email']}">{F['email']}</a></p>
</aside>"""


# Echtes Änderungsdatum je Seite (für Sitemap-lastmod und dateModified): ändert sich nur, wenn sich der Inhalt ändert.
LASTMOD_DATEI = SRC / "lastmod.json"
LASTMOD = json.loads(LASTMOD_DATEI.read_text(encoding="utf-8")) if LASTMOD_DATEI.exists() else {}
SEITEN_DATUM = {}


def stand(key, inhalt):
    h = hashlib.md5(inhalt.encode("utf-8")).hexdigest()[:16]
    if LASTMOD.get(key, {}).get("h") != h:
        LASTMOD[key] = {"h": h, "d": HEUTE}
    return LASTMOD[key]["d"]


def write(path, text):
    if NACHT_UNTER and path.endswith(".html") and 'class="seite e1"' in text and '<main id="inhalt">' not in text:
        raise SystemExit(f"{path}: Kopfbereich fehlt (held() nicht aufgerufen)")
    if path.endswith(".html"):
        SEITEN_DATUM[path] = stand(path, re.sub(r'<!--gc-->.*?<!--/gc-->\n?', "", re.sub(r'"dateModified": "[0-9-]+"', "", text), flags=re.S))
    (OUT / path).write_text(text, encoding="utf-8")


START_FAQ = [
    {"q": "Was kostet eine Entrümpelung in Hamburg?", "a": "Das hängt davon ab, wie viel raus muss, in welchem Stockwerk und wie weit der Weg zum Wagen ist. Darum besichtigt Hinnerk kostenlos und nennt Ihnen danach einen festen Preis. Zur Orientierung: Keller ab 190 €, 1-Zimmer-Wohnung ab 300 €, Haus ab 1.000 € – alle Richtpreise und einen Kostenrechner finden Sie auf der Seite Preise."},
    {"q": "Welche Entrümpelungsfirma in Hamburg ist günstig?", "a": "Vergleichen Sie Festpreise, in denen Transport und Entsorgung schon enthalten sind. Hinnerk beginnt bei {{keller}} für einen Keller, {{z1}} für eine 1-Zimmer-Wohnung und {{haus}} für ein Haus. Andere Hamburger Anbieter nennen für einen Keller Ab-Preise von 190 bis 450 € (Stand Januar 2027). Den ganzen Vergleich lesen Sie im Ratgeber „Günstige Entrümpelung in Hamburg“."},
    {"q": "Wie zuverlässig ist Hinnerk?", "a": "Das sagen am besten andere: Bei Google hat Hinnerk {{sterne}} von 5 Sternen aus {{anzahl}} Bewertungen (Stand Januar 2027). Bei jedem Auftrag gilt dasselbe: kostenlose Besichtigung, fester Preis vor Beginn, Räumung am vereinbarten Tag. Erreichbar sind wir rund um die Uhr, 7 Tage die Woche."},
    {"q": "Macht Hinnerk auch Abriss oder Entkernung?", "a": "Einbauküchen, Einbauschränke, Teppich und Tapeten bauen wir selbst aus. Für Gartenhaus, Garage, Wände oder eine ganze Entkernung arbeiten wir mit unserem Partner T&A Abriss, Rückbau & Entrümpelung aus Hamburg-Altona zusammen. So bekommen Sie Räumung und Abriss zusammen."},
    {"q": "Ist die Besichtigung kostenlos?", "a": "Ja, kostenlos und unverbindlich. Hinnerk sieht sich die Räume, die Treppen und den Weg zum Wagen an und nennt Ihnen danach einen festen Preis. Ob Sie den Auftrag geben, entscheiden Sie danach in Ruhe."},
    {"q": "Was ist im Festpreis enthalten?", "a": "Die Arbeit, der Transport und die getrennte Entsorgung der Sachen – auch Kellerabteil oder Bodenraum, wenn Sie uns vorher sagen, dass sie dazugehören. Was vereinbart ist, gilt, ohne Aufschläge vor Ort. Streichen und Reparaturen gehören nicht zur Räumung."},
    {"q": "Muss ich vorher aufräumen oder etwas vorsortieren?", "a": "Nein. Wichtig ist nur, dass klar ist, was bleiben soll – das besprechen wir bei der Besichtigung. Wichtige Papiere und Wertsachen nehmen Sie am besten vorher an sich."},
    {"q": "Muss ich bei der Räumung dabei sein?", "a": "Nein. Wichtig ist, dass vorher klar ist, was bleiben soll. Den Schlüssel können Sie uns übergeben."},
    {"q": "Wohin kommen die Sachen?", "a": "Sperrmüll, Holz, Metall, Elektrogeräte und andere Abfälle bringen wir getrennt zur Entsorgung, zum Beispiel zu den Recyclinghöfen der Stadtreinigung Hamburg."},
    {"q": "In welchen Stadtteilen ist Hinnerk unterwegs?", "a": "In allen 99 bewohnten Hamburger Stadtteilen. Jeder hat eine eigene Seite mit Infos vor Ort und einem Recyclinghof in der Nähe."},
    {"q": "Haushaltsauflösung oder Wohnungsauflösung – was ist der Unterschied?", "a": "Bei einer Haushaltsauflösung wird ein ganzer Hausstand aufgelöst, oft nach einem Todesfall. Bei einer Wohnungsauflösung geht es darum, die Räume leer zu bekommen, zum Beispiel für die Übergabe."},
    {"q": "Wie schnell ist alles leer?", "a": "Ein Keller oder eine kleine Wohnung ist oft an einem Tag geräumt, ein ganzes Haus kann mehrere Tage dauern. Es kommt auf die Menge, das Stockwerk und den Weg zum Wagen an. Den Zeitbedarf erfahren Sie bei der Besichtigung, den Räumungstag legen wir passend zu Ihrer Übergabe fest."},
    {"q": "Holen Sie auch nur ein paar Möbel oder etwas Sperrmüll ab?", "a": "Ja. Die Sperrmüll-Abholung kostet ab 129 € für bis zu 2 m³, jeder weitere Kubikmeter 39 €. Schicken Sie am besten ein Foto mit, dann sagen wir Ihnen, was es bei Ihnen kostet. Mehr dazu auf der Seite Sperrmüll abholen."},
    {"q": "Brauche ich eine Halteverbotszone?", "a": "Ob vor dem Haus genug Platz für den Wagen ist, sehen wir bei der Besichtigung. Ist eine Halteverbotszone nötig, stellen Sie den Antrag selbst über den Hamburg-Service – laut Stadt spätestens 14 Tage vor dem Termin."},
    {"q": "Woran erkenne ich eine seriöse Entrümpelungsfirma?", "a": "An einem vollständigen Impressum, einer Besichtigung vor dem Preis und einem festen Gesamtpreis. Vorsicht bei niedrigen Kubikmeterpreisen am Telefon und bei plötzlichen Aufschlägen vor Ort. Mehr im Ratgeber „Gute Entrümpelungsfirma finden“."},
    {"q": "Kann ich die Entrümpelung von der Steuer absetzen?", "a": "Teilweise. Die Arbeitskosten einer Entrümpelung im eigenen Haushalt können als haushaltsnahe Dienstleistung nach § 35a EStG zählen: Die Einkommensteuer sinkt um 20 % dieser Kosten, höchstens um 4.000 € im Jahr. Dafür brauchen Sie eine Rechnung und müssen überweisen – Barzahlung zählt nicht. Mehr dazu im Ratgeber „Entrümpelung steuerlich absetzen“."},
    {"q": "Was passiert mit gut erhaltenen Möbeln?", "a": "Was noch Wert hat, rechnen wir an – das senkt Ihren Festpreis. Was angerechnet wird, besprechen wir bei der Besichtigung. Sie können gut Erhaltenes auch vorher verschenken oder spenden, Anlaufstellen stehen im Ratgeber „Möbel spenden in Hamburg“. Was danach übrig bleibt, nehmen wir mit und entsorgen es getrennt."},
    {"q": "Sind Sie versichert?", "a": "Ja, Hinnerk ist vollversichert mit einer Betriebshaftpflicht. Geht beim Räumen doch einmal etwas zu Bruch, etwa im Treppenhaus, ist das abgedeckt."},
    {"q": "Wie schnell melden Sie sich?", "a": "Meist in unter 2 Stunden – rund um die Uhr, auch am Wochenende und an Feiertagen. Am schnellsten geht es per Telefon oder WhatsApp."},
    {"q": "Räumen Sie auch am Wochenende?", "a": "Ja, Termine sind auch am Wochenende möglich – ohne Aufpreis."},
    {"q": "Was passiert mit Dokumenten und Fotos?", "a": "Wichtige Papiere nehmen Sie am besten vorher an sich. Was wir beim Räumen finden und wichtig aussieht, legen wir für Sie zur Seite."},
]


def weitere_fragen(ausser=None, titel="Weitere Fragen"):
    if NACHT_UNTER:
        return nacht_mehr_antworten(ausser, titel)
    k = "".join(f'<li><a href="{r["slug"]}.html"><span>{E(r["frage"])}</span>{PFEIL}</a></li>' for r in RAT if r["slug"] != ausser)
    return f"""<section class="abschnitt" aria-labelledby="wf-h">
<div class="weitere"><div><p class="eyebrow">Ratgeber</p><h2 id="wf-h" data-auf>{E(titel)}</h2></div><ul class="frageliste" data-auf>{k}</ul></div>
</section>
"""


def kontakt_karte(frage):
    tel = (f'<a class="kontakt-zeile" href="tel:{F["telefon_link"]}">{icon("telefon", 24)}<span><b>Telefon</b>{E(F["telefon"])}</span></a>' if F["telefon"] else "")
    return f"""<section class="abschnitt" aria-labelledby="kk-h">
<div class="kontakt-karte">
<div><span class="kreisicon">{mascot(64)}</span><h2 id="kk-h">Fragen Sie Hinnerk direkt</h2>
<p>Sie möchten wissen, was es bei Ihnen kostet? Schreiben Sie uns kurz, was geräumt werden soll. Die Besichtigung ist kostenlos, danach bekommen Sie einen festen Preis.</p></div>
<div class="kontakt-wege">
{tel}{(f'<a class="kontakt-zeile" href="{wa_link()}" target="_blank" rel="noopener">' + icon("chat", 24) + '<span><b>WhatsApp</b>Fotos schicken</span></a>') if F.get("whatsapp") else ""}
<a class="kontakt-zeile" href="{mailto('Frage: ' + frage, ANFRAGE_TEXT)}">{icon("post", 24)}<span><b>E-Mail</b>{F['email']}</span></a>
<a class="kontakt-zeile" href="#anfrage">{icon("kalender", 24)}<span><b>Besichtigung anfragen</b>Formular ausfüllen</span></a>
<div class="kontakt-zeile">{icon("pin", 24)}<span><b>Hinnerk – Entrümpelung Hamburg</b>{E(F['strasse'])}, {F['plz']} {E(F['ort'])}</span></div>
</div>
</div>
</section>
"""


def ratgeberseite(r):
    k, ld = krumen([("Startseite", "./"), (r["kurz_titel"], None)])
    text_kurz = r["kurz"]
    schema = [ld, {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": r["frage"],
              "acceptedAnswer": {"@type": "Answer", "text": text_kurz}}]},
              {"@type": "Article", "headline": r["frage"], "inLanguage": "de", "dateModified": stand("ratgeber:" + r["slug"], json.dumps(r, sort_keys=True, ensure_ascii=False)),
               "author": {"@type": "Person", "name": F["inhaber"], "jobTitle": "Inhaber", "worksFor": {"@id": BASE + "#firma"}, "url": BASE + "ueber-hinnerk.html"},
               "publisher": {"@id": BASE + "#firma"}, "image": BASE + "img/" + FOTOS[r["foto"]]["datei"]}]
    page = head(r["title"], r["description"], r["slug"] + ".html", schema, preload=r["foto"]) + bar()
    page += held(E(r["frage"]), "Die kurze Antwort, Hamburger Fakten und wie Sie bei Hinnerk zu einem festen Preis kommen.",
                 "Kostenlos besichtigen lassen", "#anfrage", r["foto"], eyebrow="Ratgeber", klein=True)
    secs = "".join(f'<h2>{E(a["h2"])}</h2>{a["html"]}' for a in r["abschnitte"])
    quellen = ("<details class=\"quellen\"><summary>Quellen</summary><ul>" + "".join(f'<li><a href="{E(q["url"])}" rel="nofollow noopener">{E(q["titel"])}</a></li>' for q in r["quellen"]) + "</ul></details>") if r["quellen"] else ""
    page += f"""<section class="abschnitt" aria-label="Antwort">
<div class="lesen"><article class="text">{k}
<p class="autor">Von <a href="ueber-hinnerk.html">{E(F['inhaber'])}</a>, Inhaber von Hinnerk · Stand {date.today().strftime('%m/%Y')}</p>
<div class="antwort"><p class="eyebrow">Kurz gesagt</p><p>{E(text_kurz)}</p><p class="antwort-cta"><a href="#anfrage">Kostenlose Besichtigung anfragen</a>{(' · ' + tel_link()) if F['telefon'] else ''} · <a href="mailto:{F['email']}">{F['email']}</a></p></div>
{secs}
<p class="hinweis-start">Sie möchten das nicht selbst erledigen? Hinnerk übernimmt die <a href="./">Entrümpelung in Hamburg</a>: kostenlose Besichtigung, danach ein fester Preis.</p>
<p class="stand">Stand: {date.today().strftime('%m/%Y')}</p>
{quellen}
</article>{seitenkasten('Kostenlose Besichtigung', 'Besichtigung anfragen', 190 if 'kost' in r['slug'] else None)}</div>
</section>
"""
    page += kontakt_karte(r["frage"])
    page += leistungs_reihe("Passende Leistungen")
    page += weitere_fragen(ausser=r["slug"])
    page += anfrage("Ratgeber: " + r["frage"])
    page += fuss()
    write(r["slug"] + ".html", page)


def ueber_uns():
    k, ld = krumen([("Startseite", "./"), ("Über Hinnerk", None)])
    t = f"Über Hinnerk – Entrümpelung aus Hamburg-{F['stadtteil']} | Hinnerk"
    d = f"Wer hinter Hinnerk steht: ein Entrümpelungsbetrieb aus Hamburg-{F['stadtteil']}. Unsere Grundsätze: kostenlose Besichtigung, fester Preis, getrennte Entsorgung, Diskretion."
    schema = [ld, {"@type": "AboutPage", "url": BASE + "ueber-hinnerk.html", "name": t, "about": {"@id": BASE + "#firma"}}]
    page = head(t, d, "ueber-hinnerk.html", schema, preload="hero") + bar()
    page += held("Moin, wir sind Hinnerk.", f"Ein Entrümpelungsbetrieb aus Hamburg-{F['stadtteil']} – für ganz Hamburg.", "Kostenlos besichtigen lassen", "#anfrage", "hero", eyebrow="Über uns", klein=True)
    page += f"""<section class="abschnitt" aria-label="Über Hinnerk">
<div class="lesen"><div class="text">{k}
<h2>Wer hinter Hinnerk steht</h2>
<p>Hinnerk ist ein Entrümpelungsbetrieb aus Hamburg. Inhaber ist {E(F['inhaber'])}, unsere Anschrift ist {E(F['strasse'])}, {F['plz']} {E(F['ort'])}-{E(F['stadtteil'])}. Von hier aus räumen wir in allen sieben Bezirken und allen 99 Hamburger Stadtteilen.</p>
<h2>Warum „Hinnerk“?</h2>
<p>Hinnerk ist Plattdeutsch für Heinrich – ein alter norddeutscher Name, so hamburgisch wie Speicher und Fleet. Der freundliche Kerl mit der Schiffermütze in unserem Logo ist unser Maskottchen.</p>
<h2>Woran wir uns halten</h2>
<ul>
<li><b>Erst ansehen:</b> Jede Räumung beginnt mit einer kostenlosen Besichtigung.</li>
<li><b>Fester Preis:</b> Sie kennen den Preis, bevor wir anfangen. Was vereinbart ist, gilt.</li>
<li><b>Getrennt entsorgt:</b> Sperrmüll, Holz, Metall und Elektrogeräte gehen getrennt zu den Recyclinghöfen.</li>
<li><b>Diskret und ohne Vorwürfe:</b> Ob Todesfall, Pflegeheim oder Messie-Wohnung – wir reden nicht darüber und urteilen nicht.</li>
<li><b>Sorgfältig:</b> Papiere, Fotos und Dinge, die wichtig aussehen, legen wir für Sie zur Seite.</li>
</ul>
<h2>Was wir machen</h2>
<ul class="chips">{''.join(f'<li><a href="{l["slug"]}.html">{E(l["name"])}</a></li>' for l in LEIST)}</ul>
<h2>Fragen?</h2>
<p>Viele Antworten finden Sie in unserem <a href="ratgeber.html">Ratgeber</a>. Oder schreiben Sie uns direkt: <a href="kontakt.html">Kontakt</a>.</p>
</div>{seitenkasten('Kostenlose Besichtigung', 'Besichtigung anfragen')}</div>
</section>
"""
    page += vorteile() + anfrage("Über Hinnerk") + fuss()
    write("ueber-hinnerk.html", page)


# Google-Empfehlung „Karte hinzufügen“ (21.12.2026): Karte erst nach Klick laden (keine Daten an Google ohne Zustimmung)
MAPS_CID = "8240566291243505272"


def karte_box():
    adr = f"{F['strasse']}, {F['plz']} {F['ort']}"
    q = quote(f"Hinnerk Entrümpelung, {adr}")
    embed = f"https://www.google.com/maps?q={q}&amp;output=embed"
    return f"""<section class="abschnitt" aria-labelledby="karte-h" style="padding-top:24px">
<div class="karte-box">
<div><p class="eyebrow">Standort</p><h2 id="karte-h">So finden Sie Hinnerk</h2>
<p>Hinnerk Entrümpelung, {E(adr)} (Barmbek-Süd). Wir kommen zu Ihnen – in ganz Hamburg und rund um die Uhr erreichbar.</p>
<p class="karte-links"><a class="knopf knopf-gelb" href="https://maps.google.com/?cid={MAPS_CID}" target="_blank" rel="noopener">{icon("pin", 22)}<span>Bei Google Maps öffnen</span></a>
<a class="knopf knopf-weiss" href="https://www.google.com/maps/dir/?api=1&amp;destination={q}" target="_blank" rel="noopener">Route planen</a></p></div>
<div class="karte-rahmen" id="karte"><div class="karte-platz"><p>Die Karte wird erst geladen, wenn Sie klicken. Dabei werden Daten an Google übertragen (<a href="datenschutz.html#karte">Datenschutz</a>).</p>
<button type="button" class="knopf knopf-gelb" onclick="var r=document.getElementById('karte');r.innerHTML='&lt;iframe src=&quot;{embed}&quot; title=&quot;Karte: Hinnerk Entrümpelung&quot; loading=&quot;lazy&quot; referrerpolicy=&quot;no-referrer-when-downgrade&quot; allowfullscreen&gt;&lt;/iframe&gt;';">Karte laden</button></div></div>
</div>
</section>
"""


def kontakt():
    k, ld = krumen([("Startseite", "./"), ("Kontakt", None)])
    t = "Kontakt – Entrümpelung Hamburg anfragen | Hinnerk"
    d = "Entrümpelung in Hamburg anfragen: Schreiben Sie Hinnerk per E-Mail oder über das Formular. Kostenlose Besichtigung, danach ein fester Preis."
    schema = [ld, {"@type": "ContactPage", "url": BASE + "kontakt.html", "name": t, "about": {"@id": BASE + "#firma"}}]
    page = head(t, d, "kontakt.html", schema, preload="wohnung") + bar()
    page += held("Kontakt", "Schreiben Sie kurz, was geräumt werden soll. Hinnerk meldet sich, besichtigt kostenlos und nennt einen festen Preis.", "Zum Formular", "#anfrage", "wohnung", eyebrow="Hinnerk anfragen", klein=True)
    page += f'<section class="abschnitt" aria-label="Kontaktwege">{k}</section>'
    page += kontakt_karte("Kontakt").replace('<section class="abschnitt"', '<section class="abschnitt" style="padding-top:24px"', 1)
    page += karte_box()
    page += f"""<section class="abschnitt" aria-label="Gut zu wissen">
<div class="lesen"><div class="text">
<h2>Was in Ihre Anfrage gehört</h2>
<ul><li>Was geräumt werden soll: Wohnung, Haus, Keller, Dachboden, Büro …</li><li>Stadtteil und Stockwerk, gibt es einen Aufzug?</li><li>Ihr Wunschtermin oder der Übergabetermin</li><li>Wie wir Sie erreichen</li></ul>
<p>Ein paar Fotos helfen, sind aber kein Muss. Die Besichtigung vor Ort ist kostenlos und unverbindlich.</p>
<h2>Einsatzgebiet</h2>
<p>Ganz Hamburg: alle sieben Bezirke und <a href="einsatzgebiet.html">alle 99 Stadtteile</a>.</p>
</div></div>
</section>
"""
    page += anfrage("Kontakt") + fuss()
    write("kontakt.html", page)


# ---------------------------------------------------------------- 24/7-Notdienst
# Entwurf 20.12.2026 (Talal: „Ich brauche eine Seite für Notfalltermine 24/7 … ein Symbol auf der Startseite,
# wenn man drauf drückt, kommt man auf die Seite, wo man uns kontaktieren kann“). Live erst nach Talals Ja.
NOTFALL_SLUG = "notfall-entruempelung-hamburg"


def notdienst_badge():
    return (f'<a class="nd-badge" href="{NOTFALL_SLUG}.html" aria-label="24/7 Notdienst: Notfall-Termine rund um die Uhr">'
            '<span class="nd-247">24/7</span><span class="nd-wort">Notdienst</span></a>')


NOTFALL_FAELLE = [("schluessel", "Übergabe steht kurz bevor", "Die Wohnung muss in wenigen Tagen leer sein, und es steht noch alles drin."),
                  ("kalender", "Eine Frist läuft ab", "Kündigung, Räumungsfrist oder fester Termin mit dem Vermieter."),
                  ("haus", "Wasser- oder Brandschaden", "Kaputte Möbel und Sachen müssen schnell raus, damit getrocknet und saniert werden kann."),
                  ("koffer", "Todesfall in der Familie", "Die Wohnung soll bis zum Monatsende geräumt sein. Wir übernehmen das mit Ruhe."),
                  ("besen", "Messie-Wohnung", "Der Vermieter drängt. Wir räumen diskret und zügig."),
                  ("akten", "Büro oder Laden", "Der Mietvertrag endet, die Fläche muss sofort frei sein.")]
NOTFALL_SCHRITTE = [("telefon", "Anrufen oder schreiben", "Rund um die Uhr, auch nachts, am Wochenende und an Feiertagen."),
                    ("chat", "Fotos schicken", "Ein paar Handyfotos reichen für eine erste Einschätzung."),
                    ("euro", "Festen Preis bekommen", "Nach Fotos oder kurzer Besichtigung nennen wir einen festen Preis."),
                    ("lkw", "Wir räumen", "So schnell es geht, bis alles besenrein ist.")]
NOTFALL_FAQ = [
    {"q": "Sind Sie wirklich rund um die Uhr erreichbar?", "a": "Ja. Für Notfälle erreichen Sie Hinnerk 24 Stunden am Tag, 7 Tage die Woche – auch am Wochenende und an Feiertagen. Am schnellsten per Anruf oder WhatsApp."},
    {"q": "Wie schnell können Sie kommen?", "a": "Das hängt von der Größe und der Uhrzeit ab. Wir sagen es Ihnen direkt am Telefon, ehrlich und verbindlich."},
    {"q": "Kostet ein Notfall-Einsatz mehr?", "a": "Sie bekommen vor Beginn einen festen Preis. Ob ein Zuschlag für Nacht oder Feiertag dazukommt, sagen wir Ihnen vorher – ohne Überraschungen."},
    {"q": "Was sollte ich vorbereiten?", "a": "Nichts Besonderes. Hilfreich sind ein paar Fotos, die Adresse mit Stockwerk und der Termin, bis wann alles leer sein muss."},
    {"q": "Gilt der Notdienst in ganz Hamburg?", "a": "Ja, in allen 99 Hamburger Stadtteilen und allen sieben Bezirken."},
]


def notfall():
    k, ld = krumen([("Startseite", "./"), ("24/7 Notdienst", None)])
    t = "Notfall-Entrümpelung Hamburg 24/7 – rund um die Uhr | Hinnerk"
    d = "Entrümpelung im Notfall: Übergabe steht an, Frist läuft ab, Wasserschaden? Hinnerk ist rund um die Uhr erreichbar, 7 Tage die Woche, in ganz Hamburg."
    schema = [ld, faq_schema(NOTFALL_FAQ), {"@type": "Service", "name": "Notfall-Entrümpelung Hamburg (24/7)", "serviceType": "Entrümpelung im Notfall",
              "url": BASE + NOTFALL_SLUG + ".html", "provider": {"@id": BASE + "#firma"}, "areaServed": {"@type": "City", "name": "Hamburg"}}]
    page = head(t, d, NOTFALL_SLUG + ".html", schema, preload="transporter") + bar()
    tel = f"tel:{F['telefon_link']}"
    page += held("Notfall-Entrümpelung – rund um die Uhr", "Übergabe steht an, Frist läuft ab, Wasserschaden? Rufen Sie Hinnerk an – Tag und Nacht, auch am Wochenende und an Feiertagen.",
                 f"Jetzt anrufen: {F['telefon']}", tel, "transporter", eyebrow="24/7 Notdienst", klein=True).replace(
        '<div class="held-karte">', '<div class="held-karte"><span class="nd-badge" aria-hidden="true"><span class="nd-247">24/7</span><span class="nd-wort">Notdienst</span></span>', 1).replace(
        'class="knopf knopf-weiss"', 'class="knopf knopf-rot"', 1)
    page += f'<section class="abschnitt" aria-label="Pfad">{k}</section>'
    wa = (f'<a class="knopf knopf-wa" href="{wa_link("Hallo Hinnerk, ich habe einen Notfall. Ort und bis wann: ")}" target="_blank" rel="noopener">{icon("chat", 22)}<span>Fotos per WhatsApp</span></a>'
          if F.get("whatsapp") else "")
    page += f"""<section class="abschnitt" aria-labelledby="nr-h" style="padding-top:28px">
<div class="notruf">
<div><p class="nd-marke"><span class="nd-247">24/7</span><span class="nd-wort">Notdienst</span></p><h2 id="nr-h">Notfall? Melden Sie sich sofort.</h2>
<p>Rufen Sie an oder schicken Sie Fotos per WhatsApp. Wir sagen Ihnen schnell, wann wir kommen können und was es kostet.</p></div>
<div class="notruf-wege"><a class="knopf knopf-weiss" href="{tel}">{icon("telefon", 22)}<span>Anrufen: {E(F['telefon'])}</span></a>{wa}<a class="knopf knopf-rand" href="#anfrage">{icon("post", 22)}<span>Formular ausfüllen</span></a></div>
</div>
</section>
"""
    faelle = "".join(f'<li data-auf style="--d:{i * 60}ms"><span class="kreisicon klein">{icon(ic, 30)}</span><h3>{E(n)}</h3><p>{E(x)}</p></li>' for i, (ic, n, x) in enumerate(NOTFALL_FAELLE))
    page += f"""<section class="abschnitt" aria-labelledby="nf-h">
<p class="eyebrow" style="color:var(--rot)">Wann wir sofort helfen</p><h2 id="nf-h" data-auf>Typische Notfälle</h2>
<ul class="nd-faelle">{faelle}</ul>
</section>
"""
    schritte = "".join(f'<li data-auf style="--d:{i * 60}ms"><span class="nr">{i + 1}</span><span class="kreisicon klein">{icon(ic, 30)}</span><h3>{E(n)}</h3><p>{E(x)}</p></li>' for i, (ic, n, x) in enumerate(NOTFALL_SCHRITTE))
    page += f"""<section class="abschnitt" aria-labelledby="ns-h">
<div class="ablauf-kopf"><div><p class="eyebrow">So läuft’s</p><h2 id="ns-h" data-auf>Vom Anruf bis zur leeren Wohnung</h2></div><p data-auf>Auch im Notfall gilt: Sie kennen den Preis, bevor jemand eine Kiste anfasst.</p></div>
<ol class="schritte nd-schritte" tabindex="0" aria-label="Ablauf im Notfall">{schritte}</ol>
</section>
"""
    page += fragen("Fragen zum Notdienst", NOTFALL_FAQ, n=len(NOTFALL_FAQ))
    an = anfrage("Notdienst")
    if F.get("erreichbar"):
        an = an.replace(" · erreichbar " + E(F["erreichbar"]["text"]), " · im Notfall rund um die Uhr erreichbar", 1)
    page += an + fuss()
    write(NOTFALL_SLUG + ".html", page)


# Richtpreise (Talal 28.10.2026: „Mach, was du denkst“ – Vorschlag am Hamburger Markt, von Talal freizugeben).
PREISE = [("Keller, Dachboden oder Garage", "bis ca. 10 m²", 190),
          ("1-Zimmer-Wohnung", "ca. 30–40 m²", 300),
          ("2-Zimmer-Wohnung", "ca. 45–60 m²", 450),
          ("3-Zimmer-Wohnung", "ca. 65–80 m²", 650),
          ("4-Zimmer-Wohnung", "ca. 85–100 m²", 850),
          ("Haus", "ab ca. 100 m²", 1000),
          ("Messie-Wohnung", "je nach Füllgrad", 790),
          ("Sperrmüll-Abholung", "bis 2 m³, jeder weitere m³ 39 €", 129)]
# Platzhalter in Ratgebern und Fragen: {{keller}}, {{z1}}–{{z4}}, {{haus}}, {{messie}}, {{sperrmuell}} = Ab-Preis aus PREISE,
# {{PREISTABELLE}} = ganze Liste, {{sterne}}/{{anzahl}}/{{profil}} = Google aus site.json, {{stadtteil}} = Anschrift.
# So steht jeder Preis nur einmal im Code; ändert sich PREISE, ändern sich diese Texte mit.
PLATZHALTER = dict(zip(("keller", "z1", "z2", "z3", "z4", "haus", "messie", "sperrmuell"),
                       (f"{p:,} €".replace(",", ".") for _, _, p in PREISE)))
PLATZHALTER["PREISTABELLE"] = ('<div class="tabelle preis-tabelle"><table><thead><tr><th scope="col">Was</th><th scope="col">Preis</th></tr></thead><tbody>'
    + "".join(f'<tr><th scope="row">{E(n)}<span class="klein-zeile">{E(z)}</span></th><td>ab {f"{p:,}".replace(",", ".")} €</td></tr>' for n, z, p in PREISE)
    + '</tbody></table></div>')
PLATZHALTER.update(stadtteil=F["stadtteil"], **({"sterne": GOOGLE["sterne"], "anzahl": str(GOOGLE["anzahl"]), "profil": E(GOOGLE["profil"])} if GOOGLE else {}))


def einsetzen(x):
    if isinstance(x, str):
        return re.sub(r"\{\{(\w+)\}\}", lambda m: PLATZHALTER[m[1]], x)
    if isinstance(x, list):
        return [einsetzen(y) for y in x]
    if isinstance(x, dict):
        return {k: einsetzen(v) for k, v in x.items()}
    return x


RAT = einsetzen(RAT)
START_FAQ = einsetzen(START_FAQ)
# Rechner: € pro m² Wohnfläche je Füllgrad, Aufschlag je Etage ohne Aufzug, Mindestpreis
RECHNER = {"fuell": [("Wenig drin", 8), ("Normal möbliert", 11), ("Sehr voll", 16), ("Messie-Wohnung", 23)],
           "etage_prozent": 5, "etage_max": 5, "extra_raum": 60, "minimum": 190, "spanne": 0.2}

PREIS_FAQ = [
    {"q": "Ist der Preis aus dem Rechner verbindlich?", "a": "Nein. Der Rechner zeigt einen Richtwert. Verbindlich ist der Festpreis, den Sie nach der kostenlosen Besichtigung bekommen. Er ändert sich danach nicht."},
    {"q": "Was ist im Festpreis enthalten?", "a": "Die Arbeit, der Transport und die Entsorgung der Sachen. Was vereinbart ist, gilt – ohne Aufschläge vor Ort."},
    {"q": "Warum gibt es keinen festen Preis am Telefon?", "a": "Weil niemand am Telefon sieht, wie viel in einer Wohnung steht. Ein niedriger Telefonpreis, der vor Ort steigt, ist ein typisches Warnzeichen. Deshalb sehen wir erst hin und nennen dann den Preis."},
    {"q": "Was macht eine Entrümpelung teurer oder günstiger?", "a": "Vor allem die Menge, das Stockwerk ohne Aufzug, lange Wege zum Wagen und Dinge, die getrennt entsorgt werden müssen, zum Beispiel Farben oder Elektrogeräte."},
    {"q": "Kann ich die Kosten von der Steuer absetzen?", "a": "Die Arbeitskosten oft ja, als haushaltsnahe Dienstleistung – wenn es Ihr eigener Haushalt ist und Sie überweisen. Auf Wunsch stehen die Arbeitskosten getrennt auf der Rechnung."},
]


def preise():
    k, ld = krumen([("Startseite", "./"), ("Preise", None)])
    t = f"Entrümpelung Hamburg Preise ✓ ab {PREISE[0][2]} € ✓ Kostenrechner | Hinnerk"
    d = f"Was kostet eine Entrümpelung in Hamburg? Richtpreise ab {PREISE[0][2]} €, Kostenrechner nach Wohnfläche und danach ein fester Preis nach kostenloser Besichtigung."
    schema = [ld, faq_schema(PREIS_FAQ), {"@type": "WebPage", "url": BASE + "preise.html", "name": t, "about": {"@id": BASE + "#firma"}}]
    page = head(t, d, "preise.html", schema, preload="kartons") + bar()
    page += held("Preise", "Richtwerte zur Orientierung. Den festen Preis bekommen Sie nach der kostenlosen Besichtigung.", "Preis berechnen", "#rechner", "kartons", eyebrow="Entrümpelung Hamburg", klein=True)
    zeilen = "".join(f'<tr><th scope="row">{E(n)}<span class="klein-zeile">{E(z)}</span></th><td>ab {f"{p:,}".replace(",", ".")} €</td></tr>' for n, z, p in PREISE)
    fuell = "".join(f'<label class="fuell-wahl"><input type="radio" name="fuell" value="{w}"{" checked" if i == 1 else ""}><span>{E(n)}</span></label>' for i, (n, w) in enumerate(RECHNER["fuell"]))
    etagen = "".join(f'<option value="{i}">{"Erdgeschoss oder Aufzug" if i == 0 else f"{i}. Stock ohne Aufzug" if i < RECHNER["etage_max"] else f"{i}. Stock oder höher, ohne Aufzug"}</option>' for i in range(RECHNER["etage_max"] + 1))
    page += f"""<section class="abschnitt" aria-label="Richtpreise">
<div class="lesen"><div class="text">{k}
<h2>Richtpreise für Hamburg</h2>
<p>Alle Preise inklusive Arbeit, Transport und Entsorgung. Es sind Ab-Preise: Was es bei Ihnen genau kostet, hängt vor allem von der Menge ab. Nach der kostenlosen Besichtigung nennen wir einen festen Preis.</p>
<div class="tabelle preis-tabelle"><table><thead><tr><th scope="col">Was</th><th scope="col">Preis</th></tr></thead><tbody>{zeilen}</tbody></table></div>
<p class="klein">Stand {date.today().strftime('%m/%Y')}. Alle Preise inklusive Umsatzsteuer.</p>
</div>{seitenkasten('Fester Preis statt Schätzung', 'Besichtigung anfragen')}</div>
</section>
<section class="abschnitt" id="rechner" aria-labelledby="rechner-h">
<div class="rechner" data-rechner='{json.dumps(RECHNER, ensure_ascii=False)}' data-mail="{F['email']}">
<div><span class="kreisicon">{mascot(64)}</span><h2 id="rechner-h">Kostenrechner</h2><p>Grobe Schätzung für eine Wohnung oder ein Haus. Für Keller, Dachboden und Sperrmüll gelten die Preise oben.</p></div>
<form class="rechner-form" onsubmit="return false">
<label>Wohnfläche in m²<input name="qm" type="number" inputmode="numeric" min="10" max="400" value="55"></label>
<fieldset><legend>Wie voll ist es?</legend><div class="wahlen">{fuell}</div></fieldset>
<label>Stockwerk<select name="etage">{etagen}</select></label>
<label class="haken-zeile"><input type="checkbox" name="extra"> Keller oder Dachboden kommt dazu</label>
<output class="rechner-ergebnis" aria-live="polite"></output>
<a class="knopf breit rechner-knopf" href="#anfrage">Festpreis anfragen</a>
<p class="klein">Richtwert, kein Angebot. Verbindlich ist nur der Festpreis nach der Besichtigung.</p>
</form>
</div>
</section>
"""
    page += fragen("Fragen zu den Preisen", PREIS_FAQ)
    page += f"""<section class="abschnitt" aria-label="Mehr lesen"><div class="lesen"><div class="text">
<h2>Mehr zum Thema</h2>
<ul><li><a href="was-kostet-eine-entruempelung-in-hamburg.html">Was kostet eine Entrümpelung in Hamburg?</a></li>
<li><a href="serioese-entruempelungsfirma-erkennen.html">Gute Entrümpelungsfirma in Hamburg finden</a></li>
<li><a href="guenstige-entruempelung-hamburg.html">Günstige Entrümpelung: Preise im Vergleich</a></li>
<li><a href="entruempelung-steuerlich-absetzen.html">Entrümpelung von der Steuer absetzen</a></li></ul>
</div></div></section>
"""
    page += anfrage("Preise") + fuss()
    write("preise.html", page)


def ratgeber_uebersicht():
    k, ld = krumen([("Startseite", "./"), ("Ratgeber", None)])
    t = "Ratgeber Entrümpelung Hamburg: Antworten auf häufige Fragen | Hinnerk"
    d = "Kosten, Fristen, besenreine Übergabe, Todesfall, Pflegeheim: Antworten auf die häufigsten Fragen rund um Entrümpelung und Haushaltsauflösung in Hamburg."
    schema = [ld, {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": BASE + r["slug"] + ".html", "name": r["frage"]} for i, r in enumerate(RAT)]}]
    page = head(t, d, "ratgeber.html", schema, preload="kartons") + bar()
    page += held("Fragen rund ums Entrümpeln", "Kurze, ehrliche Antworten – mit Hamburger Fakten. Und wenn Sie es genau wissen wollen: Hinnerk besichtigt kostenlos.",
                 "Kostenlos besichtigen lassen", "#anfrage", "kartons", eyebrow="Ratgeber", klein=True)
    karten = "".join(f'<li><a class="rat-karte" href="{r["slug"]}.html">{foto(r["foto"])}<span><b>{E(r["frage"])}</b><span>{E(r["kurz"][:150].rsplit(" ", 1)[0])} …</span><em>Antwort lesen {PFEIL}</em></span></a></li>' for r in RAT)
    page += f"""<section class="abschnitt" aria-label="Alle Fragen">{k}<ul class="rat-raster">{karten}</ul></section>
"""
    page += anfrage("Ratgeber") + fuss()
    write("ratgeber.html", page)


def llms_txt():
    zeilen = [f"# {F['name']}", "",
              f"> Entrümpelung, Haushaltsauflösung und Wohnungsauflösung in allen 99 Hamburger Stadtteilen. Erst kostenlose Besichtigung, dann ein fester Preis. Entsorgung getrennt über die Recyclinghöfe der Stadtreinigung Hamburg.", "",
              f"Inhaber: {F['inhaber']}. Anschrift: {F['strasse']}, {F['plz']} {F['ort']} ({F['stadtteil']}). E-Mail: {F['email']}." + (f" Telefon: {F['telefon']}." if F['telefon'] else ""),
              "Einsatzgebiet: ganz Hamburg, alle 7 Bezirke (Hamburg-Mitte, Altona, Eimsbüttel, Hamburg-Nord, Wandsbek, Bergedorf, Harburg).",
              "Ablauf: Anfrage, kostenlose Besichtigung vor Ort, fester Preis vor Beginn, Räumung am vereinbarten Tag, getrennte Entsorgung."]
    if F.get("erreichbar"):
        zeilen.append(f"Erreichbar: {F['erreichbar']['text']}.")
    if GOOGLE and GOOGLE.get("anzahl"):
        zeilen.append(f"Google-Bewertung: {GOOGLE['sterne']} von 5 Sternen aus {GOOGLE['anzahl']} Bewertungen (Stand {date.today().strftime('%m/%Y')}), nachlesbar unter {GOOGLE['profil']}")
    zeilen += ["", "## Kurze Antworten", ""]
    zeilen += [f"- {f['q']} {f['a']}" for f in START_FAQ[:5]]
    zeilen += ["", "## Leistungen", ""]
    zeilen += [f"- [{l['name']}]({BASE}{l['slug']}.html): {l['kurz']}" for l in LEIST]
    zeilen += ["", "## Ratgeber", ""]
    zeilen += [f"- [{r['frage']}]({BASE}{r['slug']}.html): {r['kurz']}" for r in RAT]
    zeilen += ["", "## Preise (Richtwerte, Festpreis nach kostenloser Besichtigung)", ""]
    zeilen += [f"- {n} ({z}): ab {p} €" for n, z, p in PREISE]
    zeilen += [f"- [Preise und Kostenrechner]({BASE}preise.html)"]
    zeilen += ["", "## Über uns und Kontakt", "", f"- [Über Hinnerk]({BASE}ueber-hinnerk.html)", f"- [Kontakt]({BASE}kontakt.html)"]
    zeilen += ["", "## Stadtteile", "", f"- [Alle 99 Stadtteile mit Recyclinghof in der Nähe]({BASE}einsatzgebiet.html)"]
    if BZ and BEZIRKE_INDEXIEREN:
        zeilen += ["", "## Leistungen nach Bezirk", ""]
        for b in BEZIRKE:
            teile = [f"[{L_BY_SLUG[x['leistung']]['name']}]({BASE}{x['slug']}.html)" for x in BZ if x["bezirk"] == b]
            if teile:
                zeilen.append(f"- Bezirk {b}: " + ", ".join(teile))
    if UMLAND:
        zeilen += ["", "## Umland", ""] + [f"- [Entrümpelung {u['ort']}]({BASE}{u['slug']}.html)" for u in UMLAND]
    zeilen.append("")
    write("llms.txt", "\n".join(zeilen))


# ---------------------------------------------------------------- Startseite
def start_wissen():
    """Textabschnitt „Entrümpelung in Hamburg: das Wichtigste“ – unter den Fragen, im Aussehen der Fragen."""
    leist = ", ".join(f'<a href="{l["slug"]}.html">{E(l["name"])}</a>' for l in LEIST[:8])
    bez = ", ".join(f'<a href="einsatzgebiet.html#{slugify(b)}">{E(b)}</a>' for b in BEZIRKE)
    return f"""<section class="fragen wissen" id="wissen" aria-labelledby="wissen-h">
  <div class="wrap">
    <h2 id="wissen-h">Entrümpelung in Hamburg: das Wichtigste</h2>
    <p class="einl">Eine Entrümpelung heißt: Räume werden leer gemacht – vom einzelnen Keller bis zum ganzen Haus. Was bleiben soll, wird vorher abgesprochen. Alles andere wird getragen, verladen und getrennt entsorgt.</p>
    <div class="faq"><details><summary>Mehr anzeigen</summary><div class="wissen-text">
<h3>Was eine Entrümpelung in Hamburg besonders macht</h3>
<p>In vielen Hamburger Altbauten gibt es keinen Aufzug, dann wird alles durchs Treppenhaus getragen. In Vierteln wie Ottensen, Eimsbüttel oder St. Georg ist Parken schwierig, der Weg zum Wagen wird länger. Und entsorgt wird getrennt: Sperrmüll, Holz, Metall und Elektrogeräte gehen zum Beispiel zu den zwölf Recyclinghöfen der Stadtreinigung Hamburg.</p>
<h3>Entrümpelung, Haushaltsauflösung, Wohnungsauflösung</h3>
<p>Entrümpelung ist der Oberbegriff. Bei einer Haushaltsauflösung wird ein ganzer Hausstand aufgelöst, oft nach einem Todesfall oder vor dem Umzug ins Pflegeheim. Bei einer Wohnungsauflösung geht es darum, die Räume leer zu bekommen, etwa für die Übergabe. Mehr dazu im Ratgeber: <a href="unterschied-wohnungsaufloesung-haushaltsaufloesung.html">Wohnungs- oder Haushaltsauflösung?</a></p>
<h3>Was eine Entrümpelung kostet</h3>
<p>Der Preis hängt von der Menge, dem Stockwerk und dem Weg zum Wagen ab. Darum besichtigt Hinnerk kostenlos und nennt danach einen festen Preis. Für ein paar große Möbel ist oft die Sperrmüllabholung der Stadtreinigung günstiger – das sagen wir Ihnen ehrlich. Mehr dazu: <a href="was-kostet-eine-entruempelung-in-hamburg.html">Was kostet eine Entrümpelung in Hamburg?</a></p>
<h3>So läuft die Entrümpelung ab</h3>
<p>Anfrage, kostenlose Besichtigung, fester Preis, Räumung am vereinbarten Tag, getrennte Entsorgung. Papiere, Fotos und Dinge, die wichtig aussehen, legen wir für Sie zur Seite.</p>
<h3>Leistungen und Einsatzgebiet</h3>
<p>Hinnerk übernimmt {leist} und mehr. Wir entrümpeln in allen sieben Bezirken – {bez} – und in allen 99 Hamburger Stadtteilen.</p>
</div></details></div>
  </div>
</section>
"""


# ---------------------------------------------------------------- Startseite „Haus bei Nacht“
# Vorlage: Talals Artifact „Hinnerk, Haus bei Nacht“. Dateien liegen unverändert in assets/nacht/
# (e1.css, e1.js und haus/ nicht bearbeiten, eigene Änderungen nur in assets/nacht/hinnerk.css).
# Nummer, Adresse, Preise, Leistungen, Stadtteile, Fragen, Ratgeber und Bewertung kommen aus site.json und build.py.
NACHT = "assets/nacht/"
SVG_TEL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 3.5h3.6l1.9 4.8-2.4 1.6a12 12 0 0 0 6 6l1.6-2.4 4.8 1.9V19a1.6 1.6 0 0 1-1.7 1.6A16.2 16.2 0 0 1 3.400 5.200 1.600 1.600 0 0 1 5 3.500z"/></svg>'
SVG_WA = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.6c-5 0-9 3.500-9 7.900 0 2 .8 3.800 2.200 5.200L4 20.400l4.300-1.200c1.100.4 2.400.6 3.700.6 5 0 9-3.700 9-8.200S17 3.600 12 3.600z"/><path d="M8.300 11.500h.01M12 11.500h.01M15.700 11.500h.01"/></svg>'
SVG_MAIL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.500 5.500h17v13h-17z"/><path d="M4 6.500l8 6.500 8-6.500"/></svg>'
# Preisliste: Anzeigename und Zielseite je Zeile aus PREISE (Preis und Größe kommen aus PREISE)
NACHT_PREISZEILE = {"Keller, Dachboden oder Garage": ("Keller, Dachboden, Garage", "keller-entruempeln-hamburg.html", None),
                    "1-Zimmer-Wohnung": (None, "wohnungsaufloesung-hamburg.html", None),
                    "2-Zimmer-Wohnung": (None, "wohnungsaufloesung-hamburg.html", None),
                    "3-Zimmer-Wohnung": (None, "wohnungsaufloesung-hamburg.html", None),
                    "4-Zimmer-Wohnung": (None, "wohnungsaufloesung-hamburg.html", None),
                    "Haus": ("Ganzes Haus", "hausaufloesung-hamburg.html", None),
                    "Messie-Wohnung": (None, "messie-wohnung-raeumen-hamburg.html", None),
                    "Sperrmüll-Abholung": ("Sperrmüll abholen", "sperrmuell-abholen-hamburg.html", "direkt aus der Wohnung")}


def euro(v):
    return f"{v:,}".replace(",", ".") + " €"


def _pr(name):
    return {n: (g, v) for n, g, v in PREISE}[name]


def nacht_ruf(cls="ruf", tab=""):
    return f'<a class="{cls}" href="tel:{F["telefon_link"]}"{tab}>{SVG_TEL}<span><small>Jetzt anrufen</small><b>{F["telefon"]}</b></span></a>'


def nacht_karte(fuer, ort, titel, text, zeilen, preis_text, preis, gross=True):
    li = "".join(f'<li><span>{E(a)}</span><b>{E(b)}</b></li>' for a, b in zeilen)
    return (f'<article class="karte" data-fuer="{fuer}" inert><p class="k-ort">{ort}</p><h2>{titel}</h2><p class="k-text">{text}</p><ul>{li}</ul>'
            f'<p class="k-preis"><span>{preis_text}</span><b{" class=\"gross\"" if gross else ""}>{preis}</b></p></article>')


HAND_SVG = '<svg viewBox="0 0 24 24" fill="#fff" stroke="#14203a" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 11a2 2 0 1 1 4 0v3a8 8 0 0 1-8 8h-2c-2.8 0-4.5-.86-5.99-2.34l-3.6-3.6a2 2 0 0 1 2.83-2.82L7 15V4a2 2 0 0 1 4 0v5.5V9a2 2 0 0 1 4 0v1a2 2 0 0 1 4 0v1"/></svg>'


NACHT_SCHILDER = """  <div class="schilder" aria-hidden="true">
    <span class="schild" data-fuer="og2" data-p="2.9,3.0,1.2">Wohnzimmer</span><span class="schild" data-fuer="og2" data-p="7.4,2.8,1.2">Küche</span><span class="schild" data-fuer="og2" data-p="1.8,8.0,1.2">Schlafzimmer</span><span class="schild" data-fuer="og2" data-p="8.2,8.0,1.2">Flur</span>
    <span class="schild" data-fuer="og1" data-p="2.6,3.2,1.2">Säcke und Kartons</span><span class="schild" data-fuer="og1" data-p="7.4,2.6,1.4">Küche</span><span class="schild" data-fuer="og1" data-p="1.9,8.2,1.2">Schlafzimmer</span><span class="schild" data-fuer="og1" data-p="8.0,8.0,1.2">Flur</span>
    <span class="schild" data-fuer="laden" data-p="3.6,2.9,1.7">Verkaufsraum</span><span class="schild" data-fuer="laden" data-p="8.0,4.6,1.5">Theke</span><span class="schild" data-fuer="laden" data-p="1.8,8.7,1.4">Büro</span><span class="schild" data-fuer="laden" data-p="7.0,9.0,1.3">Lager</span>
    <span class="schild" data-fuer="keller" data-p="1.9,1.6,1.4">Fahrräder, Reifen</span><span class="schild" data-fuer="keller" data-p="8.4,1.8,1.6">Waschkeller</span><span class="schild" data-fuer="keller" data-p="2.1,7.6,1.4">Möbel, Bretter</span><span class="schild" data-fuer="keller" data-p="7.4,6.6,1.6">Kartons, Säcke</span>
    <span class="schild" data-fuer="dach" data-p="3.6,2.4,1.0">Teppiche, Kartons</span><span class="schild" data-fuer="dach" data-p="8.7,4.6,2.1">Alte Schränke</span><span class="schild" data-fuer="dach" data-p="3.4,6.6,1.3">Sofa, Matratze</span>
    <span class="schild" data-fuer="garage" data-p="18.7,3.9,1.6">Regale, Sofa, Kartons</span><span class="schild" data-fuer="garage" data-p="18.6,.2,1.1">Säcke, Fahrräder</span>
  </div>
"""


# ---------------------------------------------------------------- Unterseiten im Design der Startseite
# Seit 28.12.2026: Kopf mit dem Haus bei Nacht (passendes Stockwerk leuchtet), Schrift und Farben der Startseite,
# gelber Kontaktbereich, Handy-Leiste. Die bisherigen Inhalte stehen in <div class="alt"> und bekommen
# das alte CSS umgerechnet auf die neuen Farben (assets/nacht/alt.css, wird beim Bauen aus assets/site.css erzeugt).
NACHT_UNTER = True
NACHT_BLOECKE = {}
NACHT_ZU, NACHT_AUF = "</div>\n", '<div class="alt">\n'
SEITE = {"etage": None}
ETAGE_FUER = {"keller-entruempeln-hamburg": "keller", "dachboden-entruempeln-hamburg": "dach", "garage-entruempeln-hamburg": "garage",
              "messie-wohnung-raeumen-hamburg": "og1", "wohnungsaufloesung-hamburg": "og2", "haushaltsaufloesung-hamburg": "og2",
              "nachlassaufloesung-hamburg": "og2", "bueroaufloesung-hamburg": "laden", "firmenaufloesung-hamburg": "laden"}
ETAGE_NAME = {"keller": "Keller", "dach": "Dachboden", "garage": "Garage", "og1": "Messie-Wohnung", "og2": "Wohnung", "laden": "Laden und Büro"}


def _block(page, start, ende):
    i = page.index(start)
    return page[i:page.index(ende, i) + len(ende)]


def nacht_bloecke_aus(page):
    """Kopf, Preise, fünf Fenster, Bewertung, Kontakt und Handy-Leiste genau so wie auf der Startseite."""
    unter = lambda x: x.replace('href="#oben"', 'href="./"').replace('href="#leistungen"', 'href="./#leistungen"').replace('href="#preise"', 'href="preise.html"')
    return {"fest": unter(_block(page, '<div class="fest"', '</div></div>')),
            "kopf": unter(_block(page, '<header class="kopf">', '</header>')),
            "preise": _block(page, '<section class="preise"', '</section>'),
            "ablauf": _block(page, '<section class="ablauf"', '</section>'),
            "stimmen": _block(page, '<section class="stimmen">', '</section>') if '<section class="stimmen">' in page else "",
            "kontakt": _block(page, '<section class="kontakt"', '</section>'),
            "unten": _block(page, '<div class="unten-leiste">', '</div></div>')}


def nacht_held(h1, satz, knopf, href, eyebrow=None, klein=False):
    et = SEITE["etage"]
    SEITE["etage"] = None
    if href.startswith("tel:"):  # Anruf-Knopf steht schon daneben
        knopf, href = "Anfrage-Formular", "kontakt.html#anfrage"
    vor = f'<p class="vor-p">{E(eyebrow)}</p>' if eyebrow else ""
    wa = (f'<p class="zeit">Oder <a href="{wa_link()}" target="_blank" rel="noopener">Fotos per WhatsApp schicken</a> – Antwort meist in unter 2 Stunden.</p>'
          if F.get("whatsapp") else '<p class="zeit">Rund um die Uhr erreichbar, 7 Tage die Woche.</p>')
    g = (f'<div><dt>Google</dt><dd><a href="{E(GOOGLE["profil"])}" target="_blank" rel="noopener">{E(GOOGLE["sterne"])} ★ · {GOOGLE["anzahl"]} Bewertungen</a></dd></div>'
         if GOOGLE else '<div><dt>Rückmeldung</dt><dd>meist unter 2 Std.</dd></div>')
    punkt = (f'<div class="tipp-punkte da" aria-hidden="true"><span data-k="{et}"><i></i><b>Hier: {E(ETAGE_NAME[et])}</b></span></div>' if et else "")
    return f"""<section class="buehne unter" id="oben" data-status="haus"{f' data-etage="{et}"' if et else ''} aria-label="Kopfbereich">
  <div class="verlauf" aria-hidden="true"></div>
  {NACHT_BLOECKE["kopf"]}
  <div class="held">
    {vor}<h1 id="h1">{h1}</h1>
    <p class="text">{E(satz)}</p>
    <div class="knoepfe">{nacht_ruf("ruf gross")}<a class="knopf rand" href="{href}">{E(knopf)}</a></div>
    {wa}
    <dl class="fakten"><div><dt>Besichtigung</dt><dd>0 €</dd></div><div><dt>Preis</dt><dd>fest vor Beginn</dd></div>{g}</dl>
  </div>{punkt}
</section>
<main id="inhalt">
<div class="alt">
"""


def nacht_leist(titel, ausser=None):
    li = "".join(f'      <li><a href="{l["slug"]}.html"><b>{E(l["name"])}</b><span>{E(l["kurz"], quote=False)}</span></a></li>\n'
                 for l in SITE["leistungen"] if l["slug"] != ausser)
    return NACHT_ZU + f"""<section class="leist" id="leistungen">
  <div class="wrap">
    <h2>{E(titel.rstrip("."))}.</h2>
    <p class="einl">Von einem einzelnen Schrank bis zum ganzen Haus.</p>
    <ul class="leist-liste">
{li}    </ul>
  </div>
</section>
""" + NACHT_AUF


def nacht_fragen(titel, faq):
    k = "".join(f'      <details{" open" if i == 0 else ""}><summary>{E(f["q"], quote=False)}</summary><p>{E(f["a"], quote=False)}</p></details>\n' for i, f in enumerate(faq))
    return NACHT_ZU + f"""<section class="fragen" id="fragen">
  <div class="wrap">
    <h2>{E(titel.rstrip("."))}.</h2>
    <div class="faq">
{k}    </div>
  </div>
</section>
""" + NACHT_AUF


def nacht_mehr_antworten(ausser=None, titel="Mehr Antworten"):
    mehr = "".join(f'<li><a href="{r["slug"]}.html">{E(r["frage"], quote=False)}</a></li>' for r in RAT if r["slug"] != ausser)
    return NACHT_ZU + f"""<section class="fragen mehr-antw">
  <div class="wrap">
    <h3>{E(titel)}</h3>
    <ul class="mehr">{mehr}</ul>
  </div>
</section>
""" + NACHT_AUF


def nacht_fuss():
    leist = "".join(f'<li><a href="{l["slug"]}.html">{E(l["name"])}</a></li>' for l in LEIST)
    bez = "".join(f'<li><a href="einsatzgebiet.html#{slugify(b)}">{E(b)}</a></li>' for b in BEZIRKE) + f'<li><a href="einsatzgebiet.html">Alle {len(ORTE)} Stadtteile</a></li>'
    rat = "".join(f'<li><a href="{r["slug"]}.html">{E(r["kurz_titel"])}</a></li>' for r in RAT[:5]) + '<li><a href="ratgeber.html">Alle Fragen</a></li>'
    spalten = (f'<div class="fuss-spalten"><ul><li class="titel">Leistungen</li><li><a href="./">Entrümpelung Hamburg</a></li>{leist}</ul>'
               f'<ul><li class="titel">Bezirke</li>{bez}</ul><ul><li class="titel">Ratgeber</li>{rat}</ul></div>')
    partner = "".join(f'<p class="fuss-partner">{E(x["text"])}: <a href="{E(x["url"])}">{E(x["name"])}</a></p>' for x in SITE.get("partner", []))
    k = NACHT_BLOECKE["kontakt"].replace('<nav class="fuss-links"', spalten + '<nav class="fuss-links"', 1).replace('</nav></div>', '</nav>' + partner + '</div>', 1)
    return f"""</div>
{k}
</main>
{NACHT_BLOECKE["unten"]}
</div>
<script>window.TA_FENSTER=1</script>
<script src="{NACHT}e1.js"></script>
<script src="{NACHT}unter.js"></script>
<script src="assets/site.js" defer></script>
</body>
</html>
"""


ALT_WEG = (".laufband", ".lauf", ".kopf", ".menue", ".haupt", ".held", ".fuss", ".handy-leiste", ".skip", ".wort", "html")


def alt_css():
    """assets/site.css -> assets/nacht/alt.css: jede Regel gilt nur noch in .e1 .alt, Farben und Schrift wie die Startseite."""
    css = re.sub(r"/\*.*?\*/", "", (ROOT / "assets" / "site.css").read_text(encoding="utf-8"), flags=re.S)

    def bloecke(t):
        i, out = 0, []
        while i < len(t):
            j = t.find("{", i)
            if j < 0:
                break
            kopf, tiefe, k = t[i:j].strip(), 1, j + 1
            while tiefe:
                tiefe += {"{": 1, "}": -1}.get(t[k], 0)
                k += 1
            out.append((kopf, t[j + 1:k - 1]))
            i = k
        return out

    def regel(sel):
        sel = sel.strip()
        if sel in (":root", "body"):
            return ".e1 .alt"
        if sel.startswith(ALT_WEG):
            return None
        return ".e1 .alt " + sel

    def umbau(t):
        out = []
        for kopf, inhalt in bloecke(t):
            if kopf.startswith("@font-face"):
                continue
            if kopf.startswith("@keyframes"):
                out.append(f"{kopf}{{{inhalt}}}")
            elif kopf.startswith("@media"):
                innen = umbau(inhalt)
                if innen:
                    out.append(f"{kopf}{{{innen}}}")
            else:
                sels = [x for x in (regel(z) for z in kopf.split(",")) if x]
                if sels:
                    out.append(",".join(sels) + "{" + inhalt.strip() + "}")
        return "\n".join(out)

    neu = umbau(css).replace('"Figtree"', '"Inter Tight"')
    neu = ("/* Automatisch erzeugt aus assets/site.css (src/build.py, alt_css). Nicht von Hand ändern. */\n" + neu +
           "\n.e1 .alt{--sand:#eef1f6;--sand2:#e3e8f1;--blau:#0a1a3a;--blau2:#14203a;--text:#14203a;--leise:#3b4865;--gelb-hell:#fff3cc;"
           "background:#eef1f6;color:#14203a;font:400 18px/1.6 \"Inter Tight\",system-ui,sans-serif;overflow:visible}\n")
    (OUT / "assets" / "nacht").mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / "nacht" / "alt.css").write_text(neu, encoding="utf-8")


def startseite():
    t = f"Entrümpelung Hamburg ✓ Haushaltsauflösung ✓ ab {PREISE[0][2]} € | Hinnerk"
    d = "Entrümpelung in Hamburg: Wohnung, Haus, Keller, Nachlass, Messie-Wohnung, Büro. ✓ Kostenlose Besichtigung ✓ Festpreis ✓ In allen 99 Stadtteilen. Hinnerk aus " + F["stadtteil"] + "."
    stile = (f'<link rel="preload" href="{NACHT}schrift/inter-tight-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
             f'<link rel="preload" href="{NACHT}foto/start-haus-breit.webp" as="image" media="(min-width:761px)">\n'
             f'<link rel="preload" href="{NACHT}foto/start-haus-hoch.webp" as="image" media="(max-width:760px)">\n'
             f'<link rel="stylesheet" href="{NACHT}e1.css">\n<link rel="stylesheet" href="{NACHT}hinnerk.css">')
    page = head(t, d, "index.html", [faq_schema(START_FAQ), {"@type": "WebSite", "url": BASE, "name": "Hinnerk – Entrümpelung Hamburg", "inLanguage": "de"}],
                stile=stile, viewport="width=device-width,initial-scale=1,viewport-fit=cover")
    tel, mail = F["telefon_link"], F["email"]
    mail_href = f'mailto:{mail}?subject={quote("Anfrage Entrümpelung")}'
    nav = ('<a href="#leistungen">Leistungen</a><a href="#preise">Preise</a><a href="einsatzgebiet.html">Stadtteile</a>'
           '<a href="ratgeber.html">Ratgeber</a><a href="#kontakt">Kontakt</a>')
    keller, z1, z2, z3, messie = (_pr("Keller, Dachboden oder Garage"), _pr("1-Zimmer-Wohnung"), _pr("2-Zimmer-Wohnung"),
                                  _pr("3-Zimmer-Wohnung"), _pr("Messie-Wohnung"))
    ab = lambda p: "ab " + euro(p[1])
    wahl = [("dach", "Dachboden", "Dachboden", "Entrümpeln, tragen, abfahren", ab(keller)),
            ("og2", "Wohnung, 2. Stock", "Wohnung", "Wohnungsauflösung, 2 Zimmer", ab(z2)),
            ("og1", "Messie-Wohnung, 1. Stock", "Messie-Wohnung", "Diskret und ohne Vorwürfe", ab(messie)),
            ("laden", "Laden, Erdgeschoss", "Laden", "Firmenauflösung mit Büro", "Festpreis nach Besichtigung"),
            ("keller", "Keller", "Keller", f"Kellerraum {keller[0]}", ab(keller)),
            ("garage", "Garage", "Garage", "Leer geräumt, Auto passt wieder rein", ab(keller))]
    knoepfe = "".join(f'    <button class="wahl" type="button" data-ziel="{z}" data-titel="{E(ti)}" data-info="{E(i)}" data-preis="{E(p)}"><i></i>{E(n)}</button>\n'
                      for z, ti, n, i, p in wahl)
    punkte = "".join(f'<span data-k="{z}"><i></i><b>{E(n)}</b></span>' for z, ti, n, i, p in wahl)
    karten = [nacht_karte("dach", "Unterm Dach", "Dachboden", "Kisten, Koffer, alte Möbel: Wir tragen alles herunter, auch über steile Treppen und Luken.",
                          [(keller[0], ab(keller)), ("Tragen und verladen", "inklusive"), ("Transport, Entsorgung", "inklusive")], "Richtpreis ab", euro(keller[1])),
              nacht_karte("og2", "2. Stock", "Wohnung auflösen", "Was Sie behalten möchten, bleibt stehen. Was noch Wert hat, rechnen wir an.",
                          [("1 Zimmer", ab(z1)), ("2 Zimmer", ab(z2)), ("3 Zimmer", ab(z3))], "2 Zimmer ab", euro(z2[1])),
              nacht_karte("og1", "1. Stock", "Messie-Wohnung", "Stark vollgestellte Wohnungen räumen wir diskret und ohne Vorwürfe.",
                          [("Besichtigung", "kostenlos"), ("Wichtige Papiere", "legen wir zur Seite"), ("Grundreinigung", "auf Wunsch")], "Richtpreis ab", euro(messie[1])),
              nacht_karte("laden", "Erdgeschoss", "Laden oder Büro", "Laden, Lager, Werkstatt oder Praxis: leer geräumt, passend zum Übergabetermin.",
                          [("Möbel, Technik, Kartons", "kommt alles raus"), ("Am Wochenende", "ohne Aufpreis"), ("Transport, Entsorgung", "inklusive")], "Ihr Preis", "Festpreis nach Besichtigung", gross=False),
              nacht_karte("keller", "Untergeschoss", "Keller", "Kellerabteil oder ganzer Keller: Wir tragen alles nach oben und fahren es weg.",
                          [(keller[0], ab(keller)), ("Tragen und verladen", "inklusive"), ("Transport, Entsorgung", "inklusive")], "Richtpreis ab", euro(keller[1])),
              nacht_karte("garage", "Neben dem Haus", "Garage", "Garage, Schuppen oder Gartenhaus: leer geräumt, damit das Auto wieder reinpasst.",
                          [(keller[0], ab(keller)), ("Holz, Metall, Elektro", "getrennt entsorgt"), ("Transport, Entsorgung", "inklusive")], "Richtpreis ab", euro(keller[1]))]
    karten = "".join(f"    {k}\n" for k in karten)

    page += f"""<div class="seite e1">
<div class="fest" aria-hidden="true"><div class="fest-in"><a class="fest-logo" href="#oben" tabindex="-1"><img src="{NACHT}logo-hinnerk.svg" alt="" width="66" height="32"></a><nav>{nav.replace('">', '" tabindex="-1">')}</nav>{nacht_ruf(tab=' tabindex="-1"')}</div></div>
<section class="buehne" id="oben" data-status="laden" aria-label="Haus zum Antippen">
  <canvas aria-hidden="true"></canvas>
  <div class="verlauf" aria-hidden="true"></div>
  <header class="kopf">
    <a class="marke" href="#oben" aria-label="Hinnerk, Entrümpelung Hamburg, Startseite"><img src="{NACHT}logo-hinnerk.svg" alt="" width="58" height="28"><span>Entrümpelung<br>Hamburg</span></a>
    <nav class="pille" aria-label="Hauptmenü">{nav}</nav>
    <div class="kopf-r"><a class="notdienst" href="{NOTFALL_SLUG}.html"><i></i>Notdienst 24/7</a>{nacht_ruf()}</div>
  </header>
  <div class="held">
    <h1><span class="vor">Entrümpelung in Hamburg</span>Zeigen Sie drauf.<br>Hinnerk räumt aus.</h1>
    <p class="text"><span class="nur-maus">Klicken Sie auf ein Stockwerk. Sie sehen, wie es leer wird und was es kostet.</span><span class="nur-touch">Tippen Sie auf ein Stockwerk. Sie sehen, wie es leer wird und was es kostet.</span></p>
    <div class="knoepfe">{nacht_ruf("ruf gross")}<a class="knopf rand" href="#kontakt">Besichtigung anfragen</a></div>
    <p class="zeit">Rund um die Uhr erreichbar, 7 Tage die Woche.</p>
    <dl class="fakten"><div><dt>Besichtigung</dt><dd>0 €</dd></div><div><dt>Rückmeldung</dt><dd>meist unter 2 Std.</dd></div><div><dt>Preis</dt><dd>fest vor Beginn</dd></div></dl>
  </div>
  <div class="tipp-punkte" aria-hidden="true">{punkte}</div>
  <p class="tipp-leiste" aria-hidden="true">{HAND_SVG}<span class="nur-maus">Klicken Sie auf ein Stockwerk – am Haus oder hier unten</span><span class="nur-touch">Tippen Sie auf ein Stockwerk – am Haus oder hier unten</span><span class="t-ohne">Tippen Sie unten auf ein Stockwerk</span></p>
  <div class="auswahl" role="group" aria-label="Etage wählen">
{knoepfe}  </div>
  <div class="tip" aria-hidden="true"><b class="tip-t"></b><span class="tip-i"></span><strong class="tip-p"></strong><em>Klicken und hineinschauen</em></div>

{NACHT_SCHILDER}
  <div class="rahmen">
{karten}    <div class="steuer">
      <div class="schalter" role="group" aria-label="Vorher und nachher"><button type="button" data-weg="0" class="an" aria-pressed="true">Vorher</button><button type="button" data-weg="1" aria-pressed="false">Nachher</button></div>
      <a class="knopf ruf-k" href="tel:{tel}">{SVG_TEL}Anrufen: {F["telefon"]}</a>
      <button class="zurueck" type="button" data-zurueck>Zurück zum Haus</button>
    </div>
  </div>
  <p class="legende"><i></i><span class="vorher">Alles in Orange kommt weg</span><span class="nachher">Alles raus, alles leer</span></p>
</section>

<main id="inhalt">
"""
    # Preise
    zeilen = ""
    for n, g, v in PREISE:
        name, href, klein = NACHT_PREISZEILE.get(n, (None, "preise.html", None))
        zeilen += f'      <li><a href="{href}"><span>{E(name or n)}</span><small>{E(klein or g)}</small><b>ab {euro(v)}</b></a></li>\n'
    page += f"""<section class="preise" id="preise">
  <div class="wrap">
    <h2>Was kostet eine Entrümpelung in Hamburg?</h2>
    <p class="einl">Richtpreise inklusive Arbeit, Transport und Entsorgung. Den festen Preis nennen wir nach der kostenlosen Besichtigung.</p>
    <ul class="liste">
{zeilen}    </ul>
    <p class="frage"><span>Fragen zum Preis? Rufen Sie an.</span>{nacht_ruf()}</p>
  </div>
</section>

<section class="ablauf" id="ablauf">
  <div class="wrap">
    <h2>In fünf Schritten leer.</h2>
    <p class="einl">Alles in Orange kommt weg.</p>
    <ol class="fensterreihe">
      <li><div class="fenster"><img src="{NACHT}foto/raum1-aus.webp" alt="" width="600" height="646"><img class="hell" src="{NACHT}foto/raum1-an.webp" alt="Voller Raum mit Schrank, Sofa, Kartons und Säcken" width="600" height="646"></div><h3>Anfrage</h3><p>Anruf, WhatsApp oder <span style="white-space:nowrap">E-Mail</span>. Ein Foto hilft, ist aber kein Muss.</p></li>
      <li><div class="fenster"><img src="{NACHT}foto/raum2-aus.webp" alt="" width="600" height="646"><img class="hell" src="{NACHT}foto/raum2-an.webp" alt="Derselbe Raum, die ersten Sachen sind orange markiert" width="600" height="646"></div><h3>Besichtigung</h3><p>Hinnerk sieht sich alles vor Ort an. Kostenlos und unverbindlich.</p></li>
      <li><div class="fenster"><img src="{NACHT}foto/raum3-aus.webp" alt="" width="600" height="646"><img class="hell" src="{NACHT}foto/raum3-an.webp" alt="Alles, was wegkommt, ist orange" width="600" height="646"></div><h3>Festpreis</h3><p>Sie kennen den Preis, bevor jemand eine Kiste anfasst.</p></li>
      <li><div class="fenster"><img src="{NACHT}foto/raum4-aus.webp" alt="" width="600" height="646"><img class="hell" src="{NACHT}foto/raum4-an.webp" alt="Fast leerer Raum, die letzten Kartons stehen auf der Sackkarre" width="600" height="646"></div><h3>Räumung</h3><p>Am vereinbarten Tag. Was Sie behalten möchten, bleibt stehen.</p></li>
      <li><div class="fenster"><img src="{NACHT}foto/raum5-aus.webp" alt="" width="600" height="646"><img class="hell" src="{NACHT}foto/raum5-an.webp" alt="Leerer, gefegter Raum mit Besen in der Ecke" width="600" height="646"></div><h3>Entsorgung</h3><p>Sperrmüll, Holz, Metall und Elektrogeräte gehen getrennt zu den Recyclinghöfen.</p></li>
    </ol>
  </div>
</section>

<section class="echt" id="arbeiten">
  <div class="wrap">
    <h2>Und so sieht es in echt aus.</h2>
    <p class="einl">Ziehen Sie den Griff nach links und rechts.</p>
    <div class="paare">
      <figure class="breit"><div class="wisch" style="--p:50%"><img src="img/wohnungsaufloesung-hamburg-wohnzimmer-nachher.webp" alt="Wohnzimmer vor und nach der Räumung: nachher, leer" loading="lazy"><img class="oben" src="img/wohnungsaufloesung-hamburg-wohnzimmer-vorher.webp" alt="Wohnzimmer vor und nach der Räumung: vorher, voll" loading="lazy"><i class="linie"></i><input type="range" min="0" max="100" aria-label="Vorher und nachher vergleichen: Wohnzimmer vor und nach der Räumung"></div><figcaption>Wohnzimmer vor und nach der Räumung</figcaption></figure>
      <figure><div class="wisch hoch" style="--p:50%"><img src="img/messie-wohnung-hamburg-kueche-nachher.webp" alt="Küche in einer Messie-Wohnung: nachher, leer" loading="lazy"><img class="oben" src="img/messie-wohnung-hamburg-kueche-vorher.webp" alt="Küche in einer Messie-Wohnung: vorher, voll" loading="lazy"><i class="linie"></i><input type="range" min="0" max="100" aria-label="Vorher und nachher vergleichen: Küche in einer Messie-Wohnung"></div><figcaption>Küche in einer Messie-Wohnung</figcaption></figure>
      <figure><div class="wisch hoch" style="--p:50%"><img src="img/dachboden-entruempeln-hamburg-nachher-2.webp" alt="Dachboden vor und nach der Räumung: nachher, leer" loading="lazy"><img class="oben" src="img/dachboden-entruempeln-hamburg-vorher-2.webp" alt="Dachboden vor und nach der Räumung: vorher, voll" loading="lazy"><i class="linie"></i><input type="range" min="0" max="100" aria-label="Vorher und nachher vergleichen: Dachboden vor und nach der Räumung"></div><figcaption>Dachboden vor und nach der Räumung</figcaption></figure>
    </div>
  </div>
</section>

"""
    # Bewertung (Zahlen und Zitat aus site.json)
    if GOOGLE and STIMMEN:
        s = STIMMEN[0]
        page += f"""<section class="stimmen">
  <div class="wrap">
    <h2><span class="note">{E(GOOGLE["sterne"])}</span> Sterne bei Google.</h2>
    <div class="zitate">
      <blockquote><p>„{E(s["text"], quote=False)}“</p><cite>{E(s["name"])}, {E(s["auftrag"])}, {E(s["quelle"])}-Bewertung, {E(s["monat"])}</cite></blockquote>
      <p class="alle"><a class="knopf rand" href="{E(GOOGLE["profil"])}">Alle {GOOGLE["anzahl"]} Bewertungen bei Google</a></p>
    </div>
  </div>
</section>

"""
    leist = "".join(f'      <li><a href="{l["slug"]}.html"><b>{E(l["name"])}</b><span>{E(l["kurz"], quote=False)}</span></a></li>\n' for l in SITE["leistungen"])
    opts = "".join(f'<optgroup label="Bezirk {E(b)}">' + "".join(f'<option value="{o["slug"]}.html">{E(o["name"])}</option>'
                   for o in sorted([o for o in ORTE if o["bezirk"] == b], key=lambda x: x["name"])) + '</optgroup>' for b in BEZIRKE)
    bez = "".join(f'<a href="einsatzgebiet.html#{slugify(b)}">{E(b)}</a>' for b in BEZIRKE)
    faq = "".join(f'      <details{" open" if i == 0 else ""}><summary>{E(f["q"], quote=False)}</summary><p>{E(f["a"], quote=False)}</p></details>\n' for i, f in enumerate(START_FAQ))
    mehr = "".join(f'<li><a href="{r["slug"]}.html">{E(r["frage"], quote=False)}</a></li>' for r in RAT)
    page += f"""<section class="leist" id="leistungen">
  <div class="wrap">
    <h2>Was Hinnerk räumt.</h2>
    <p class="einl">Von einem einzelnen Schrank bis zum ganzen Haus.</p>
    <ul class="leist-liste">
{leist}    </ul>
  </div>
</section>

<section class="orte" id="stadtteile">
  <div class="wrap">
    <div><h2>Wo wohnen Sie?</h2><p class="einl">Hinnerk ist in allen {len(ORTE)} Hamburger Stadtteilen und im Umland unterwegs.</p></div>
    <div class="orte-r"><label for="ort-wahl">Ihr Stadtteil</label><select id="ort-wahl"><option value="">Stadtteil wählen …</option>{opts}</select>
    <p class="bezirke">{bez}</p></div>
  </div>
</section>

<section class="fragen" id="fragen">
  <div class="wrap">
    <h2>Häufige Fragen.</h2>
    <div class="faq">
{faq}    </div>
    <h3>Mehr Antworten</h3>
    <ul class="mehr">{mehr}</ul>
  </div>
</section>

"""
    page += start_wissen()
    # Kontakt und Fuß: alle Seiten, auf die die alte Startseite verlinkt hat, bleiben erreichbar
    weitere = [("preise.html", "Preise"), ("preise.html#rechner", "Kostenrechner"), ("kontakt.html", "Kontakt"), ("kontakt.html#anfrage", "Anfrageformular"),
               ("ueber-hinnerk.html", "Über Hinnerk"), (NOTFALL_SLUG + ".html", "Notdienst 24/7"), ("ratgeber.html", "Ratgeber"),
               ("einsatzgebiet.html", f"Alle {len(ORTE)} Stadtteile")] + ([(GOOGLE["bewerten"], "Hinnerk bewerten")] if GOOGLE else [])
    weitere = "".join(f'<a href="{E(h)}">{E(n)}</a>' for h, n in weitere)
    page += f"""
<section class="kontakt" id="kontakt">
  <div class="wrap">
    <h2>Was darf Hinnerk räumen?</h2>
    <p class="einl">Rufen Sie an oder schicken Sie zwei, drei Fotos. Die Besichtigung kostet nichts.</p>
    <ul class="wege3">
      <li class="w-tel"><a href="tel:{tel}">{SVG_TEL}<span>Anrufen</span><b>{F["telefon"]}</b><small>Rund um die Uhr,<br>7 Tage die Woche.</small></a></li>
      <li><a href="{wa_link()}">{SVG_WA}<span>WhatsApp</span><b>{F["telefon"]}</b><small>Schicken Sie uns zwei, drei Fotos.</small></a></li>
      <li><a href="{mail_href}">{SVG_MAIL}<span>E-Mail</span><b class="adr">{mail}</b><small>Wir antworten meist in unter 2 Stunden.</small></a></li>
    </ul>
    <div class="fuss"><p><b>Hinnerk, Entrümpelung Hamburg</b><br>{E(F["strasse"])}, {F["plz"]} {E(F["ort"])}</p><p>Rund um die Uhr erreichbar,<br>7 Tage die Woche</p><p><a href="tel:{tel}">{F["telefon"]}</a><br><a href="{mail_href}">{mail}</a></p><p>Ganz Hamburg und Umland<br><a href="impressum.html">Impressum</a>, <a href="datenschutz.html">Datenschutz</a></p><nav class="fuss-links" aria-label="Weitere Seiten">{weitere}</nav></div>
  </div>
</section>
</main>
<div class="unten-leiste"><div class="ul-in"><a class="ul-ruf" href="tel:{tel}">{SVG_TEL}<span class="ul-wort">Anrufen</span><b class="ul-nr">{F["telefon"]}</b></a><a class="ul-wa" href="{wa_link()}">{SVG_WA}<span>WhatsApp</span></a></div></div>
</div>
<script src="{NACHT}haus/kino3d.js"></script>
<script>window.TA_FENSTER=1</script>
<script>window.TA_HAUS_OPT={{basis:"{NACHT}haus/"}}</script>
<script src="{NACHT}e1.js"></script>
<script src="{NACHT}tipp.js"></script>
<script>document.getElementById("ort-wahl").addEventListener("change",function(){{if(this.value)location.href=this.value}})</script>
</body>
</html>
"""
    NACHT_BLOECKE.update(nacht_bloecke_aus(page))
    write("index.html", page)


# ---------------------------------------------------------------- Leistungsseiten
def leistungsseite(l):
    k, ld = krumen([("Startseite", "./"), (l["name"], None)])
    schema = [ld, faq_schema(l["faq"]), {"@type": "Service", "name": l["h1"], "serviceType": l["name"],
              "provider": {"@id": BASE + "#firma"}, "areaServed": {"@type": "City", "name": "Hamburg"}}]
    bk = L_FOTO[l["slug"]]
    SEITE["etage"] = ETAGE_FUER.get(l["slug"])
    page = head(l["title"], l["description"], l["slug"] + ".html", schema, preload=bk) + bar()
    page += held(E(l["name"]) + " in Hamburg", l["lead"], "Kostenlos besichtigen lassen", "#anfrage", bk, eyebrow=("Hinnerk hilft" if l["slug"] in ZUSATZ else "Hinnerk räumt"), klein=True)
    secs = "".join(f'<h2>{E(s["h2"])}</h2>{s["html"]}' for s in l["sections"])
    if l.get("quellen"):
        secs += '<details class="quellen"><summary>Quellen</summary><ul>' + "".join(f'<li><a href="{E(q["url"])}" rel="nofollow noopener">{E(q["titel"])}</a></li>' for q in l["quellen"]) + '</ul></details>'

    page += f"""<section class="abschnitt" aria-label="{E(l['name'])}">
<div class="lesen"><div class="text">{k}{secs}</div>{seitenkasten(l['name'] + ' in Hamburg', 'Kostenlos besichtigen lassen', L_PREIS.get(l['slug']))}</div>
</section>
"""
    if NACHT_UNTER:
        page += NACHT_ZU + NACHT_BLOECKE["preise"] + NACHT_AUF
    page += auftraege(AUFTR.get(l["slug"], []), "So sieht es bei uns aus" if all("bild" in e for e in AUFTR.get(l["slug"], [])) else "Vorher und nachher")
    page += stimmen()
    bz_l = [x for x in BZ if x["leistung"] == l["slug"]]
    if bz_l:
        chips = "".join(f'<li><a href="{x["slug"]}.html">{E(x["bezirk"])}</a></li>' for x in sorted(bz_l, key=lambda x: BEZIRKE.index(x["bezirk"])))
        page += f"""<section class="abschnitt" aria-label="{E(l['name'])} nach Bezirk"><div class="lesen"><div class="text"><h2>{E(l['name'])} in Ihrem Bezirk</h2><ul class="chips">{chips}</ul></div></div></section>
"""
    page += vorteile()
    page += ablauf("So läuft’s", "Erst kostenlos besichtigen, dann ein fester Preis" + (" – auch bei einer " + l["name"] + "." if l["name"].endswith("ung") else "."))
    page += leistungs_reihe("Auch das räumt Hinnerk", ausser=l["slug"])
    page += fragen("Häufige Fragen", l["faq"])
    page += weitere_fragen()
    page += anfrage(l["name"])
    page += fuss()
    write(l["slug"] + ".html", page)


LEAD_VARIANTEN = [
    "Wohnung, Haus oder Keller in {o} soll leer werden? Hinnerk besichtigt kostenlos und räumt zum Festpreis.",
    "Haushaltsauflösung oder Entrümpelung in {o}: erst kostenlos ansehen, dann ein fester Preis.",
    "Ob Keller, Dachboden oder ganze Wohnung – in {o} räumt Hinnerk zum festen Preis.",
    "Platz schaffen in {o}: Hinnerk entrümpelt Wohnungen, Häuser und Keller im Bezirk {b}.",
]
H2_WOHNEN = ["Wohnen in {o}", "So ist {o} gebaut", "Häuser in {o}", "Räumen in {o}"]
H2_KURZ = ["{o} kurz erklärt", "Ein Stück {o}", "Gut zu wissen", "{o} im Bezirk {b}"]


def ortsseite(o, alle_im_bezirk):
    n, b = o["name"], o["bezirk"]
    ort_hh = n if n.startswith("Hamburg") else f"Hamburg-{n}"
    title = f"Entrümpelung {n} ✓ Haushaltsauflösung ✓ Festpreis | Hinnerk"
    if len(title) > 68:
        title = f"Entrümpelung {n} ✓ Festpreis | Hinnerk"
    rh = o["recyclinghof"]
    desc = f"Entrümpelung und Haushaltsauflösung in {ort_hh}: Wohnung, Haus, Keller. ✓ Kostenlose Besichtigung ✓ Festpreis. Recyclinghof in der Nähe: {rh['ort']}."
    k, ld = krumen([("Startseite", "./"), ("Stadtteile", "einsatzgebiet.html"), (n, None)])
    faq = list(o.get("faq", []))[:3]
    schema = [ld, faq_schema(faq), {"@type": "Service", "name": f"Entrümpelung {ort_hh}", "serviceType": "Entrümpelung",
              "provider": {"@id": BASE + "#firma"}, "areaServed": {"@type": "Place", "name": ort_hh,
              "containedInPlace": {"@type": "City", "name": "Hamburg"}}}]
    bk = pick(n, ORT_FOTOS)
    page = head(title, desc, o["slug"] + ".html", schema, preload=bk,
                robots="index,follow" if ort_indexiert(o) else "noindex,follow") + bar()
    v = {"o": n, "b": b}
    page += held(f"Entrümpelung {E(n)}", pick(n + "lead", LEAD_VARIANTEN).format(**v),
                 f"Besichtigung in {n}" if len(n) <= 16 else "Kostenlos besichtigen", "#anfrage", bk, eyebrow=f"Bezirk {b}", klein=True)
    quart = o.get("quartiere") or []
    quart_satz = ""
    if quart:
        liste = ", ".join(quart[:-1]) + " und " + quart[-1] if len(quart) > 1 else quart[0]
        quart_satz = f"<p>Zu {E(n)} gehören unter anderem {E(liste)}. Egal in welchem Teil Sie wohnen: Hinnerk kommt zu Ihnen.</p>"
    kurz = (f"<h2>{E(pick(n + 'h2b', H2_KURZ).format(**v))}</h2><p>{E(o['geschichte'])}</p>" if o.get("geschichte") else "")
    nach = "".join(f'<li><a href="{SLUG_BY_NAME[x]}.html">{E(x)}</a></li>' if x in SLUG_BY_NAME else f"<li><span>{E(x)}</span></li>" for x in o.get("nachbarn", []))
    bez = "".join(f'<li><a href="{x["slug"]}.html">{E(x["name"])}</a></li>' for x in alle_im_bezirk if x["slug"] != o["slug"])
    leist = "".join(f'<li><a href="{BZ_BY[(l["slug"], b)]["slug"] if (BEZIRKE_INDEXIEREN and (l["slug"], b) in BZ_BY) else l["slug"]}.html">{E(l["name"])}</a></li>' for l in LEIST)
    quellen = "".join(f'<li><a href="{E(q["url"])}" rel="nofollow noopener">{E(q["titel"])}</a></li>' for q in o.get("quellen", []))
    quellen += '<li><a href="https://files.stadtreinigung.hamburg/SRH_25_028_Info_Broschuere_2026_Web.pdf" rel="nofollow noopener">Stadtreinigung Hamburg: INFO-Broschüre 2026</a></li>'
    page += f"""<section class="abschnitt" aria-label="Entrümpelung in {E(n)}">
<div class="lesen"><div class="text">{k}
<h2>{E(pick(n + 'h2a', H2_WOHNEN).format(**v))}</h2>
<p>{E(o['bebauung'])}</p>
<p>{E(o['raeumung'])}</p>
{quart_satz}
{kurz}
<div class="hof">{icon('kreis', 34)}<div><b>Recyclinghof {E(rh['ort'])}</b><p>Ein Recyclinghof der Stadtreinigung Hamburg in der Nähe von {E(n)} ist <b>{E(rh['ort'])}, {E(rh['adresse'])}</b>. Dort werden Sperrmüll, Holz, Metall und Elektrogeräte getrennt angenommen. Wenn Hinnerk für Sie räumt, kümmern wir uns um den Transport.</p></div></div>
<h2>Was Hinnerk in {E(n)} räumt</h2>
<ul class="chips">{leist}</ul>
<p style="margin-top:18px">Ablauf: kostenlose Besichtigung, fester Preis, Räumung am vereinbarten Tag. <a href="./#ablauf">So läuft’s im Detail</a></p>
</div>{seitenkasten('Entrümpelung in ' + n, 'Besichtigung anfragen')}</div>
</section>
"""
    page += fragen(f"Fragen zu {n}", faq) if faq else ""
    page += f"""<section class="abschnitt" aria-label="Umgebung">
<div class="umgebung">
<div><h2>In der Nähe</h2><ul class="chips">{nach}</ul></div>
<div><h2>Bezirk {E(b)}</h2><ul class="chips">{bez}</ul></div>
<details class="quellen"><summary>Quellen</summary><ul>{quellen}</ul></details>
</div>
</section>
"""
    page += anfrage(n, n)
    page += fuss()
    write(o["slug"] + ".html", page)


def bezirk_rh(b):
    gesehen, liste = set(), []
    for o in sorted([x for x in ORTE if x["bezirk"] == b], key=lambda x: x["name"]):
        rh = o["recyclinghof"]
        if rh["ort"] not in gesehen:
            gesehen.add(rh["ort"])
            liste.append(rh)
    return liste


def bezirksleistung(e):
    l = L_BY_SLUG[e["leistung"]]
    n, b = l["name"], e["bezirk"]
    k, ld = krumen([("Startseite", "./"), (n, l["slug"] + ".html"), (f"Bezirk {b}", None)])
    schema = [ld, faq_schema(e["faq"]), {"@type": "Service", "name": e["h1"], "serviceType": n, "provider": {"@id": BASE + "#firma"},
              "areaServed": {"@type": "AdministrativeArea", "name": f"Bezirk {b}", "containedInPlace": {"@type": "City", "name": "Hamburg"}}}]
    bk = L_FOTO[l["slug"]]
    page = head(e["title"], e["description"], e["slug"] + ".html", schema, robots="index,follow" if BEZIRKE_INDEXIEREN else "noindex,follow", preload=bk) + bar()
    page += held(E(e["h1"]), e["lead"], "Kostenlos besichtigen lassen", "#anfrage", bk, eyebrow=f"Bezirk {b}", klein=True)
    secs = "".join(f'<h2>{E(a["h2"])}</h2>{a["html"]}' for a in e["abschnitte"])
    orte = sorted([o for o in ORTE if o["bezirk"] == b], key=lambda x: x["name"])
    st = "".join(f'<li><a href="{o["slug"]}.html">{E(o["name"])}</a></li>' for o in orte)
    rh = "".join(f'<li><b>{E(r["ort"])}</b>, {E(r["adresse"])}</li>' for r in bezirk_rh(b))
    andere_l = "".join(f'<li><a href="{x["slug"]}.html">{E(L_BY_SLUG[x["leistung"]]["name"])}</a></li>' for x in BZ if x["bezirk"] == b and x["leistung"] != l["slug"])
    andere_b = "".join(f'<li><a href="{x["slug"]}.html">{E(x["bezirk"])}</a></li>' for x in BZ if x["leistung"] == l["slug"] and x["bezirk"] != b)
    quellen = "".join(f'<li><a href="{E(q["url"])}" rel="nofollow noopener">{E(q["titel"])}</a></li>' for q in e.get("quellen", []))
    page += f"""<section class="abschnitt" aria-label="{E(n)} im Bezirk {E(b)}">
<div class="lesen"><div class="text">{k}
{secs}
<h2>Stadtteile im Bezirk {E(b)}</h2>
<ul class="chips">{st}</ul>
<h2>Recyclinghöfe in der Nähe</h2>
<p>Diese Recyclinghöfe der Stadtreinigung Hamburg liegen für die Stadtteile im Bezirk {E(b)} am nächsten:</p>
<ul>{rh}</ul>
<p>Mehr zu {E(n)} allgemein: <a href="{l['slug']}.html">{E(n)} in Hamburg</a>.</p>
</div>{seitenkasten(n + ' im Bezirk ' + b, 'Kostenlos besichtigen lassen', L_PREIS.get(l['slug']))}</div>
</section>
"""
    page += fragen(f"Fragen zu {n} im Bezirk {b}", e["faq"])
    page += f"""<section class="abschnitt" aria-label="Weitere Seiten">
<div class="umgebung">
<div><h2>Mehr im Bezirk {E(b)}</h2><ul class="chips">{andere_l}</ul></div>
<div><h2>{E(n)} in anderen Bezirken</h2><ul class="chips">{andere_b}</ul></div>
{('<details class="quellen"><summary>Quellen</summary><ul>' + quellen + '</ul></details>') if quellen else ''}
</div>
</section>
"""
    page += anfrage(f"{n} {b}", b)
    page += fuss()
    write(e["slug"] + ".html", page)


def umlandseite(u):
    k, ld = krumen([("Startseite", "./"), ("Einsatzgebiet", "einsatzgebiet.html"), (f"Entrümpelung {u['ort']}", None)])
    schema = [ld, faq_schema(u["faq"]), {"@type": "Service", "name": u["h1"], "serviceType": "Entrümpelung", "provider": {"@id": BASE + "#firma"},
              "areaServed": {"@type": "City", "name": u["ort"], "containedInPlace": {"@type": "AdministrativeArea", "name": u["kreis"]}}}]
    page = head(u["title"], u["description"], u["slug"] + ".html", schema, preload="transporter") + bar()
    page += held(E(u["h1"]), u["lead"], "Kostenlos besichtigen lassen", "#anfrage", "transporter", eyebrow=f"{u['kreis']}", klein=True)
    secs = "".join(f'<h2>{E(a["h2"])}</h2>{a["html"]}' for a in u["abschnitte"])
    hoefe = "".join(f'<li><b>{E(h["name"])}</b>, {E(h["adresse"])}</li>' for h in u["hoefe"])
    leist = "".join(f'<li><a href="{l["slug"]}.html">{E(l["name"])}</a></li>' for l in LEIST)
    nb = "".join(f'<li><a href="{SLUG_BY_NAME[n]}.html">{E(n)}</a></li>' for n in u.get("hh_nachbarn", []) if n in SLUG_BY_NAME)
    andere = "".join(f'<li><a href="{x["slug"]}.html">{E(x["ort"])}</a></li>' for x in UMLAND if x["slug"] != u["slug"])
    quellen = "".join(f'<li><a href="{E(q["url"])}" rel="nofollow noopener">{E(q["titel"])}</a></li>' for q in u.get("quellen", []))
    page += f"""<section class="abschnitt" aria-label="Entrümpelung {E(u['ort'])}">
<div class="lesen"><div class="text">{k}
{secs}
<h2>Recycling- und Wertstoffhöfe in der Nähe</h2>
<ul>{hoefe}</ul>
<h2>Was Hinnerk in {E(u['ort'])} räumt</h2>
<ul class="chips">{leist}</ul>
</div>{seitenkasten('Entrümpelung ' + u['ort'], 'Kostenlos besichtigen lassen')}</div>
</section>
"""
    page += fragen(f"Fragen zur Entrümpelung in {u['ort']}", u["faq"])
    page += f"""<section class="abschnitt" aria-label="Weitere Orte">
<div class="umgebung">
{('<div><h2>Angrenzend in Hamburg</h2><ul class="chips">' + nb + '</ul></div>') if nb else ''}
<div><h2>Weitere Orte im Umland</h2><ul class="chips">{andere}</ul></div>
{('<details class="quellen"><summary>Quellen</summary><ul>' + quellen + '</ul></details>') if quellen else ''}
</div>
</section>
"""
    page += anfrage(f"Entrümpelung {u['ort']}", u["ort"])
    page += fuss()
    write(u["slug"] + ".html", page)


def bz_pruefen():
    """Warnt bei doppelten Sätzen (ab 10 Wörtern) zwischen Bezirks-Seiten und gegenüber Leistungs- und Stadtteil-Texten."""
    namen = [o["name"] for o in ORTE] + list(BEZ_SLUG) + [l["name"] for l in LEIST] + ["Hamburg"]
    namen.sort(key=len, reverse=True)

    def saetze(html_):
        t = re.sub(r"<[^>]+>", " ", html_)
        for x in namen:
            t = t.replace(x, "#")
        t = re.sub(r"\d+", "0", t)
        for satz in re.split(r"(?<=[.!?])\s+", t):
            w = re.findall(r"\w+", satz.lower())
            if len(w) >= 10:
                yield " ".join(w)

    gesehen, warn = {}, 0
    for l in LEIST:
        for st_ in saetze(" ".join(x["html"] for x in l["sections"])):
            gesehen.setdefault(st_, l["slug"])
    for o in ORTE:
        for st_ in saetze(" ".join(o.get(k_, "") for k_ in ("bebauung", "raeumung", "geschichte"))):
            gesehen.setdefault(st_, o["slug"])
    for e in BZ:
        texte = e["lead"] + " " + " ".join(a["html"] for a in e["abschnitte"]) + " " + " ".join(f["a"] for f in e["faq"])
        for st_ in saetze(texte):
            if st_ in gesehen and gesehen[st_] != e["slug"]:
                warn += 1
                print(f"WARNUNG doppelt: {e['slug']} <-> {gesehen[st_]}: {st_[:90]}")
            gesehen.setdefault(st_, e["slug"])
        if len(e["title"]) > 70 or len(e["description"]) > 165:
            warn += 1
            print(f"WARNUNG Länge: {e['slug']} title {len(e['title'])} desc {len(e['description'])}")
    print(f"Bezirks-Seiten: {len(BZ)}, Warnungen: {warn}")


def einsatzgebiet():
    k, ld = krumen([("Startseite", "./"), ("Stadtteile", None)])
    t = "Entrümpelung in allen 99 Hamburger Stadtteilen | Hinnerk"
    d = "Hinnerk entrümpelt in allen 7 Hamburger Bezirken. Übersicht über 99 Stadtteile mit eigener Seite und einem Recyclinghof in der Nähe."
    page = head(t, d, "einsatzgebiet.html", [ld], preload="transporter") + bar()
    page += held("99 Stadtteile, 7 Bezirke", "Hinnerk ist in ganz Hamburg unterwegs. Wählen Sie Ihren Stadtteil.", "Stadtteil wählen", "#liste", "transporter", eyebrow="Einsatzgebiet", klein=True)
    rows = []
    for b in BEZIRKE:
        li = "".join(f'<li><a href="{o["slug"]}.html">{E(o["name"])}</a></li>' for o in sorted([o for o in ORTE if o["bezirk"] == b], key=lambda x: x["name"]))
        bz_b = [x for x in BZ if x["bezirk"] == b]
        bz_li = "".join(f'<li><a href="{x["slug"]}.html">{E(L_BY_SLUG[x["leistung"]]["name"])}</a></li>' for x in sorted(bz_b, key=lambda x: [l["slug"] for l in LEIST].index(x["leistung"])))
        bz_teil = f'<h3 class="bz-leist">Leistungen im Bezirk {E(b)}</h3><ul class="chips">{bz_li}</ul>' if bz_li else ""
        rows.append(f'<div class="bezirk" id="{slugify(b)}"><h2>{E(b)}</h2><ul class="chips">{li}</ul>{bz_teil}</div>')
    if UMLAND:
        um = "".join(f'<li><a href="{u["slug"]}.html">{E(u["ort"])}</a></li>' for u in UMLAND)
        rows.append(f'<div class="bezirk" id="umland"><h2>Umland</h2><ul class="chips">{um}</ul></div>')
    page += f"""<section class="abschnitt" id="liste" aria-label="Alle Stadtteile">
{k}<div class="bezirke">{''.join(rows)}</div>
</section>
"""
    page += finder() + anfrage("Einsatzgebiet") + fuss()
    write("einsatzgebiet.html", page)


def rechtliches():
    tel = f"Telefon: {E(F['telefon'])}<br>" if F["telefon"] else ""

    def seite(path, titel, inhalt):
        p = head(f"{titel} | Hinnerk", f"{titel} von Hinnerk – Entrümpelung Hamburg.", path, robots="noindex,follow") + bar()
        if NACHT_UNTER:
            p += held(titel, f"{titel} von Hinnerk – Entrümpelung Hamburg.", "Zur Startseite", "./", "hero", klein=True)
            p += f'<section class="abschnitt"><div class="lesen"><div class="text">{inhalt}</div></div></section>'
        else:
            p += f'<section class="abschnitt"><div class="lesen"><div class="text"><h1 class="seitentitel">{titel}</h1>{inhalt}</div></div></section>'
        write(path, p + fuss())
    seite("impressum.html", "Impressum", f"""<h2>Angaben gemäß § 5 DDG</h2>
<p>Hinnerk – Entrümpelung Hamburg<br>Inhaber: {E(F['inhaber'])}<br>{E(F['strasse'])}<br>{F['plz']} {E(F['ort'])}</p>
<h2>Kontakt</h2><p>{tel}E-Mail: <a href="mailto:{F['email']}">{F['email']}</a></p>
<h2>Verbraucherstreitbeilegung</h2><p>Wir sind nicht bereit und nicht verpflichtet, an Streitbeilegungsverfahren vor einer Verbraucherschlichtungsstelle teilzunehmen.</p>""")
    seite("datenschutz.html", "Datenschutz", f"""<h2>1. Verantwortlicher</h2>
<p>Hinnerk – Entrümpelung Hamburg, Inhaber {E(F['inhaber'])}, {E(F['strasse'])}, {F['plz']} {E(F['ort'])}<br>{tel}E-Mail: <a href="mailto:{F['email']}">{F['email']}</a></p>
<h2>2. Hosting</h2><p>Diese Website wird bei GitHub Pages gehostet, einem Dienst der GitHub Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, USA. Beim Aufruf der Seite verarbeitet GitHub technisch notwendige Daten wie Ihre IP-Adresse, Datum und Uhrzeit des Abrufs sowie Browser-Informationen, um die Seite auszuliefern und vor Angriffen zu schützen. Rechtsgrundlage ist unser berechtigtes Interesse an einer sicheren und zuverlässigen Bereitstellung der Website (Art. 6 Abs. 1 lit. f DSGVO). GitHub ist eine Tochter der Microsoft Corporation; Microsoft ist nach dem EU-US Data Privacy Framework zertifiziert, auf dessen Grundlage Daten in die USA übermittelt werden dürfen.</p>
<h2>3. Schriftarten und Bilder</h2><p>Schriftarten und Bilder dieser Website sind lokal eingebunden. Dafür werden beim Aufruf keine Verbindungen zu Google oder anderen Anbietern aufgebaut.</p>
<h2>4. Anfrageformular, E-Mail und Telefon</h2><p>Das Anfrageformular speichert keine Daten auf dieser Website, sondern öffnet Ihr E-Mail-Programm mit einer vorbereiteten Nachricht. Wenn Sie uns per E-Mail oder Telefon kontaktieren, verarbeiten wir Ihre Angaben (z. B. Name, Telefonnummer, Beschreibung des Auftrags, Wunschtermin), um Ihre Anfrage zu bearbeiten und ein Angebot zu erstellen. Rechtsgrundlage ist die Anbahnung oder Erfüllung eines Vertrags (Art. 6 Abs. 1 lit. b DSGVO). Wir löschen die Daten, wenn sie nicht mehr benötigt werden und keine gesetzlichen Aufbewahrungspflichten bestehen.</p>
{DS_WHATSAPP if F.get("whatsapp") else ""}
<h2>5. Cookies und Besucherzählung</h2><p>Diese Website setzt keine Cookies und verwendet keine Werbedienste.</p><p>Um zu sehen, wie viele Menschen unsere Seite aufrufen und wie oft jemand auf „Anrufen“, „WhatsApp“ oder „E-Mail“ klickt, nutzen wir den Zähldienst GoatCounter (<a href="https://www.goatcounter.com" target="_blank" rel="noopener">goatcounter.com</a>). Dabei werden beim Aufruf einer Seite die Adresse der Seite, die Seite, von der Sie kommen, Browser, Betriebssystem, Bildschirmbreite und das Land übermittelt. Das Land wird aus Ihrer IP-Adresse abgeleitet. GoatCounter speichert diese Angaben nur zusammengefasst als Zählerstände, setzt keine Cookies und legt keine Nutzerprofile an. Rückschlüsse auf Ihre Person sind uns damit nicht möglich. Rechtsgrundlage ist unser berechtigtes Interesse, unser Angebot und die Erreichbarkeit zu verbessern (Art. 6 Abs. 1 lit. f DSGVO). Sie können widersprechen, zum Beispiel indem Sie die Adresse goatcounter.com in Ihrem Browser oder Werbeblocker sperren. Mehr dazu: <a href="https://www.goatcounter.com/help/privacy" target="_blank" rel="noopener">Datenschutz bei GoatCounter</a>.</p>
<h2 id="karte">6. Karte von Google Maps</h2><p>Auf unserer Kontaktseite können Sie eine Karte von Google Maps anzeigen. Die Karte wird erst geladen, wenn Sie auf „Karte laden“ klicken. Erst dann werden Daten wie Ihre IP-Adresse an Google (Google Ireland Limited, Gordon House, Barrow Street, Dublin 4, Irland) übertragen; dabei können Daten auch in die USA übermittelt werden. Rechtsgrundlage ist Ihre Einwilligung durch den Klick (Art. 6 Abs. 1 lit. a DSGVO, § 25 Abs. 1 TDDDG). Mehr dazu: <a href="https://policies.google.com/privacy" target="_blank" rel="noopener">Datenschutzerklärung von Google</a>.</p>
<h2>7. Ihre Rechte</h2><p>Sie haben das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung, Datenübertragbarkeit und Widerspruch. Außerdem können Sie sich bei einer Datenschutz-Aufsichtsbehörde beschweren, in Hamburg beim Hamburgischen Beauftragten für Datenschutz und Informationsfreiheit.</p>""")
    p = head("Seite nicht gefunden | Hinnerk", "Diese Seite gibt es nicht.", "404.html", robots="noindex,follow") + bar()
    p += held("Leer geräumt.", "Diese Seite gibt es nicht (mehr). Zurück zur Startseite oder zu allen Stadtteilen.", "Zur Startseite", "./", "hero", klein=True)
    p += fuss()
    for a, b in (('href="assets/', 'href="/assets/'), ('src="assets/', 'src="/assets/'), ('src="img/', 'src="/img/'),
                 ('href="img/', 'href="/img/'), ('href="favicon', 'href="/favicon'), ('href="logo', 'href="/logo'),
                 ('href="./', 'href="/'), ('href="einsatzgebiet', 'href="/einsatzgebiet'), ('href="impressum', 'href="/impressum'),
                 ('href="datenschutz', 'href="/datenschutz')):
        p = p.replace(a, b)
    for x in [l["slug"] for l in LEIST] + [r["slug"] for r in RAT] + ["ratgeber", "ueber-hinnerk", "kontakt"]:
        p = p.replace(f'href="{x}', f'href="/{x}')
    write("404.html", p)


def sitemap(pfade):
    urls = "".join(f"<url><loc>{BASE}{'' if p == 'index.html' else p}</loc><lastmod>{SEITEN_DATUM.get(p, HEUTE)}</lastmod></url>" for p in pfade)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    bots = ["Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
            "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot", "Applebot-Extended", "DuckAssistBot"]
    r = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
    write("robots.txt", r + f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n")
    write("CNAME", "hinnerk-entruempelung.de\n")
    key = (SRC / "indexnow.key").read_text().strip()
    write(f"{key}.txt", key)
    for g in SRC.glob("google*.html"):
        write(g.name, g.read_text())
    if (SRC / "BingSiteAuth.xml").exists():
        write("BingSiteAuth.xml", (SRC / "BingSiteAuth.xml").read_text())


def bewerten_seite():
    """Kurzlink hinnerk-entruempelung.de/bewerten -> Google-Bewertungsformular (für QR-Karte, WhatsApp, Rechnung)."""
    if not GOOGLE:
        return
    z = E(GOOGLE["bewerten"])
    write("bewerten.html", f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hinnerk bewerten</title><meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0; url={z}">
<link rel="canonical" href="{z}"><link rel="icon" href="/favicon.svg"></head>
<body style="font-family:system-ui,sans-serif;padding:40px;text-align:center"><p>Danke, dass Sie Hinnerk bewerten!</p>
<p><a href="{z}">Weiter zur Bewertung auf Google</a></p></body></html>
""")


def favicon():
    write("favicon.svg", mascot(64).replace('width="64" height="64" aria-hidden="true"', 'xmlns="http://www.w3.org/2000/svg" width="64" height="64"') + "\n")


if __name__ == "__main__":
    if OUT != ROOT:
        for d in ("assets", "img"):
            if (OUT / d).exists():
                shutil.rmtree(OUT / d)
            shutil.copytree(ROOT / d, OUT / d)
        if (ROOT / "logo.png").exists():
            shutil.copy(ROOT / "logo.png", OUT / "logo.png")
    alt_css()
    startseite()
    for l in LEIST:
        leistungsseite(l)
    for r in RAT:
        ratgeberseite(r)
    ratgeber_uebersicht()
    ueber_uns()
    kontakt()
    notfall()
    preise()
    llms_txt()
    for o in ORTE:
        ortsseite(o, [x for x in ORTE if x["bezirk"] == o["bezirk"]])
    for e in BZ:
        bezirksleistung(e)
    for u in UMLAND:
        umlandseite(u)
    bz_pruefen()
    einsatzgebiet()
    rechtliches()
    favicon()
    bewerten_seite()
    pfade = ["index.html"] + [l["slug"] + ".html" for l in LEIST] + ["preise.html", "ratgeber.html", "ueber-hinnerk.html", "kontakt.html", NOTFALL_SLUG + ".html"] + [r["slug"] + ".html" for r in RAT] + ["einsatzgebiet.html"] + [o["slug"] + ".html" for o in ORTE if ort_indexiert(o)] + ([e["slug"] + ".html" for e in BZ] if BEZIRKE_INDEXIEREN else []) + [u["slug"] + ".html" for u in UMLAND]
    sitemap(pfade)
    if OUT == ROOT:
        LASTMOD_DATEI.write_text(json.dumps(LASTMOD, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Fertig: {len(pfade)} Seiten in der Sitemap, Ausgabe: {OUT}")
