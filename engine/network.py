"""Private, read-only association index. A name is a text label, never a person ID."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import language

TOKEN = re.compile(r"[^\W_]+(?:[\u064b-\u065f][^\W_]*)*", re.UNICODE)
ROLES = {
    "témoignage": "temoin|temoins|شاهد|شهود",
    "association": "associe|associes|coproprietaire|شريك|شركاء",
    "voisinage": "riverain|voisin|limite|nord|sud|est de|ouest|شرقا|غربا|شمالا|جنوبا",
    "succession": "heritiers|succession|veuve|ورثة|ارملة|اراثة",
    "mandat": "represente|representee|mandataire|النائب|ينوب",
    "parenté citée": "cousin|frere|soeur|pere|fils|fille|epoux|زوجة|زوج|اخوه",
}
KIN = {"ben", "bent", "ibn", "bint", "ould", "بن", "ابن", "بنت", "ولد"}
TITLE = {"si", "hadj", "haj", "maitre", "me", "السيد", "السيدة", "سيدي", "الحاج", "الحاجة"}
ROLE_PATTERNS = {k: re.compile(r"\b(?:" + v + r")\b") for k, v in ROLES.items()}


def spelling_forms(value):
    """Bounded single edits. Never derive a family relationship from a spelling."""
    base = language.norm(value)
    yield base
    for old, new in (("ou", "u"), ("ch", "sh"), ("ss", "s"), ("nn", "n"),
                     ("dh", "d"), ("dj", "j"), ("q", "k"), ("i", "y")):
        if old in base:
            yield language.norm(base.replace(old, new))
    if base.startswith("ال") and len(base) > 5:
        yield base[2:]
    if base.startswith(("el ", "al ")):
        yield base[3:]


def lexicon(state, rules, pack):
    groups = rules.get("names", {})
    if not groups:
        groups = {}
        for person in state["people"].values():
            words = person["name"].split()
            groups.setdefault(words[-1], [])
            if person.get("surname_original"):
                groups[words[-1]].append(person["surname_original"])
    index = defaultdict(list)
    seen = set()

    def add(label, kind, form, generated):
        words = tuple(language.norm(form).split())
        key = (words, label, kind)
        if words and key not in seen:
            index[words[0]].append((words, label, kind, generated))
            seen.add(key)

    for kind, aliases in (("name", groups), ("place", rules.get("places", {})),
                          ("associate", rules.get("associates", {}))):
        for label, forms in aliases.items():
            if not isinstance(forms, list) or not all(isinstance(f, str) for f in forms):
                raise ValueError("Aliases must be lists of strings")
            for form in [label, *forms]:
                add(label, kind, form, False)
    for label, forms in groups.items():
        for form in [label, *forms]:
            for alt in spelling_forms(form):
                add(label, "name", alt, True)
            parts = form.split()
            if len(parts) > 1 and not set(parts) & KIN:
                add(label, "name", " ".join(parts[-1:] + parts[:-1]), True)
    for canonical, _, _, *aliases in pack["places"]:
        for form in [canonical, *aliases]:
            add(canonical, "place", form, False)
    return index


def profile_index(state, rules):
    """Exact contiguous full names in either order, retaining all namesakes."""
    index = defaultdict(set)
    for pid, person in state["people"].items():
        extras = rules.get("profile_aliases", {}).get(pid, [])
        if not isinstance(extras, list) or not all(isinstance(v, str) for v in extras):
            raise ValueError("Profile aliases must be lists of strings")
        for value in [person["name"], *person.get("aliases", []), *extras]:
            parts = language.norm(value).split()
            if len(parts) < 2:
                continue
            splits = [0] if set(parts) & KIN else [0, len(parts)-1]
            for split in splits:
                index[tuple(parts[split:] + parts[:split])].add(pid)
    return index


def profile_hits(words, i, end, profiles, text, tokens):
    result = set()
    for n, ids in profiles.items():
        for start in range(max(0, end-len(n)), min(i+1, len(words)-len(n)+1)):
            if tuple(words[start:start+len(n)]) != n:
                continue
            value = text[tokens[start][1]:tokens[start+len(n)-1][2]]
            if not re.search(r"[,;؛،|\n]", value.replace("-\n","")):
                result.update(ids)
    return sorted(result)


def clean_tokens(text):
    # Keep verbatim offsets even when a word is broken at the end of a line.
    spans = []
    for m in TOKEN.finditer(text):
        word = language.norm(m[0])
        if not word:
            continue
        if spans and re.fullmatch(r"[-\xad]\s*\n\s*", text[spans[-1][2]:m.start()]):
            prev, start, _ = spans.pop()
            spans.append((prev + word, start, m.end()))
        else:
            spans.append((word, m.start(), m.end()))
    return spans


def nearby_names(tokens, text, start, stop):
    """Extract short, title-led candidates only within a local context."""
    for i in range(start, stop - 1):
        if tokens[i][0] not in TITLE:
            continue
        names = []
        for word, a, b in tokens[i+1:min(i+5, stop)]:
            raw = text[a:b]
            if word in TITLE:
                continue
            if names and re.search(r"[;:،؛,.]", text[names[-1][2]:a]):
                break
            if word not in KIN and not (
                raw.istitle() or re.fullmatch(r"[ء-ي]{3,}", word)
            ):
                break
            names.append((word, a, b))
        if len(names) >= 2 and names[-1][0] not in KIN:
            yield names[0][1], names[-1][2]


def is_address(words, pos):
    return bool(set(words[max(0,pos-2):pos]) & {
        "rue","avenue","derb","boulevard","route","impasse","شارع","زنقة","درب"})


def scan_page(text, index, pack, date, towns, focus_places=(), profiles=None):
    tokens = clean_tokens(text)
    words = [t[0] for t in tokens]
    found = []
    for i, token in enumerate(words):
        for seq, label, kind, generated in index.get(token, ()):
            end = i + len(seq)
            if tuple(words[i:end]) != seq:
                continue
            a, b = tokens[i][1], tokens[end-1][2]
            found.append((i, end, a, b, label, kind, generated))
    # Keep the longest match for a given label; avoid counting a short
    # generated form inside an already matched compound name.
    anchors = []
    for match in sorted(found, key=lambda m: (m[0], -m[1])):
        if match[5] != "name" and not (match[5] == "place" and match[4] in focus_places):
            continue
        if any(old[1] >= match[1] and old[4] == match[4] for old in anchors):
            continue
        anchors.append(match)
    for i, end, a, b, label, kind, generated in anchors:
        lo, hi = max(0, i-32), min(len(words), end+32)
        left, right = tokens[lo][1], tokens[hi-1][2]
        quote = text[left:right]
        local = " ".join(words[max(0, i-10):end+10])
        roles = [k for k, pattern in ROLE_PATTERNS.items() if pattern.search(local)]
        chain = ""
        for j in range(max(1, i-7), i):
            if words[j] in KIN and not re.search(r"[,;؛،.]", text[tokens[j-1][1]:a]):
                chain = text[tokens[j-1][1]:b]
                break
        others = {}
        for pos, _, x, y, tag, category, guess in found:
            if x < left or y > right or (x < b and y > a) or tag == label:
                continue
            entry = dict(label=tag, kind=category, literal=text[x:y], generated=guess)
            entry["address"] = category != "place" and is_address(words, pos)
            if category == "place":
                entry["route"] = language.jurisdiction(towns.get(tag, tag), date, pack)
            others[(category, tag)] = entry
        for x, y in nearby_names(tokens, text, lo, hi):
            if any(x < m[3] and y > m[2] for m in found):
                continue
            name = " ".join(text[x:y].split())
            others[("candidate", language.norm(name))] = dict(
                label=name, kind="candidate", literal=text[x:y], generated=True)
        address = kind == "name" and is_address(words, i)
        yield dict(label=label, kind=kind, literal=text[a:b], offset=a, generated=generated,
                   profiles=profile_hits(words, i, end, profiles or {}, text, tokens) if kind=="name" else [],
                   quote_offset=a-left,
                   route=language.jurisdiction(towns.get(label,label), date, pack) if kind=="place" else [],
                   address=address,
                   quote=quote, roles=roles, chain=language.nasab(chain) if chain else [],
                   neighbors=list(others.values()))


def rank(hits):
    edges = defaultdict(list)
    for i, hit in enumerate(hits):
        if not hit["in_scope"] or hit["duplicate"] or hit["address"]:
            continue
        for item in hit["neighbors"]:
            if item.get("address"):
                continue
            pair = ((hit["label"], hit["kind"]), (item["label"], item["kind"]))
            if item["kind"] in ("name", "place"):
                pair = tuple(sorted(pair, key=lambda v: (v[1], v[0])))
            edges[pair].append(i)
    result = []
    for ((a, anchor_kind), (b, kind)), ids in edges.items():
        origins = {hits[i]["origin"] for i in ids}
        classes = {hits[i]["category"] for i in ids}
        roles = sorted({role for i in ids for role in hits[i]["roles"]})
        # Persistence dominates. Context words only break ties, never prove a role.
        score = 4*len(origins) + min(len(classes), len(origins)) + min(2, len(roles))
        result.append(dict(a=a, anchor_kind=anchor_kind, b=b, kind=kind, score=score, origins=len(origins),
                           classes=sorted(classes), roles=roles, hits=ids))
    return sorted(result, key=lambda e: (-e["score"], e["a"], e["b"]))


def analyze(state, rules, first=1, last=9999):
    if not 1 <= first <= last <= 9999:
        raise ValueError("Invalid year range")
    pack = language.region(state["region"])
    index = lexicon(state, rules, pack)
    profiles = profile_index(state, rules)
    hits, sources, seen, seen_all = [], [], set(), set()
    for key, doc in state["documents"].items():
        name = doc["name"]
        if not name.lower().endswith(".pdf"):
            continue
        meta = rules.get("sources", {}).get(key, {})
        year = meta.get("year")
        if year is not None and (type(year) is not int or not 1 <= year <= 9999):
            raise ValueError("Invalid publication year")
        scope = first <= year <= last if year else (first, last) == (1, 9999)
        pages = doc["text"].split("\f")
        count = meta.get("pages")
        if count == len(pages)-1 and not pages[-1].strip():
            pages.pop()
        if count is not None and len(pages) != count:
            raise ValueError("Check page separators: " + name)
        origin = meta.get("origin") or key
        category = meta.get("category", "unknown")
        source = dict(key=key, name=name, year=year, category=category, origin=origin,
                      method=doc["method"], pages=len(pages), in_scope=scope, sparse=[])
        sources.append(source)
        for page, text in enumerate(pages, 1):
            if len(text.strip()) < 60:
                source["sparse"].append(page)
            digest = hashlib.sha256(" ".join(text.split()).encode()).hexdigest()
            already_seen = digest in seen_all
            seen_all.add(digest)
            duplicate = digest in seen if scope else already_seen
            if scope:
                seen.add(digest)
            for hit in scan_page(text, index, pack, str(year or ""), rules.get("towns", {}),
                                 rules.get("focus_places", []), profiles):
                hits.append(dict(hit, source=key, page=page, origin=origin, year=year,
                                 category=category, duplicate=duplicate, repeated_all=already_seen,
                                 in_scope=scope))
    by_ref = {(h["source"], h["page"], h["offset"], h["label"]): h for h in hits}
    for note in rules.get("observations", []):
        ref = (note["source"], note["page"], note["offset"], note["label"])
        hit = by_ref.get(ref)
        if hit is None or hit["literal"] != note["literal"]:
            raise ValueError("Stale observation. Verify page, offset and literal.")
        if note["position"] not in ("context", "candidate", "opposes"):
            raise ValueError("Observations cannot approve a relationship")
        hit["observation"] = {k: note[k] for k in ("position", "reading", "limit")}
    counts = Counter(h["label"] for h in hits)
    conflicts = {k: v for k, v in state.get("issues", {}).items() if v}
    all_edges = rank([dict(h, in_scope=True, duplicate=h["repeated_all"]) for h in hits])
    return dict(sources=sources, hits=hits, edges=rank(hits), all_edges=all_edges, counts=dict(counts),
                profile_names={pid:p["name"] for pid,p in state["people"].items()
                               if any(pid in h["profiles"] for h in hits)},
                issues=conflicts, period=[first,last],
                variants={k: sorted({" ".join(seq) for rows in index.values()
                                     for seq, tag, kind, _ in rows if tag==k})
                          for k in counts})


def export_network(state, folder, rules, first=1, last=9999):
    data = analyze(state, rules, first, last)
    if not data["sources"]:
        raise ValueError("Import PDFs first with doc")
    folder = Path(folder)
    for source in data["sources"]:
        file = folder / "documents" / source["key"]
        if hashlib.sha256(file.read_bytes()).hexdigest() != source["key"]:
            raise ValueError("Document integrity check failed")
        original = rules.get("sources", {}).get(source["key"], {}).get("path")
        if original:
            target = Path(original)
            if not target.is_absolute() or target.drive.startswith("\\\\") or not target.is_file():
                raise ValueError("Expected an existing local PDF")
            if target.suffix.lower() != ".pdf" or hashlib.sha256(target.read_bytes()).hexdigest() != source["key"]:
                raise ValueError("Original PDF does not match case")
            source["uri"] = target.as_uri()
    base = folder / "network"
    base.mkdir(exist_ok=True, mode=0o700)
    payload = json.dumps(data, ensure_ascii=False)
    (base / "index.json").write_text(payload, "utf8")
    template = Path(__file__).with_name("network.html").read_text("utf8")
    (base / "index.html").write_text(template.replace("/*DATA*/", payload.replace("<", r"\u003c")), "utf8")
    return dict(report=str(base / "index.html"), documents=len(data["sources"]),
                pages=sum(d["pages"] for d in data["sources"]), mentions=len(data["hits"]),
                matched_pages=len({(h["source"],h["page"]) for h in data["hits"]}),
                ranked_pairs=len(data["edges"]), counts=data["counts"])
