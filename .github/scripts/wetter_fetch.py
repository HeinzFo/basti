# Holt das aktuelle Wetter (Deutscher Wetterdienst, über Bright Sky) für einige bayerische Städte
# und schreibt es als kleine JSON-Datei. Aufruf: python3 wetter_fetch.py ausgabe.json
import json, sys, time, urllib.request
from datetime import datetime, timezone

ORTE = [
    ("muc", "München", 48.137, 11.575), ("nue", "Nürnberg", 49.452, 11.077),
    ("aug", "Augsburg", 48.371, 10.898), ("rgb", "Regensburg", 49.013, 12.101),
    ("wue", "Würzburg", 49.791, 9.953), ("ing", "Ingolstadt", 48.763, 11.425),
    ("bam", "Bamberg", 49.898, 10.902), ("bay", "Bayreuth", 49.948, 11.578),
    ("pas", "Passau", 48.574, 13.461), ("kem", "Kempten", 47.726, 10.315),
    ("ros", "Rosenheim", 47.857, 12.118), ("hof", "Hof", 50.313, 11.912),
    ("ans", "Ansbach", 49.300, 10.572), ("lan", "Landshut", 48.537, 12.152),
]
out = {"stand": datetime.now(timezone.utc).isoformat(timespec="minutes"),
       "quelle": "Deutscher Wetterdienst (über Bright Sky)", "orte": {}}
fehler = 0
for key, name, lat, lon in ORTE:
    url = f"https://api.brightsky.dev/current_weather?lat={lat}&lon={lon}&tz=Europe/Berlin"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "heinzfo.github.io/basti (stuendliche Wetteranzeige)"})
        w = json.load(urllib.request.urlopen(req, timeout=30))["weather"]
        out["orte"][key] = {
            "name": name, "lat": lat, "lon": lon,
            "icon": w.get("icon"), "cond": w.get("condition"),
            "temp": w.get("temperature"), "wolken": w.get("cloud_cover"),
            "regen": w.get("precipitation_60"), "wind": w.get("wind_speed_10"),
            "zeit": w.get("timestamp"),
        }
    except Exception as e:
        fehler += 1
        print("Fehler bei", name, e, file=sys.stderr)
    time.sleep(0.5)
if not out["orte"]:
    sys.exit("Keine Wetterdaten erhalten.")
json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(f"{len(out['orte'])} Orte gespeichert, {fehler} Fehler")
