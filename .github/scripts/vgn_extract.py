# Zieht den Abschnitt "Zeitliche Beschränkungen" ... bis "Verhalten in Verkehrsmitteln"
# als reinen Text aus der VGN-Seite (Kapitel 5, Fahrradmitnahme).
import sys, re
from html.parser import HTMLParser

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.out = []; s.skip = 0
    def handle_starttag(s, t, a):
        if t in ('script', 'style', 'noscript'): s.skip += 1
        if t in ('p', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'br', 'div', 'tr', 'section'): s.out.append('\n')
    def handle_endtag(s, t):
        if t in ('script', 'style', 'noscript') and s.skip: s.skip -= 1
    def handle_data(s, d):
        if not s.skip: s.out.append(d)

p = P(); p.feed(open(sys.argv[1], encoding='utf-8', errors='replace').read())
t = ''.join(p.out).replace('\xad', '').replace('\xa0', ' ')
lines = [re.sub(r'\s+', ' ', l).strip() for l in t.split('\n')]
t = '\n'.join(l for l in lines if l)
a = t.find('Zeitliche Beschr')
b = t.find('Verhalten in Verkehrsmitteln', a + 1) if a >= 0 else -1
if a < 0 or b < 0:
    sys.exit('Abschnitt "Zeitliche Beschränkungen" nicht gefunden – Seitenaufbau geändert?')
print(t[a:b].strip())
