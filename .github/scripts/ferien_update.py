"""Holt die Ferientermine aller Länder und schreibt sie in index.html
(zwischen den Markierungen).

Quellen:
  - KMK-Ferienkalender (amtlich, aktuelles Schuljahr)  -> kmk.html
  - OpenHolidays-Daten (weitere Schuljahre, CSV)        -> Ordner mit holidays.school.*.csv
    https://github.com/openpotato/openholidaysapi.data (src/de/holidays)
Für ein Schuljahr, das die KMK-Seite enthält, gelten die KMK-Daten.

Aufruf: ferien_update.py index.html kmk.html ohd-ordner
Exit-Code: 0 = index.html geändert, 3 = nichts zu tun, 2 = Fehler
Ausgabe (stdout): kurze Zusammenfassung für das Issue.
"""
import csv
import datetime as dt
import glob
import os
import html as htmlmod
import json
import re
import sys
from html.parser import HTMLParser

LAENDER = [("BW", "Baden-Württemberg"), ("BY", "Bayern"), ("BE", "Berlin"), ("BB", "Brandenburg"),
           ("HB", "Bremen"), ("HH", "Hamburg"), ("HE", "Hessen"), ("MV", "Mecklenburg-Vorpommern"),
           ("NI", "Niedersachsen"), ("NW", "Nordrhein-Westfalen"), ("RP", "Rheinland-Pfalz"),
           ("SL", "Saarland"), ("SN", "Sachsen"), ("ST", "Sachsen-Anhalt"), ("SH", "Schleswig-Holstein"),
           ("TH", "Thüringen")]
NAME2CODE = {n.lower(): k for k, n in LAENDER}
BY_NAMEN = ["Herbstferien", "Weihnachtsferien", "Frühjahrsferien", "Osterferien", "Pfingstferien", "Sommerferien"]


def fehler(text):
    print("FEHLER: " + text)
    sys.exit(2)


class Tabellen(HTMLParser):
    """Sammelt alle Tabellen samt dem Text, der davor steht."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tabellen, self.vortext, self._tab, self._zeile, self._zelle = [], "", None, None, None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._tab = {"vor": self.vortext[-400:], "zeilen": []}
        elif tag == "tr" and self._tab is not None:
            self._zeile = []
        elif tag in ("td", "th") and self._zeile is not None:
            self._zelle = ""
        elif tag == "br" and self._zelle is not None:
            self._zelle += "; "

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._zelle is not None:
            self._zeile.append(re.sub(r"\s+", " ", self._zelle).strip())
            self._zelle = None
        elif tag == "tr" and self._zeile is not None:
            if self._zeile:
                self._tab["zeilen"].append(self._zeile)
            self._zeile = None
        elif tag == "table" and self._tab is not None:
            self.tabellen.append(self._tab)
            self._tab = None

    def handle_data(self, data):
        if self._zelle is not None:
            self._zelle += data
        else:
            self.vortext += data


def lese_kmk(text):
    p = Tabellen()
    p.feed(text)
    stand = re.search(r"Stand[:\s]*(\d{1,2}\.\d{1,2}\.\d{4})", text)
    ergebnisse = []
    for t in p.tabellen:
        sj = re.findall(r"Schuljahr\s*(\d{4})\s*/\s*(\d{4})", t["vor"] + " " + " ".join(" ".join(z) for z in t["zeilen"][:1]))
        if not sj:
            kopf = " ".join(t["zeilen"][0]) if t["zeilen"] else ""
            m = re.search(r"Herbst\s*(\d{4})", kopf)
            if not m:
                continue
            y1 = int(m.group(1))
        else:
            y1 = int(sj[-1][0])
        gd = {}
        for z in t["zeilen"]:
            if len(z) < 7:
                continue
            name = re.sub(r"\(.*?\)|\d|\*", "", z[0]).strip().lower()
            code = NAME2CODE.get(name)
            if not code:
                continue
            segs = []
            for col, zelle in enumerate(z[1:7]):
                for m in re.finditer(r"(\d{1,2})\.(\d{1,2})\.(?:\s*[-–]\s*(\d{1,2})\.(\d{1,2})\.)?", zelle):
                    d1, m1 = int(m.group(1)), int(m.group(2))
                    d2, m2 = (int(m.group(3)), int(m.group(4))) if m.group(3) else (d1, m1)
                    jahr = lambda mo: y1 + 1 if col == 5 or mo < 8 else y1
                    a, b = dt.date(jahr(m1), m1, d1), dt.date(jahr(m2), m2, d2)
                    typ = 2 if col == 3 and m1 <= 2 else col
                    segs.append([typ, a.isoformat(), b.isoformat()])
            gd[code] = segs
        ergebnisse.append((y1, gd))
    return ergebnisse, (stand.group(1) if stand else "")



def pruefe(y1, gd):
    if len(gd) != 16:
        return f"nur {len(gd)} von 16 Ländern erkannt"
    lo, hi = dt.date(y1, 8, 1), dt.date(y1 + 1, 9, 30)
    for k, segs in gd.items():
        if len(segs) < 4:
            return f"{k}: nur {len(segs)} Ferienabschnitte erkannt"
        for t, a, b in segs:
            da, db = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
            if not (lo <= da <= db <= hi):
                return f"{k}: unplausibles Datum {a} – {b}"
    return ""


def ohd_typ(n, a):
    m, d = int(a[5:7]), int(a[8:10])
    if "Sommer" in n: return 5
    if "Herbst" in n: return 0
    if "Weihnacht" in n: return 1
    if any(w in n for w in ("Winter", "Halbjahr", "Fastnacht")): return 2
    if "Oster" in n: return 3
    if "Frühjahr" in n: return 2 if m <= 2 else 3
    if "Pfingst" in n or "Himmelfahrt" in n: return 4
    if m in (8, 9, 10, 11): return 0
    if m == 12 or (m == 1 and d <= 10): return 1
    if m in (1, 2): return 2
    if m in (3, 4): return 3
    if m in (5, 6): return 4
    return 5


def lese_ohd(ordner):
    """Liefert ({schuljahr: {land: [[typ, von, bis], ...]}}, [Bayern-Einträge mit Namen])."""
    jahre, bayern = {}, []
    for f in sorted(glob.glob(os.path.join(ordner, "holidays.school.*.csv"))):
        code = f.split(".")[-2].upper()
        with open(f, encoding="utf-8-sig") as fh:
            for z in csv.reader(fh, delimiter=";"):
                if len(z) < 8 or z[0] == "Id" or z[4] != "School":
                    continue
                if len(z) > 8 and z[8].strip():          # Ausnahmen (z. B. Nordseeinseln)
                    continue
                subs = z[7].split(",")
                if code not in subs and code + "-ABS" not in subs:   # MV: nur allgemeinbildende Schulen
                    continue
                name = re.sub(r"^DE ", "", z[6].split(",EN ")[0]).strip()
                a, b = z[2], z[3] or z[2]
                if code == "BY":
                    bayern.append([a, b, name])
                if "Buß" in name:
                    continue
                t = ohd_typ(name, a)
                y = int(a[:4])
                sj = y - 1 if t == 5 else (y if int(a[5:7]) >= 8 else y - 1)
                jahre.setdefault(sj, {}).setdefault(code, []).append([t, a, b])
    for g in jahre.values():
        for k in g:
            g[k] = sorted({tuple(x) for x in g[k]})
            g[k] = [list(x) for x in g[k]]
    return jahre, bayern


def main():
    index = open(sys.argv[1], encoding="utf-8").read()
    heute = dt.date.today()
    aktuell = heute.year if heute >= dt.date(heute.year, 8, 1) else heute.year - 1
    meldungen = []

    kmk_jahre, stand = {}, ""
    try:
        kmk = htmlmod.unescape(open(sys.argv[2], encoding="utf-8", errors="replace").read())
        tabs, stand = lese_kmk(kmk)
        for y, g in tabs:
            if not pruefe(y, g):
                kmk_jahre[y] = g
        if not kmk_jahre:
            meldungen.append("Hinweis: KMK-Seite enthielt keine lesbare Ferientabelle – bisherige KMK-Daten behalten, weitere Schuljahre aus OpenHolidays.")
    except OSError:
        meldungen.append("Hinweis: KMK-Seite nicht abrufbar – bisherige KMK-Daten behalten, weitere Schuljahre aus OpenHolidays.")

    ohd_jahre, ohd_by = {}, []
    if len(sys.argv) > 3 and os.path.isdir(sys.argv[3]):
        ohd_jahre, ohd_by = lese_ohd(sys.argv[3])
        if not ohd_jahre:
            meldungen.append("Hinweis: OpenHolidays-Daten nicht lesbar.")

    alle = {}
    for y, g in ohd_jahre.items():
        if y >= aktuell - 1 and not pruefe(y, g):
            alle[y] = ("ohd", g)
    for y, g in kmk_jahre.items():
        alle[y] = ("kmk", g)
    if not alle:
        fehler("weder KMK- noch OpenHolidays-Daten brauchbar")

    m = re.search(r"/\*FERIEN-LAENDER\*/(.*?)/\*ENDE-FERIEN-LAENDER\*/", index, re.S)
    mi = re.search(r"/\*FERIEN-LAENDER-INFO\*/(.*?)/\*ENDE-FERIEN-LAENDER-INFO\*/", index, re.S)
    mb = re.search(r"/\*FERIEN-BAYERN\*/(.*?)/\*ENDE-FERIEN-BAYERN\*/", index, re.S)
    if not (m and mi and mb):
        fehler("Markierungen in index.html nicht gefunden")

    alt = json.loads(m.group(1))
    if isinstance(alt, list):      # altes Format (ein Schuljahr)
        alt = {}
    info = json.loads(mi.group(1))
    # amtliches KMK-Schuljahr aus der Datei behalten, wenn die KMK-Seite diesmal nicht lesbar war
    kalt = info.get("kmk")
    if kalt and kalt in alt and int(kalt[:4]) not in kmk_jahre and int(kalt[:4]) in alle:
        alle[int(kalt[:4])] = ("kmk", {g["k"]: g["s"] for g in alt[kalt]})
    neu = {}
    for y in sorted(alle):
        sj = f"{y}/{y + 1}"
        neu[sj] = [{"k": k, "n": n, "s": sorted(alle[y][1][k])} for k, n in LAENDER]
    # ältere, bereits vorhandene Schuljahre (ab Vorjahr) behalten, falls die Quellen sie nicht mehr liefern
    for sj, g in alt.items():
        if sj not in neu and int(sj[:4]) >= aktuell - 1:
            neu[sj] = g
    neu = dict(sorted(neu.items()))

    geaendert = []
    for sj in neu:
        if sj not in alt:
            geaendert.append(f"Neues Schuljahr {sj} ({'KMK' if alle.get(int(sj[:4]), ('alt',))[0] == 'kmk' else 'OpenHolidays'})")
        elif alt[sj] != neu[sj]:
            geaendert.append(f"Schuljahr {sj} geändert")
    for sj in alt:
        if sj not in neu:
            geaendert.append(f"Schuljahr {sj} entfernt (abgelaufen)")
    kmk_sj = [f"{y}/{y + 1}" for y in sorted(kmk_jahre)]
    if kmk_sj and info.get("kmk") != kmk_sj[-1]:
        info["kmk"] = kmk_sj[-1]
    if stand and info.get("stand") != stand:
        info["stand"] = stand
    info.pop("sj", None)

    # Bayern-Liste ergänzen (nur neue Abschnitte, nichts löschen)
    # Einträge: [von, bis, 'Name'] (amtlich) oder [von, bis, 'Name', 'o'] (aus OpenHolidays, vorläufig)
    fer = [[int(a), int(b), n, q] for a, b, n, q in re.findall(r"\[\s*(\d{8})\s*,\s*(\d{8})\s*,\s*'([^']*)'\s*(?:,\s*'(o)'\s*)?\]", mb.group(1))]
    starts = {f[0] for f in fer}
    neu_by = []
    kand = []
    for y, g in kmk_jahre.items():
        for t, a, b in g["BY"]:
            kand.append([a, b, "Frühjahrsferien" if t == 2 else BY_NAMEN[t], ""])
        kand.append([bettag(y).isoformat()] * 2 + ["Buß- und Bettag", ""])
    kand += [x + ["" if "Buß" in x[2] else "o"] for x in ohd_by if x[0] >= f"{aktuell - 1}-08-01"]
    for a, b, name, q in sorted(kand, key=lambda k: (k[0], k[3])):
        ka, kb = int(a.replace("-", "")), int(b.replace("-", ""))
        if ka not in starts:
            fer.append([ka, kb, name, q]); starts.add(ka); neu_by.append(f"{name} {a}" + (f" – {b}" if b != a else "") + (" (vorläufig)" if q else ""))
        elif not q:
            for f in fer:
                if f[0] == ka and f[3]:
                    f[1], f[2], f[3] = kb, name, ""; neu_by.append(f"{name} {a} jetzt amtlich (KMK)")
    if neu_by:
        geaendert.append("Bayern ergänzt: " + "; ".join(neu_by))

    # Abgleich-Datum nur setzen, wenn alle Quellen gelesen werden konnten
    if not meldungen:
        info["abgleich"] = heute.strftime("%d.%m.%Y")
    info_alt = json.loads(mi.group(1))
    if not geaendert and info == info_alt:
        print(f"Keine Änderung (Schuljahre {', '.join(neu)}).")
        for x in meldungen:
            print(x)
        sys.exit(3)
    nur_datum = not geaendert and {k: v for k, v in info.items() if k != "abgleich"} == {k: v for k, v in info_alt.items() if k != "abgleich"}

    fer.sort()
    index = index[:mb.start(1)] + "[" + ",".join(f"[{a},{b},'{n}'" + (",'o'" if q else "") + "]" for a, b, n, q in fer) + "]" + index[mb.end(1):]
    m = re.search(r"/\*FERIEN-LAENDER\*/(.*?)/\*ENDE-FERIEN-LAENDER\*/", index, re.S)
    index = index[:m.start(1)] + json.dumps(neu, ensure_ascii=False, separators=(",", ":")) + index[m.end(1):]
    mi = re.search(r"/\*FERIEN-LAENDER-INFO\*/(.*?)/\*ENDE-FERIEN-LAENDER-INFO\*/", index, re.S)
    index = index[:mi.start(1)] + json.dumps(info, ensure_ascii=False, separators=(",", ":")) + index[mi.end(1):]
    open(sys.argv[1], "w", encoding="utf-8").write(index)
    if nur_datum:
        print(f"Keine Änderung der Termine (Schuljahre {', '.join(neu)}) – Abgleich-Datum auf {info['abgleich']} gesetzt.")
        sys.exit(4)
    print("\n".join("- " + g for g in (geaendert or ["Quellenangaben aktualisiert"])))
    for x in meldungen:
        print(x)
    sys.exit(0)


def bettag(jahr):
    d = dt.date(jahr, 11, 22)
    while d.weekday() != 2:
        d -= dt.timedelta(days=1)
    return d


main()
