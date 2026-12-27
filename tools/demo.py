"""Generate a rich 46-person fictional Moroccan preview with a 15-child patriarch."""

from pathlib import Path
from tempfile import TemporaryDirectory

from engine import case, outputs, research


def build_demo_state():
    s = case.empty()
    people = [
        # Root generation (I): Patriarch Idriss Ben Qassem El-Fassi & spouse + his father
        {"id": "G0", "name": "قاسم الفاسي · Qassem El-Fassi", "birth": "ABT 1835", "place": "Fès", "events": [
            {"kind": "birth", "date": "ABT 1835", "place": "Fès"},
            {"kind": "death", "date": "1898", "place": "Fès"},
        ]},
        {"id": "P1", "name": "Idriss Ben Qassem El-Fassi", "birth": "ABT 1868", "place": "Fès", "aliases": ["إدريس بن قاسم الفاسي"], "story": "Patriarche fictif de démonstration : 15 enfants sur 4 générations.", "events": [
            {"kind": "birth", "date": "ABT 1868", "place": "Fès"},
            {"kind": "marriage", "partner": "P2", "date": "1892", "place": "Fès"},
            {"kind": "residence", "date": "1912", "place": "Meknès"},
            {"kind": "death", "date": "1942", "place": "Fès"},
        ]},
        {"id": "P2", "name": "Amina Bent Larbi El-Tazi", "birth": "ABT 1874", "place": "Tétouan", "aliases": ["آمنة التازي"], "events": [
            {"kind": "birth", "date": "ABT 1874", "place": "Tétouan"},
            {"kind": "marriage", "partner": "P1", "date": "1892", "place": "Fès"},
            {"kind": "death", "date": "1949", "place": "Fès"},
        ]},
        # In-law parents (married-in side attached to C1's spouse S1)
        {"id": "IL1", "name": "Mohamed Ben Ahmed El-Bennani", "birth": "ABT 1870", "place": "Mogador", "events": [
            {"kind": "birth", "date": "ABT 1870", "place": "Mogador"},
            {"kind": "marriage", "partner": "IL2", "date": "1896", "place": "Mogador"},
        ]},
        {"id": "IL2", "name": "Khadija Bent Ali El-Qadiri", "birth": "ABT 1876", "place": "Mogador", "events": [
            {"kind": "birth", "date": "ABT 1876", "place": "Mogador"},
            {"kind": "marriage", "partner": "IL1", "date": "1896", "place": "Mogador"},
        ]},
        # 3 children of P1+P2 who have spouses & descendants of their own
        {"id": "C1", "name": "Abdelkrim Ben Idriss El-Fassi", "birth": "1895", "place": "Fès", "events": [
            {"kind": "birth", "date": "1895", "place": "Fès"},
            {"kind": "marriage", "partner": "S1", "date": "1922", "place": "Rabat"},
        ]},
        {"id": "S1", "name": "فاطمة بناني · Fatima El-Bennani", "birth": "ABT 1901", "place": "Mogador", "events": [
            {"kind": "birth", "date": "ABT 1901", "place": "Mogador"},
            {"kind": "marriage", "partner": "C1", "date": "1922", "place": "Rabat"},
        ]},
        {"id": "C2", "name": "Youssef Ben Idriss El-Fassi", "birth": "1897", "place": "Fès", "events": [
            {"kind": "birth", "date": "1897", "place": "Fès"},
            {"kind": "marriage", "partner": "S2", "date": "1924", "place": "Meknès"},
        ]},
        {"id": "S2", "name": "Malika Bent Said El-Gharbi", "birth": "1903", "place": "Meknès", "events": [
            {"kind": "birth", "date": "1903", "place": "Meknès"},
            {"kind": "marriage", "partner": "C2", "date": "1924", "place": "Meknès"},
        ]},
        {"id": "C3", "name": "Zineb Bent Idriss El-Fassi", "birth": "1899", "place": "Fès", "events": [
            {"kind": "birth", "date": "1899", "place": "Fès"},
            {"kind": "marriage", "partner": "S3", "date": "1920", "place": "Tanger"},
        ]},
        {"id": "S3", "name": "Hassan Ben Omar El-Mansouri", "birth": "1894", "place": "Tanger", "events": [
            {"kind": "birth", "date": "1894", "place": "Tanger"},
            {"kind": "marriage", "partner": "C3", "date": "1920", "place": "Tanger"},
        ]},
    ]

    # 12 additional leaf children of P1+P2 (total = 15 children for P1!)
    leaf_names = [
        ("C4", "Ahmed Ben Idriss El-Fassi", "1901", "Fès"),
        ("C5", "Meryem Bent Idriss El-Fassi", "1903", "Fès"),
        ("C6", "Khalid Ben Idriss El-Fassi", "1904", "Fès"),
        ("C7", "Latifa Bent Idriss El-Fassi", "1906", "Meknès"),
        ("C8", "Tariq Ben Idriss El-Fassi", "1908", "Meknès"),
        ("C9", "Nadia Bent Idriss El-Fassi", "1910", "Rabat"),
        ("C10", "Hamza Ben Idriss El-Fassi", "1911", "Rabat"),
        ("C11", "Siham Bent Idriss El-Fassi", "1913", "Casablanca"),
        ("C12", "Karim Ben Idriss El-Fassi", "1915", "Fès"),
        ("C13", "Samira Bent Idriss El-Fassi", "1917", "Tétouan"),
        ("C14", "Driss Ben Idriss El-Fassi", "1919", "Fès"),
        ("C15", "Hafsa Bent Idriss El-Fassi", "1921", "Oujda"),
    ]
    for cid, cname, cb, cp in leaf_names:
        people.append({"id": cid, "name": cname, "birth": cb, "place": cp, "events": [{"kind": "birth", "date": cb, "place": cp}]})

    # Generation III & IV grandchildren
    grandchildren = [
        ("K1", "Nabil Ben Abdelkrim El-Fassi", "1925", "Rabat", "C1", "S1"),
        ("K2", "Salma Bent Abdelkrim El-Fassi", "1927", "Rabat", "C1", "S1"),
        ("K3", "Rachid Ben Youssef El-Fassi", "1926", "Meknès", "C2", "S2"),
        ("K4", "Aïcha Bent Youssef El-Fassi", "1929", "Meknès", "C2", "S2"),
        ("K5", "Omar Ben Hassan El-Mansouri", "1922", "Tanger", "S3", "C3"),
        ("K6", "Laila Bent Hassan El-Mansouri", "1925", "Tanger", "S3", "C3"),
        ("K7", "Mehdi Ben Nabil El-Fassi", "1954", "Casablanca", "K1", None),
        ("K8", "Imane Bent Nabil El-Fassi", "1957", "Casablanca", "K1", None),
        ("K9", "Brahim Ben Omar El-Mansouri", "1950", "Marrakech", "K5", None),
        ("K10", "Yasmine Bent Omar El-Mansouri", "1953", "Marrakech", "K5", None),
        ("K11", "Tahar Ben Rachid El-Fassi", "1958", "Fès", "K3", None),
        ("K12", "Soukaina Bent Rachid El-Fassi", "1961", "Fès", "K3", None),
    ]
    for gid, gname, gb, gp, _, _ in grandchildren:
        people.append({"id": gid, "name": gname, "birth": gb, "place": gp, "events": [{"kind": "birth", "date": gb, "place": gp}]})

    # Second connected branch (7 people)
    branch2 = [
        ("B1", "Larbi Ben Mustafa El-Kettani", "1872", "Marrakech"),
        ("B2", "Zahra Bent Hamid El-Andaloussi", "1879", "Marrakech"),
        ("B3", "Mustafa Ben Larbi El-Kettani", "1902", "Marrakech"),
        ("B4", "Kenza Bent Larbi El-Kettani", "1905", "Essaouira"),
        ("B5", "Said Ben Larbi El-Kettani", "1908", "Marrakech"),
        ("B6", "Naima Bent Larbi El-Kettani", "1911", "Marrakech"),
        ("B7", "Hicham Ben Mustafa El-Kettani", "1934", "Casablanca"),
    ]
    for bid, bname, bb, bp in branch2:
        evs = [{"kind": "birth", "date": bb, "place": bp}]
        if bid == "B1":
            evs.append({"kind": "marriage", "partner": "B2", "date": "1898", "place": "Marrakech"})
        if bid == "B2":
            evs.append({"kind": "marriage", "partner": "B1", "date": "1898", "place": "Marrakech"})
        people.append({"id": bid, "name": bname, "birth": bb, "place": bp, "events": evs})

    # 3 isolated leads (total = 11 + 12 + 12 + 7 + 3 = 45? Let's add 1 more -> 46 people!)
    for idx, (lid, lname, lb, lp) in enumerate([
        ("L1", "Mourad Ben Aziz El-Slaoui", "1904", "Salé"),
        ("L2", "Hanane Bent Driss El-Alami", "1918", "Rabat"),
        ("L3", "Younes Ben Karim El-Ouazzani", "1891", "Oujda"),
        ("L4", "Asmae Bent Tahar El-Soussi", "1929", "Agadir"),
    ]):
        people.append({"id": lid, "name": lname, "birth": lb, "place": lp, "events": [{"kind": "birth", "date": lb, "place": lp}]})

    links = [
        {"child": "P1", "parent": "G0", "role": "father", "basis": "acte synthétique"},
        {"child": "S1", "parent": "IL1", "role": "father", "basis": "témoignage"},
        {"child": "S1", "parent": "IL2", "role": "mother", "basis": "témoignage"},
    ]
    for cid in [f"C{i}" for i in range(1, 16)]:
        links.append({"child": cid, "parent": "P1", "role": "father", "basis": "registre synthétique"})
        links.append({"child": cid, "parent": "P2", "role": "mother", "basis": "registre synthétique"})
    for gid, _, _, _, pfa, pmo in grandchildren:
        links.append({"child": gid, "parent": pfa, "role": "father", "basis": "état civil synthétique"})
        if pmo:
            links.append({"child": gid, "parent": pmo, "role": "mother", "basis": "état civil synthétique"})
    for cid in ("B3", "B4", "B5", "B6"):
        links.append({"child": cid, "parent": "B1", "role": "father", "basis": "registre synthétique"})
        links.append({"child": cid, "parent": "B2", "role": "mother", "basis": "registre synthétique"})
    links.append({"child": "B7", "parent": "B3", "role": "father", "basis": "piste"})

    evidence = [
        {"link": "P1>G0", "source": "Registre synthétique de Fès", "locator": "folio 4", "quote": "Idriss Ben Qassem El-Fassi, fils de Qassem El-Fassi", "origin": "decl-g0-a", "kind": "register", "position": "supports", "explicit": True, "inspected": True, "informant": "greffier", "identity": "id-p1", "provenance": "archives fictives"},
        {"link": "P1>G0", "source": "Acte notarié synthétique", "locator": "p. 19", "quote": "Idriss Ben Qassem El-Fassi, fils de Qassem El-Fassi", "origin": "decl-g0-b", "kind": "original", "position": "supports", "explicit": True, "inspected": True, "informant": "témoin", "identity": "id-p1", "provenance": "fonds privé fictif"},
        {"link": "C1>P1", "source": "Acte de naissance synthétique", "locator": "reg. 1895, n° 12", "quote": "Abdelkrim Ben Idriss El-Fassi, fils de Idriss Ben Qassem El-Fassi", "origin": "decl-c1-a", "kind": "certified", "position": "supports", "explicit": True, "inspected": True, "informant": "père", "identity": "id-c1", "provenance": "état civil fictif"},
        {"link": "C7>P1", "source": "Note contradictoire synthétique", "locator": "dossier B", "quote": "Filiation discutée pour Latifa Bent Idriss El-Fassi", "origin": "decl-c7-b", "kind": "oral", "position": "opposes"},
        {"link": "S1>IL1", "source": "Transcription orale synthétique", "locator": "carnet p. 2", "quote": "فاطمة بناني، ابنة Mohamed Ben Ahmed El-Bennani", "origin": "oral-il1", "kind": "oral", "position": "supports"},
    ]
    questions = [
        {"question": "Vérifier l'acte de mariage de C1 et S1 à Rabat (1922)."},
        {"question": "Rechercher la date de décès de G0 dans les archives de Fès."},
        {"question": "Confirmer la date de naissance de C7 (conflit 1906 / 1907)."},
    ]
    case.ingest(s, {"people": people, "links": links, "evidence": evidence, "questions": questions})
    s["root"] = "P1"
    s["documents"]["demo"] = dict(method="text", text="Idriss Ben Qassem El-Fassi, père de Abdelkrim Ben Idriss El-Fassi")
    research.run(s)
    s["log"]["demo-1"] = {"person": "P1", "query": "Archives marocaines, Fès, 1895", "provider": "gallica", "hits": 5}
    s["log"]["demo-2"] = {"person": "P1", "query": "El-Fassi, Meknès, 1912", "provider": "ia", "hits": 3}
    return s


if __name__ == "__main__":
    state = build_demo_state()
    with TemporaryDirectory() as directory:
        report = outputs.export(state, directory)
        html = (report / "index.html").read_text("utf8")
        Path("docs/demo.html").write_text(
            html.replace("Private atlas", "Synthetic demonstration"), "utf8"
        )
