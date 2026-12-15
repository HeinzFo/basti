"""Prüft, wie lange die in index.html hinterlegten Ferientermine noch reichen.

Die Daten stehen in index.html zwischen festen Markierungen:
  /*FERIEN-BAYERN*/ ... /*ENDE-FERIEN-BAYERN*/
  /*FERIEN-LAENDER*/ ... /*ENDE-FERIEN-LAENDER*/

Ausgabe pro Datenbestand: "name;letzter_tag;tage_rest"
Fehlt ein Bestand: "FEHLER;Beschreibung;"
"""
import datetime as dt
import re
import sys

html = open(sys.argv[1], encoding="utf-8").read()
heute = dt.date.today()


def block(name):
    m = re.search(r"/\*" + name + r"\*/(.*?)/\*ENDE-" + name + r"\*/", html, re.S)
    return m.group(1) if m else None


def ausgabe(name, tag):
    print(f"{name};{tag.strftime('%d.%m.%Y')};{(tag - heute).days}")


# Bayern: [[20250801,20250915,'Sommerferien'],...]
b = block("FERIEN-BAYERN")
enden = [int(e) for e in re.findall(r"\[\s*\d{8}\s*,\s*(\d{8})", b)] if b else []
if enden:
    e = str(max(enden))
    ausgabe("Bayern (Kalender und Ferienleiste)", dt.date(int(e[:4]), int(e[4:6]), int(e[6:])))
else:
    print("FEHLER;Ferien Bayern (Markierung FERIEN-BAYERN) nicht gefunden oder leer;")

# Alle Länder: [{"k":"BW",...,"s":[[0,"2026-10-26","2026-10-30"],...]}]
l = block("FERIEN-LAENDER")
tage = re.findall(r'"(\d{4})-(\d{2})-(\d{2})"', l) if l else []
if tage:
    ausgabe("Alle Bundesländer (Tabelle und Diagramm)",
            max(dt.date(int(y), int(mo), int(d)) for y, mo, d in tage))
else:
    print("FEHLER;Ferien aller Länder (Markierung FERIEN-LAENDER) nicht gefunden oder leer;")
