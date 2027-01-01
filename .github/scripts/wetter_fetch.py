# Holt das aktuelle Wetter für einige bayerische Städte und schreibt es als kleine JSON-Datei.
# Quelle 1: Open-Meteo mit dem DWD-Modell ICON (alle 15 Minuten, erkennt Schnee/Regen zuverlässig)
# Quelle 2 (Ersatz je Ort): Deutscher Wetterdienst über Bright Sky (Messstationen)
# Aufruf: python3 wetter_fetch.py ausgabe.json
import json, sys, time, urllib.request
from datetime import datetime, timezone, timedelta

ORTE = [
    ("muc", "München", 48.137, 11.575), ("nue", "Nürnberg", 49.452, 11.077),
    ("aug", "Augsburg", 48.371, 10.898), ("rgb", "Regensburg", 49.013, 12.101),
    ("wue", "Würzburg", 49.791, 9.953), ("ing", "Ingolstadt", 48.763, 11.425),
    ("swf", "Schweinfurt", 50.049, 10.221),
    ("bam", "Bamberg", 49.898, 10.902), ("bay", "Bayreuth", 49.948, 11.578),
    ("pas", "Passau", 48.574, 13.461), ("kem", "Kempten", 47.726, 10.315),
    ("ros", "Rosenheim", 47.857, 12.118), ("hof", "Hof", 50.313, 11.912),
    ("ans", "Ansbach", 49.300, 10.572), ("lan", "Landshut", 48.537, 12.152),
    ("str", "Straubing", 48.881, 12.573),
]
UA = {"User-Agent": "heinzfo.github.io/basti (Wetteranzeige, alle 30 Minuten)"}


def hole(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


def wmo_icon(code, tag, wind):
    """WMO-Wettercode (Open-Meteo) -> Symbolname wie bei Bright Sky."""
    c = int(code)
    if c in (95, 96, 99):
        return "thunderstorm"
    if c in (71, 73, 75, 77, 85, 86):
        return "snow"
    if c in (56, 57, 66, 67):
        return "sleet"
    if 51 <= c <= 67 or 80 <= c <= 82:
        return "rain"
    if c in (45, 48):
        return "fog"
    if c <= 2 and wind is not None and wind >= 45:
        return "wind"
    if c <= 1:
        return "clear-day" if tag else "clear-night"
    if c == 2:
        return "partly-cloudy-day" if tag else "partly-cloudy-night"
    return "wind" if (wind or 0) >= 45 else "cloudy"


def open_meteo():
    lat = ",".join(str(o[2]) for o in ORTE)
    lon = ",".join(str(o[3]) for o in ORTE)
    url = ("https://api.open-meteo.com/v1/forecast?latitude=" + lat + "&longitude=" + lon +
           "&current=temperature_2m,weather_code,cloud_cover,precipitation,wind_speed_10m,is_day"
           "&models=icon_seamless&timezone=Europe%2FBerlin")
    res = hole(url)
    if isinstance(res, dict):
        res = [res]
    erg = {}
    for (key, name, la, lo), r in zip(ORTE, res):
        c = r["current"]
        tz = timezone(timedelta(seconds=r.get("utc_offset_seconds", 0)))
        zeit = datetime.fromisoformat(c["time"]).replace(tzinfo=tz).isoformat()
        erg[key] = {
            "name": name, "lat": la, "lon": lo,
            "icon": wmo_icon(c["weather_code"], c.get("is_day", 1), c.get("wind_speed_10m")),
            "wmo": c["weather_code"], "temp": c.get("temperature_2m"), "wolken": c.get("cloud_cover"),
            # Niederschlag der letzten 15 Minuten -> grob auf mm/h hochgerechnet (Stärke der Animation)
            "regen": round((c.get("precipitation") or 0) * 4, 1),
            "wind": c.get("wind_speed_10m"), "zeit": zeit, "src": "om",
        }
    return erg


def bright_sky(key, name, lat, lon):
    w = hole(f"https://api.brightsky.dev/current_weather?lat={lat}&lon={lon}&tz=Europe/Berlin")["weather"]
    return {
        "name": name, "lat": lat, "lon": lon,
        "icon": w.get("icon"), "cond": w.get("condition"),
        "temp": w.get("temperature"), "wolken": w.get("cloud_cover"),
        "regen": w.get("precipitation_60"), "wind": w.get("wind_speed_10"),
        "zeit": w.get("timestamp"), "src": "bs",
    }


out = {"stand": datetime.now(timezone.utc).isoformat(timespec="minutes"),
       "quelle": "Open-Meteo (DWD ICON), Ersatz: DWD über Bright Sky", "orte": {}}
try:
    out["orte"] = open_meteo()
    print(f"Open-Meteo: {len(out['orte'])} Orte")
except Exception as e:
    print("::warning::Open-Meteo nicht erreichbar:", e)

# Plausibilitätsprüfung: Das Modell meldet manchmal leichten Regen/Niesel, obwohl es trocken ist.
# Messen die DWD-Stationen (Bright Sky) gerade keinen Niederschlag (30 min nichts, oder 'trocken' und 10 min nichts) und ist auch
# der Modell-Niederschlag der letzten 15 Minuten nur minimal (<= 0,1 mm), wird statt Regen/Schnee
# die Bewölkung angezeigt. Ist Bright Sky nicht erreichbar, bleibt der Modellwert unverändert.
NIEDER = ("rain", "sleet", "snow", "thunderstorm")


def wolken_icon(o, tag):
    w = o.get("wolken")
    if w is None or w >= 70:
        return "cloudy"
    if w >= 25:
        return "partly-cloudy-day" if tag else "partly-cloudy-night"
    return "clear-day" if tag else "clear-night"


korr = 0
for key, name, lat, lon in ORTE:
    o = out["orte"].get(key)
    if not o or o.get("src") != "om" or o.get("icon") not in NIEDER or o.get("icon") == "thunderstorm":
        continue
    if (o.get("regen") or 0) > 0.4:
        continue
    try:
        w = hole(f"https://api.brightsky.dev/current_weather?lat={lat}&lon={lon}&tz=Europe/Berlin")["weather"]
    except Exception as e:
        print("Bright-Sky-Prüfung nicht möglich für", name, e, file=sys.stderr)
        continue
    p10, p30, p60 = w.get("precipitation_10"), w.get("precipitation_30"), w.get("precipitation_60")
    print(f"Prüfung {name}: Modell {o['icon']} {o.get('regen')} mm/h | Station {w.get('condition')}, {p10}/{p30}/{p60} mm in 10/30/60 min, Quelle {w.get('source_id')}")
    # entscheidend ist der gerade gemessene Niederschlag: in 30 min nichts, oder Station meldet
    # "trocken" und in den letzten 10 min nichts (ein Schauer vor einer Stunde zählt nicht mehr)
    jetzt_trocken = (p30 == 0) or (w.get("condition") == "dry" and (p10 or 0) == 0) or (p30 is None and p60 == 0)
    if jetzt_trocken:
        tag = not str(w.get("icon", "")).endswith("night")
        print(f"{name}: Modell {o['icon']} (wmo {o.get('wmo')}, {o.get('regen')} mm/h), Station gerade trocken -> Bewölkung")
        o["icon"] = wolken_icon(o, tag)
        o["regen"] = 0
        o["pruef"] = "station-trocken"
        korr += 1
    time.sleep(0.3)
if korr:
    print(f"{korr} Orte auf 'trocken' korrigiert")

fehler = 0
for key, name, lat, lon in ORTE:
    if key in out["orte"]:
        continue
    try:
        out["orte"][key] = bright_sky(key, name, lat, lon)
    except Exception as e:
        fehler += 1
        print("Fehler bei", name, e, file=sys.stderr)
    time.sleep(0.5)

if not out["orte"]:
    # beide Dienste gestört: kein Fehler-Lauf (keine Mails), alter Stand im Zweig "wetter" bleibt
    print("::warning::Keine Wetterdaten erhalten – alter Stand bleibt.")
    sys.exit(0)
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(out['orte'])} Orte gespeichert, {fehler} Fehler")
