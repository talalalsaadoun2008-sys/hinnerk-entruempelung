# Hinnerk – Entrümpelung Hamburg

Website für hinnerk-entruempelung.de (statisches HTML, GitHub Pages).

- Daten: `src/site.json` (Firma, Google-Bewertung, Kundenstimmen, Versprechen), `src/leistungen.json` (21 Leistungen), `src/ratgeber.json` (32 Ratgeber, je mit `quellen`), `src/stadtteile.json` (99 Hamburger Stadtteile, recherchiert mit Quellen), `src/bezirke/`, `src/umland/`
- Bauen: `python3 src/build.py` (schreibt ins Hauptverzeichnis) oder `python3 src/build.py --out DIR` für eine Vorschau
- Branch `main` = live (erst nach Freigabe durch Talal). Arbeiten auf Branch `vorschau`.
- Branch `adresse-gerstenkamp`: fertiger Adresswechsel auf Gerstenkamp 1A, 22081 Hamburg (Barmbek-Süd) – nur nach Talals Ja übernehmen.
- Schriften lokal (Figtree), keine Cookies, Formular öffnet E-Mail, WhatsApp-Knopf über `firma.whatsapp`.

## Wichtige Einstellungen
- Adresse: `firma.strasse`, `firma.plz`, `firma.stadtteil` (der Stadtteil steht auch in Über-uns, Startseiten-Beschreibung und llms.txt).
- Google-Bewertung: `google.sterne`, `google.anzahl` (leer = keine Zahl anzeigen), `google.profil`, `google.bewerten`. Kurzlink `/bewerten` leitet zum Bewertungsformular (für QR-Karte und WhatsApp).
- Richtpreise: `PREISE` und `L_PREIS` in `src/build.py` (Startbild, Preisseite, Rechner, Leistungsseiten).
- `src/lastmod.json` merkt sich pro Seite das Datum der letzten echten Inhaltsänderung (Sitemap-lastmod, dateModified der Ratgeber). Mit committen.
- Titel über 62 Zeichen verlieren automatisch den Anhang „| Hinnerk“, Beschreibungen werden auf ca. 158 Zeichen gekürzt.

## Nach dem Livegang
- Geänderte Seiten per IndexNow melden (Schlüssel in `src/indexnow.key`) – geht an Bing, Yandex u. a.
- Google Search Console: Konto noch klären (nicht im Hinnerk-Google-Konto).
