# Maghreb Genealogy

Research Moroccan ancestry one generation at a time. Start with a surname, a family story, a document or a GEDCOM file. The local Python CLI searches your documents, tracks competing explanations and records the evidence for each parent–child relationship. You can also search two public archives or use a local language model.

[Interactive demo](docs/demo.html) · [Morocco guide](docs/Morocco.md) · [33 research sources](docs/Sources.md) · [Repository audit and benchmarks](docs/Audit.md) · [Project status](PROGRESS.md)

## Explore local PDF associations

Run `python gen.py --case DIRECTORY network` after importing PDFs. Open
`DIRECTORY/network/index.html` privately to inspect name variants, nearby
associates, places and page citations. See the [network guide](docs/Network.md)
for private alias rules, date ranges and source grouping.

## Try the synthetic case

Use Python 3.11 or newer. The core CLI, text search, archive adapters and exports need only the standard library. Development tests used Python 3.12.10 on Windows. Run these PowerShell commands from the project root. On macOS or Linux, use `python3` if needed.

```powershell
python gen.py --help
python gen.py --case "$HOME/MaghrebCases/demo" add tests/synthetic.json
python gen.py --case "$HOME/MaghrebCases/demo" brief C
python gen.py --case "$HOME/MaghrebCases/demo" run
python gen.py --case "$HOME/MaghrebCases/demo" export
```

Use a fresh directory for the initial import. Open `index.html` in the report directory printed by `export`. Select a relationship to inspect its evidence. One link awaits human review and two remain unverified. The fixture includes citations but no searchable documents, so an offline run reports zero searches. Run `python -m tools.demo` to regenerate `docs/demo.html` with a synthetic text search.

## Start a case

Open the project root in Codex or Claude Code. `AGENTS.md` and `CLAUDE.md` point to the [shared research protocol](docs/agents.md). No plugin installation is required. Try this fictional prompt.

> Research the parents of Fatima Bennani, born around 1934 in Mogador. Use a private case called demo2. Start offline, check for namesakes and list the archive references I should request.

**Keep private cases outside Git.** A hosted assistant may receive the prompts and command output you share. For strictly local work, use the terminal directly and choose a private directory outside cloud sync. Shell history can retain command arguments. For sensitive material, use `add` with a private file and avoid identifying folder names.

```powershell
$d = "$HOME/MaghrebCases/demo2"
python gen.py --case $d init "Fatima Bennani" --birth "ABT 1934" --place "Mogador" --father "Mohamed Bennani" --story "Possible move to Rabat"
python gen.py --case $d status
python gen.py --case $d brief P1
python gen.py --case $d run --iterations 12 --depth 3 --parallel 2 --seconds 60
python gen.py --case $d export
```

Only the name is required. Parents supplied through `--father` or `--mother` count as oral history. To add grandparents, create profiles and link them to their children by ID with `add`. If you have only a document, use `doc` and `run` first. Inspect the candidate lines before choosing the starting person with `init`. Change branches with `focus ID`. The default case lives in `$HOME/MaghrebCases/default`.

## Add documents and research data

Replace the sample paths below with your own. Use UTF-8 JSON. Copy the [synthetic example](tests/synthetic.json) outside the repository to prepare a batch. Include only new entries. The importer rejects duplicate person and relationship IDs.

```powershell
python gen.py --case $d doc "$d/transcript.txt"
python gen.py --case $d doc "$d/record.pdf" --ocr --langs ara+fra --psm 6
python gen.py --case $d add "$d/batch.json"
python gen.py --case $d register "$d/register.json"
python gen.py --case $d run
```

### Batch format

- **people** — Provide `id` (ASCII letters, digits, hyphens or underscores) and the original `name`. Optional fields include `aliases`, `birth`, `place`, `story` and `events`. Preserve approximate dates such as `ABT 1910`. Set `hebrew` to `true` only when relevant. The first ID becomes the starting person.
- **events** — Supply `person`, `kind`, `date`, `place` and any references. Conflicting dates remain side by side. A top-level `aliases` list accepts `person`, `name` and `source` to document additional spellings.
- **links** — Use `child`, `parent`, `role` (father, mother or parent), `kind` (unknown, birth, adopted, foster or step) and `basis`. The engine evaluates parent–child links. It does not independently establish marriages or sibling relationships. Never invent a parent to represent a couple.
- **evidence** — Each entry needs `link`, `source`, `locator`, `quote`, `origin`, `kind` and `position` (supports, opposes or context). Identify the original testimony in `origin`. List shared origins in `derived_from`. Include repository, collection, call number, image, URL and access date in `source` and `locator`. If you supply the SHA-256 from `doc` as `document`, the quotation must occur verbatim in the stored transcript.
- **questions** — Record open questions and manual searches. For documented namesakes, `distinctions` accepts `first` and `second` (IDs), `reviewer`, `reason`, `source` and `locator`. Editing either profile invalidates the distinction. Other unresolved conflicts block approval. To make complex corrections, rebuild a new case from corrected batches and keep the old case for comparison.

### Expand a transcribed register

`register` takes a JSON array with researcher-assigned IDs. Each row supplies `child`, `parent`, `role`, the parent's `name`, `source`, `locator`, `origin` and `quote`. You may add the parent's `birth` and `place`. The next run follows those IDs from the starting person, creates missing parents as hypotheses and rejects cycles. Surname similarity never assigns an ID.

```json
[
  {"child":"P1","parent":"M","role":"mother","name":"Zahra Example","source":"Synthetic register A","locator":"p. 7","origin":"declaration A","quote":"Fatima, daughter of Zahra Example"},
  {"child":"M","parent":"G","role":"father","name":"Ali Example","source":"Synthetic register B","locator":"p. 2","origin":"declaration B","quote":"Zahra Example, daughter of Ali Example"}
]
```

## Evidence and review

| Status | Meaning |
|---|---|
| unverified | Lead, transcription, family account or insufficient documentation |
| single-source | One qualifying direct evidence chain |
| disputed | Conflicting evidence, ambiguous wording or unresolved namesake |
| review | At least two qualifying chains and no active warnings |
| accepted | Written human review of this specific revision |

A qualifying record has `kind` set to `original`, `certified` or `register`, both `explicit` and `inspected` set to `true`, and entries for `informant`, `identity` and `provenance`. The excerpt must include both names or documented aliases and a recognized kinship term. This conservative text check can miss negation, meaning and the roles of individual parties. Never rewrite a quotation to pass the filter. Keep indirect evidence for expert review.

Shared sources, quotations, file hashes, origins or documentary dependencies can group records into one chain. The engine cannot detect every undisclosed dependency.

Only the human reviewer should run `python gen.py --case $d approve "C>F" "$d/review.json"`. Replace the example link with the correct IDs. The JSON object requires six nonempty text fields named `reviewer`, `scope`, `correlation`, `independence`, `countercase` and `conclusion`. Explain coverage gaps, alternatives tested and the reasoning behind the conclusion. The tool cannot authenticate records or a reviewer's signature. Evidence changes trigger reassessment. A verified line of descent requires acceptance of every link along the path.

## Autonomous research and privacy

```powershell
python gen.py --case $d run --archives ia gallica --consent P1 --iterations 4 --seconds 45
python gen.py --case $d run --local-ai --tokens 4096 --cost 0 --parallel 2
python gen.py name "فاطمة بنت عبد الله الفاسي"
python gen.py hijri 1445 1 1
python gen.py gregorian 2023 7 19
```

**Only authorize public searches for deceased people whose details you have permission to disclose.** Check `brief` first. The engine sends names, variants and places from the authorized IDs. It cannot verify that a person has died. Offline searches send nothing to archives.

Gallica SRU and Internet Archive return up to five catalogue leads per query. Inspect the underlying documents yourself. The other resources in the directory have manual workflows. Check access terms and avoid concurrent cases on one IP. The engine spaces requests by seven seconds per provider per case, rejects redirects and pauses blocked searches. After checking the cause and access rules, use `retry ia`, `retry gallica` or `retry AI`. Empty searches stay in the log. New documents or variants can generate fresh work.

The scheduler prioritizes nearer generations, open questions, contradictions, single-source links, available registers and local documents. It lowers the priority of repeated misses and expensive searches when the budget is low. Workers share identical searches and return results to one SQLite writer.

- `--iterations` limits searches. Depth starts at zero. Use 1–16 parallel workers.
- `--seconds` sets a cooperative deadline. I/O and finalization can run over it. Import and OCR happen outside the loop.
- The CLI uses no paid providers. A positive `--cost` limit does not activate one. Electricity and external subscriptions are separate costs.

Optional local AI requires a trusted [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) at `127.0.0.1:8080` with `/tokenize` and `/completion`. Ensure the service stays local and does not forward logs. Two separate contexts examine search results. A challenger also examines existing citations. Model suggestions stay in `findings` and cannot edit profiles or statuses. The CLI reserves input and maximum output tokens before inference. It cannot enforce Codex or Claude Code session budgets.

## Optional OCR

The CLI reads TXT, Markdown and CSV directly. For images, install Tesseract with Arabic (`ara`), French (`fra`) and Spanish (`spa`) language data. For PDFs, add Poppler's `pdftotext` and `pdftoppm` to PATH. Without `--ocr`, the CLI tries the PDF text layer. Use `--psm 7` for a single line or `--psm 6` for a block. Empty output triggers a second pass in sparse text mode.

An alternative tested on Windows is to run `python -m pip install tesserocr pillow pypdfium2` in a separate Python environment. Set `GEN_TESSDATA` to a folder containing `ara.traineddata`, `fra.traineddata` and `spa.traineddata` from [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast). Use `--ocr` for PDFs. Have a qualified reader check historical Maghrebi handwriting. Import any corrected transcription separately and keep its original provenance.

## Storage and exchange

- `documents` stores originals by hash. `case.sqlite3` holds snapshots and recovery checkpoints. Files are unencrypted. Use a protected volume, avoid synced folders and symlinks, and back up the whole case after closing it. Large cases can accumulate substantial snapshots. The CLI refuses case directories inside this project or a Git worktree.
- `export` regenerates `report/index.html`, the Obsidian vault at `report/vault`, `report/tree.ged` and `report/state.json`. Keep your annotations elsewhere. Every report may include living people. The map uses approximate town centres, a modern coastline, historical research routes and a date filter.
- Import with `python gen.py --case DIRECTORY ged file.ged`, preferably into an empty case. Imported links start as hypotheses. GEDCOM 5.5.1 export uses UTF-8, one family per link and SOUR/PAGE references. It includes all people but only accepted links by default. `--include-unverified` adds other eligible links with `STAT challenged`. Some readers ignore that flag. Unspecified parent roles, stepparents, unions, custom fields and some events or citations do not round-trip faithfully. Long fields are shortened. Keep the original and the database.
- `python gen.py gramps-preview` reads the first page of people from a local Gramps Web server on port 5555 using `GRAMPS_TOKEN` from the environment. Check your server's [local Swagger schema](https://www.grampsweb.org/user-guide/settings/). This preview makes no edits or sync operations. Its output may be private.

## Regional packs and testing

Copy `regions/ma.json` to `regions/xx.json` and select it with `init` and `--region xx`. Define `places` (name, latitude, longitude and aliases), `names`, `terms`, `zones`, `default_zone`, `periods`, `local_periods` and `sources`. Date ranges are inclusive and may overlap. Language rules and map bounds still favour Morocco. Document new resources using the format in `docs/Sources.md`.

```powershell
python -m unittest discover -s tests
python -m tools.bench
```

Node is optional for the viewer controls test. Token measurement and independent GEDCOM parsing require `tiktoken` and `python-gedcom` respectively. The `inventory` and `compare` tools need the reviewed clones in `.audit`. Check the [audit and attribution notes](docs/Audit.md) before redistribution. Treekit retains its included MIT license.
