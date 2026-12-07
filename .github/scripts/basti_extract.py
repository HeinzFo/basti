# Zieht den Abschnitt "Die Gültigkeit des BaSTi (R)-Tickets" (Ausnahmen, Strecken, Zeiten)
# als reinen Text aus der Seite von Bahnland Bayern.
#   python3 basti_extract.py seite.html abschnitt.txt strecken.txt
# abschnitt.txt: kompletter Abschnitt (für den Vergleich)
# strecken.txt:  nur die Linien, auf denen das Ticket nicht gilt (eine pro Zeile)
import sys, re
from html.parser import HTMLParser

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.out = []; s.skip = 0
    def handle_starttag(s, t, a):
        if t in ('script', 'style', 'noscript'): s.skip += 1
        if t in ('p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'br', 'div', 'tr', 'section', 'ul', 'ol'): s.out.append('\n')
    def handle_endtag(s, t):
        if t in ('script', 'style', 'noscript') and s.skip: s.skip -= 1
        if t in ('p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'div', 'strong', 'b'): s.out.append('\n')
    def handle_data(s, d):
        if not s.skip: s.out.append(d)

p = P(); p.feed(open(sys.argv[1], encoding='utf-8', errors='replace').read())
t = ''.join(p.out).replace('\xad', '').replace('\xa0', ' ')
lines = [re.sub(r'\s+', ' ', l).strip() for l in t.split('\n')]
lines = [l for l in lines if l]
a = next((i for i, l in enumerate(lines) if 'Gültigkeit des BaSTi' in l), -1)
b = next((i for i, l in enumerate(lines) if i > a and l.startswith('Regeln zur Mitnahme')), -1) if a >= 0 else -1
if a < 0 or b < 0:
    sys.exit('Abschnitt "Die Gültigkeit des BaSTi (R)-Tickets" nicht gefunden – Seitenaufbau geändert?')
sec = lines[a:b]
strecken = [l for l in sec if re.match(r'^(RE|RB|IRE|MEX|S)\s?\d+\b', l)]
if not strecken:
    sys.exit('Keine Streckenliste im Abschnitt gefunden – Seitenaufbau geändert?')
open(sys.argv[2], 'w', encoding='utf-8').write('\n'.join(sec) + '\n')
open(sys.argv[3], 'w', encoding='utf-8').write('\n'.join(strecken) + '\n')
print('\n'.join(sec))
