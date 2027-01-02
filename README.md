# Hinnerk – Entrümpelung Hamburg

Website für hinnerk-entruempelung.de (statisches HTML, GitHub Pages).

- Daten: `src/site.json` (Firma, Google-Bewertung, Kundenstimmen, Versprechen), `src/leistungen.json` (21 Leistungen), `src/ratgeber.json` (32 Ratgeber, je mit `quellen`), `src/stadtteile.json` (99 Hamburger Stadtteile, recherchiert mit Quellen), `src/bezirke/`, `src/umland/`
- Bauen: `python3 src/build.py` (schreibt ins Hauptverzeichnis) oder `python3 src/build.py --out DIR` für eine Vorschau
- Branch `main` = live (erst nach Freigabe durch Talal). Arbeiten auf Branch `vorschau`.
- Adresse seit 05.12.2026: Gerstenkamp 1A, 22081 Hamburg (Barmbek-Süd), wie im Google-Profil (Talal: „die echte Adresse für alles“). Steht nur in `src/site.json`.
- Preise seit 05.12.2026: Keller 190, 1-Zi 300, 2-Zi 450, 3-Zi 650, 4-Zi 850, Haus 1.000, Messie 790, Sperrmüll 129 €. Talal: „immer billige Preise“.
- Schriften lokal (Figtree), keine Cookies, Formular öffnet E-Mail, WhatsApp-Knopf über `firma.whatsapp`.
- Besucherzähler seit 08.12.2026: GoatCounter (hinnerk-entruempelung.goatcounter.com, gleicher Login wie die T&A-Zähler), Skript lokal als `goatcounter-count.js`, eingebunden in `head()` in `src/build.py` zwischen `<!--gc-->` und `<!--/gc-->` (zählt auch Klicks auf Telefon, WhatsApp, E-Mail). Der Block zählt nicht als Inhaltsänderung für lastmod. Datenschutz Abschnitt 5 beschreibt ihn.

## Wichtige Einstellungen
- **Unterseiten im Design der Startseite (seit 28.12.2026):** Kopf mit dem Haus bei Nacht (Stockwerk je Leistung in `ETAGE_FUER` in `src/build.py`), danach die bisherigen Inhalte in `<div class="alt">`. `assets/nacht/alt.css` wird beim Bauen automatisch aus `assets/site.css` erzeugt (nicht von Hand ändern), eigene Regeln für Unterseiten in `assets/nacht/unter.css` und `unter.js`. Schalter: `NACHT_UNTER` in `src/build.py`.
- **Startseite „Haus bei Nacht“ (seit 28.12.2026):** 3D-Haus mit Räumen zum Anklicken. Dateien in `assets/nacht/` (Vorlage aus Talals Artifact). `e1.css`, `e1.js` und `haus/` nicht bearbeiten, eigene Änderungen nur in `assets/nacht/hinnerk.css` und `assets/nacht/tipp.js` (gelbe Punkte am Haus, Hinweiszeile). Inhalt in `startseite()` in `src/build.py`, Nummer, Preise, Leistungen, Stadtteile, Fragen, Ratgeber und Bewertung kommen aus `site.json`/`build.py`. Die Startseite lädt nicht `assets/site.css`/`site.js`.
- 24/7-Notdienst seit 20.12.2026 (Talal: „Seite für Notfalltermine 24/7“, „bei Notfall immer rot“): Seite `notfall-entruempelung-hamburg.html` (Funktion `notfall()` in `src/build.py`) und rotes Zeichen `nd-badge` oben rechts im Startbild. Rot (`--rot`) nur für Notfall-Elemente. Offen bei Talal: Notfall-Zuschlag ja/nein; Öffnungszeiten (Website/Google) bleiben Mo–Sa 8–20, bis Talal etwas anderes sagt.
- SEO-Plan Phase 1 seit 18.12.2026 (Talal: „jetzt absofort“; Plan: https://claude.ai/artifact/TzQjpuETfXfkXQX2W8WL7J): Nur Stadtteile in `src/index_orte.json` sind indexierbar (Stadtteile mit Google-Impressionen laut Search Console, 90 Tage bis 16.12.2026, plus Barmbek). Die übrigen Stadtteilseiten bleiben online (noindex,follow, nicht in der Sitemap) und kommen in Wellen zurück, sobald sie mindestens 3 praktische Ortsinfos haben – dann Slug in `src/index_orte.json` eintragen. Jede Seite zeigt oben die Google-Sterne mit Anzahl (`google.anzahl` in `src/site.json`, nur die öffentlich sichtbare Zahl eintragen) und den Knopf „Fotos per WhatsApp“.
- Adresse: `firma.strasse`, `firma.plz`, `firma.stadtteil` (der Stadtteil steht auch in Über-uns, Startseiten-Beschreibung und llms.txt).
- Google-Bewertung: `google.sterne`, `google.anzahl` (leer = keine Zahl anzeigen), `google.profil`, `google.bewerten`. Kurzlink `/bewerten` leitet zum Bewertungsformular (für QR-Karte und WhatsApp).
- Richtpreise: `PREISE` und `L_PREIS` in `src/build.py` (Startbild, Preisseite, Rechner, Leistungsseiten).
- **Platzhalter für Preise und Google-Zahlen (seit 02.01.2027):** In `src/ratgeber.json` und `START_FAQ` stehen `{{keller}}`, `{{z1}}`–`{{z4}}`, `{{haus}}`, `{{messie}}`, `{{sperrmuell}}`, `{{PREISTABELLE}}`, `{{sterne}}`, `{{anzahl}}`, `{{profil}}`, `{{stadtteil}}`. Die Werte kommen aus `PREISE` und `site.json`. Ältere Texte in `leistungen.json` und `bezirke/` nennen Preise noch fest.
- Preisvergleich im Ratgeber `guenstige-entruempelung-hamburg.html`: eigene Auswertung öffentlicher Ab-Preise von 11 Hamburger Anbietern, Stand 02.01.2027. Etwa alle 3 Monate neu prüfen und das Datum im Text ändern.
- `src/lastmod.json` merkt sich pro Seite das Datum der letzten echten Inhaltsänderung (Sitemap-lastmod, dateModified der Ratgeber). Mit committen.
- Titel über 62 Zeichen verlieren automatisch den Anhang „| Hinnerk“, Beschreibungen werden auf ca. 158 Zeichen gekürzt.

## Nach dem Livegang
- Geänderte Seiten per IndexNow melden (Schlüssel in `src/indexnow.key`) – geht an Bing, Yandex u. a.
- Google Search Console: URL-Property `https://hinnerk-entruempelung.de/` liegt im Google-Konto authuser=0 (nicht im Hinnerk-Profil-Konto). Sitemap dort eingereicht. Indexierungs-Anträge: ca. 10 pro Tag, das Kontingent teilt sich das Konto mit anderen Projekten.
- Stand 05.12.2026: 12 Seiten indexiert, 73 „Gecrawlt – nicht indexiert“, 71 „Gefunden – nicht indexiert“; 90 Tage: 20 Klicks, 1.140 Impressionen, Ø Position 52,7; externe Links: nur ta-abriss-hamburg.de (dort inzwischen entfernt).
