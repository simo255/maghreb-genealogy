# Exploring relationships in local PDFs

The network command reads the latest private case snapshot. It creates a
standalone report and a machine-readable index under `CASE/network/`. Both
contain private names and excerpts. Keep them outside Git. No external API,
model or browser service is required. The command leaves people, links,
reviews and document text unchanged.

```powershell
python gen.py --case $case network
python gen.py --case $case network --rules "$case/rules.json" --from-year 1850 --to-year 1975
```

Import PDF records with `doc` or `doc --ocr` first. The index reads their
existing text, with form feeds separating PDF pages. A first run supplies the
document keys in `network/index.json`. An optional rules file can look like this
(synthetic example, replace the key with the actual SHA-256).

```json
{
  "names": {"Testoun": ["Testun", "التجريبي"]},
  "profile_aliases": {"P1": ["Nora Testoun"]},
  "associates": {"Example Trader": ["Example Merchant"]},
  "places": {"Old Fort": ["Fort ancien"]},
  "focus_places": ["Old Fort"],
  "towns": {"Old Fort": "Fès"},
  "sources": {
    "REPLACE_WITH_SHA256": {
      "year": 1920, "origin": "notice-1920-01",
      "category": "newspaper", "pages": 8
    }
  }
}
```

- Without a names map, the final word of each profile name and its original surname field seed the search. Supply the map for compound surnames, OCR errors and Arabic forms. The map replaces those defaults. Exact full profile names and aliases can flag possible namesakes within a match. Full names may span separate columns, and variants can belong to different people.
- Names are normalized and expanded with bounded spelling edits. Two-part expressions can also surface in reverse order. Arabic and Latin patronymic markers trigger a tentative reading of nearby text. Check the complete name, particularly compound given names. Title-led candidates can be incomplete.
- The graph joins matches within 32 tokens on either side, within one page. Place labels use the region pack and the publication year for archival routing. The publication year is only a proxy for the event date. The optional period controls ranking. Undated and out-of-range sources remain searchable with the extended view.
- Set the same origin for translations, reprints or other possibly dependent reports. By default each PDF is a separate group. A score adds four points per group, one per distinct category up to the group count, and up to two context cues. Identical whitespace-normalized pages count once. A strong score prioritizes reading. It measures neither relatedness nor independent proof. Names used as street addresses are filtered heuristically. Verify columns, notices and table rows.
- An optional absolute local PDF `path` on a source enables page links after a digest check. An optional `pages` count checks page boundaries. Pages with fewer than 60 characters are listed for inspection. The displayed page is the PDF index starting at one. Printed pagination may differ.
- To annotate a verified excerpt, copy its `source`, `page`, `offset`, `label` and `literal` from a hit into an entry in the top-level `observations` list. Add `reading`, `limit` and `position` (context, candidate or opposes). Stale references stop the export. A separate human review remains necessary for any genealogical decision.
- Only the indexed PDF text is searched. No new OCR, date conversion of observed lunar dates, online archives, automated person merging or write-back of inferred facts occurs. Use the existing name, hijri, gregorian, brief and evidence commands for follow-up.

## Design references and tests

Independent implementation informed by [Jacob Cuthbertson's genealogy-agent-skills](https://github.com/ItIsCuthNotCup/genealogy-agent-skills), particularly FAN analysis, surname reconstruction, regional name interpretation, historical places and evidence citation. No upstream executable, source text, geography-specific inheritance rules or network adapters were bundled. See the [earlier regional audit](Audit.md).

Run `python -m unittest discover -s tests`. The report interaction test uses Node when available. The test fixtures contain invented records only.
