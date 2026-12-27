"""Search expansions only. Do not use generated strings as identity evidence."""

import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

from .treekit.dates import parse_date


def region(code):
    if not re.fullmatch("[a-z]{2,8}", code):
        raise ValueError("Invalid region code")
    return json.loads(
        (Path(__file__).resolve().parents[1] / "regions" / f"{code}.json").read_text(
            "utf8"
        )
    )


def norm(s):
    s = unicodedata.normalize("NFKD", s.casefold())
    s = "".join(c for c in s if not unicodedata.combining(c) and c != "ـ")
    return " ".join(re.sub(r"[\W_]+", " ", s.replace("ى", "ي")).split())


AR = dict(
    zip(
        "ابتثجحخدذرزسشصضطظعغفقكلمنهويءةپگ",
        "a b t th j h kh d dh r z s ch s d t z ʿ gh f q k l m n h w y ʾ a p g".split(),
    )
)
TF = dict(
    zip(
        "ⴰⴱⴳⴷⴹⴻⴼⴽⵀⵃⵄⵅⵇⵉⵊⵍⵎⵏⵓⵔⵕⵖⵙⵚⵛⵜⵟⵡⵢⵣⵥⵯ",
        "a b g d ḍ e f k h ḥ ɛ x q i j l m n u r ṛ ɣ s ṣ c t ṭ w y z ẓ ʷ".split(),
    )
)
LAT = dict(
    zip("abcdefghijklmnopqrstuvwxyz", "ابتدافغه يجكلمنوبقرستوفوكس يز".replace(" ", ""))
)
LAT.update(
    dict(
        ch="ش",
        sh="ش",
        kh="خ",
        gh="غ",
        ou="و",
        th="ث",
        dh="ذ",
        c="ك",
        x="كس",
        y="ي",
        z="ز",
    )
)


def transliterate(s):
    s = norm(s)
    if re.search("[ء-يⴰ-⵿]", s):
        return "".join(AR.get(c, TF.get(c, c)) for c in s)
    return re.sub("ch|sh|kh|gh|ou|th|dh|[a-z]", lambda m: LAT[m[0]], s)


def variants(name, pack):
    out = [name]
    n = norm(name)
    for group in pack["names"]:
        for spelling in sorted(group, key=len, reverse=True):
            match = re.search(r"(?<!\w)" + re.escape(norm(spelling)) + r"(?!\w)", n)
            if match:
                out.extend(n[: match.start()] + v + n[match.end() :] for v in group)
                break
    for a, b in [
        ("el ", "al "),
        ("ben ", "ibn "),
        ("ou", "u"),
        ("ch", "sh"),
        ("ولد ", "ould "),
        ("ait ", "ayt "),
    ]:
        if a in n:
            out.append(n.replace(a, b))
    words = n.split()
    for script in ("[a-z]", "[ء-ي]"):
        converted = []
        for word in words:
            choices = [
                v
                for g in pack["names"]
                if word in map(norm, g)
                for v in g
                if re.search(script, v.lower())
            ]
            converted.append(
                choices[0]
                if choices
                else word
                if re.search(script, word)
                else transliterate(word)
            )
        out.append(" ".join(converted))
    out.extend([n, transliterate(name)])
    return list(dict.fromkeys(v for v in out if v))


def structure(name):
    return [
        (word, role)
        for word in norm(name).split()
        for role, markers in {
            "possible nasab": "بن ابن بنت ولد بنو ben bin ibn bint bent ould",
            "possible kunya": "ابو ام abu abou oum",
            "possible collective": "ايت بني ait ayt beni",
        }.items()
        if word in markers.split()
    ] + [
        (w, "possible nisba")
        for w in name.split()
        if w.startswith("ال") and w.endswith("ي")
    ]


def nasab(name):
    """Split only explicit markers, retaining phrases such as عبد الله intact."""
    parts = re.split(
        r"(?i)(?<!\S)(بن|ابن|بنت|ولد|ben|bin|ibn|bint|bent|ould)(?!\S)", name
    )
    return [
        dict(marker=parts[i - 1] if i else "", phrase=parts[i].strip())
        for i in range(0, len(parts), 2)
        if parts[i].strip()
    ]


def place(value, pack):
    return next(
        (r for r in pack["places"] if norm(value) in map(norm, [r[0], *r[3:]])), None
    )


def jurisdiction(town, date, pack):
    row = place(town, pack)
    if not row:
        return "Check historical district and custodian manually"
    when = parse_date(date)
    lo = when.earliest.year if when and when.earliest else 0
    hi = when.latest.year if when and when.latest else 9999
    zone = pack.get("zones", {}).get(
        row[0], pack.get("default_zone", "Verify jurisdiction")
    )
    routes = []
    for start, end, label in pack.get("local_periods", {}).get(row[0], pack["periods"]):
        if lo <= end and hi >= start:
            routes.append(label.replace("{zone}", zone))
    return routes


def hijri(y, m, d):
    """Tabular civil calendar. Observational dates can differ by more than a day."""
    leap = (11 * y + 14) % 30 < 11
    if (
        y < 1
        or not 1 <= m <= 12
        or not 1 <= d <= 29 + int(m % 2 == 1 or (m == 12 and leap))
    ):
        raise ValueError("Invalid civil Hijri date")
    delta = (y - 1) * 354 + (3 + 11 * y) // 30 + (59 * (m - 1) + 1) // 2 + d - 1
    center = dt.date(622, 7, 19) + dt.timedelta(days=delta)
    return [str(center + dt.timedelta(days=n)) for n in (-1, 0, 1)]


def gregorian(y, m, d):
    days = (dt.date(y, m, d) - dt.date(622, 7, 19)).days
    if days < 0:
        raise ValueError("Before Hijri epoch")
    year = (30 * days + 10646) // 10631
    within = days - (year - 1) * 354 - (3 + 11 * year) // 30
    month = min(12, within * 2 // 59 + 1)
    return year, month, within - (59 * (month - 1) + 1) // 2 + 1
