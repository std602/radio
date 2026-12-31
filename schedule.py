"""Collect the weekly programme grids published by PBS Taiwan."""
import concurrent.futures
import html
import json
import re
import subprocess
from pathlib import Path

ROOT = "https://www.pbs.npa.gov.tw"
STATIONS = "TNS PBS TPS TCS KSS ELS HLS TTS".split()


def fetch(path):
    return subprocess.check_output([
        "curl", "-fsSL", "--max-time", "35", "--retry", "2",
        ROOT + html.unescape(path).replace(" ", "")
    ]).decode()


def day_grid(path):
    page = fetch(path)
    fields = re.findall(r'<p class="text0[123]">([^<]*)</p>', page)
    rows = []
    for i in range(0, len(fields), 3):
        time, title, host = [html.unescape(s.partition("：")[2]).strip()
                             for s in fields[i:i+3]]
        if not re.fullmatch(r"(?:[01]?\d|2[0-3]):[0-5]\d", time) or not title:
            raise ValueError(fields[i:i+3])
        rows.append([time.zfill(5), title, host])
    if len(rows) < 2 or len(set(r[0] for r in rows)) != len(rows):
        raise ValueError((path, rows))
    return sorted(rows)


def station(code):
    path = links[code].replace("isCount=Y", "isCount=N")
    days = [day_grid(path.replace("&stationSerno", f"&day={day}&stationSerno"))
            for day in range(1, 8)]
    print(code, sum(map(len, days)), flush=True)
    return days


if __name__ == "__main__":
    listing = fetch("/ch/app/programList/list?module=programlist&id=18112")
    links = {code: path for path, code in re.findall(
        r'href="(/ch/app/programList/detail[^"]+)".*?live/index.html\?name=(\w+)', listing, re.S)}
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        grids = dict(zip(STATIONS, pool.map(station, STATIONS)))
    Path("schedule.json").write_text(json.dumps(grids, ensure_ascii=False) + "\n")
