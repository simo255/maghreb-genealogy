# Repository audit and design decisions

The eight shallow clones under `.audit` are excluded from the distribution. The links below identify the reviewed revisions. The review covered project structure, dependencies, critical code paths, instructions, prompts, references, fixtures and licenses. `tools/inventory.py` inventories files and Python syntax trees. This was a targeted source review. It did not cover every line or assess the security of all dependencies. No third-party plugin was installed in Codex or Claude Code.

## Five candidate foundations

### [mattprusak/autoresearch-genealogy](https://github.com/mattprusak/autoresearch-genealogy/tree/7c061e9653ec85a68ac71b0d918e90ccfafd393c) — selected foundation

230 files outside Git metadata and 250 Python definitions. The review covered `AGENTS.md`, `CLAUDE.md`, the family-history skill, the tree-expansion and audit prompts, `vault-template`, `scripts/family_tree.py` and `scripts/treekit`. The repository provides entry points for both Codex and Claude. Its `check`, `questions` and `page` commands read GEDCOM or notes locally. The model separates people, events and parent links. Checks cover date bounds, cycles, implausibly young parents and namesakes.

The weakest-link approach and separation of private data fit this project. The reader uses the Python standard library. The new engine does not need the upstream Ruby and shell utilities. Prompts guide the investigation, while the new coordinator provides persistent scheduling.

**Reused code** includes the unmodified `__init__.py`, `model.py`, `dates.py` and `check.py` in `engine/treekit` with the [MIT license and 2026 Matt Prusak copyright notice](../engine/treekit/LICENSE). The importer treats GEDCOM grades as leads. Neither `STAT proven` nor `QUAY` establishes a relationship in a new case. The independently developed interactive report is private and may show living people. Do not publish it.

### [DenisSergeevitch/ex-ussr-kinship-research](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/tree/eeb3d164321b0b40394f240ca7c84347f3b80705)

MIT, 2026 Denis Shiryaev. 242 files and 1,136 Python definitions. Reviewed `SKILL.md`, references, case initialization, register tools, archive routing, evidence audits, coverage checkpoints, GEDCOM checks and FamilySearch helpers. Both assistants can follow the text skill. The project combines Python, CSV registers, a SQLite index and optional network or browser utilities.

Its distinction between artifacts, claims, provenance groups and coverage informed the research protocol. The audit checks reported claims against records and tracks blocked work. Imperial and Soviet archive routing does not transfer directly to Morocco. No scripts, regional lists or connections were copied.

### [tomerbod/family-tree-research](https://github.com/tomerbod/family-tree-research/tree/4bb2a36cc8733e83d77aa709cd364f3abc506ac2)

MIT, 2026 Tomer Bodenstein. 23 files and 25 Python definitions. `SKILL.md` and `references/agents.md` divide work by branch. `scripts/build_tree.py` checks parents, cycles and references, caps confidence along a path and plans the next searches. Its Python tools, HTML template and Node browser helpers can support either assistant.

A single primary record can earn its highest grade. Here, one record remains `single-source`. This project adapts the ideas of branch roles, task queues and navigable reports. It excludes early publication and searches for living relatives.

### [DigitalArchivst/Open-Genealogy](https://github.com/DigitalArchivst/Open-Genealogy/tree/7086fcd754ea8d438e17e590ae837e69eb138aa5)

590 files and 511 Python definitions. The review covered `skills/gra/SKILL.md`, cases and rubrics under `skills/gra/tests`, `scripts/test_gra_fixtures.py`, assistant editions and publishing tools. The materials address informant criticism, calibration and adversarial cases. Different text editions support assistant workflows. Publishing checks use Node. Some transcription tools use Python and external services. Fixture structure tests do not measure the historical accuracy of model answers.

`RIGHTS.md` and `LICENSE-MATRIX.json` distinguish Steve Little's covered CC BY-NC-SA 4.0 work from exceptions and third-party material. **No text, code, prompts, examples or media were incorporated.** This project's original tests and protocols use the [professional GPS reference](https://bcgcertification.org/ethics-and-standards).

### [smestern/treepilot](https://github.com/smestern/treepilot/tree/745afac8699716704cbd19e076bef6343cc9f68a)

43 files and 207 Python definitions. The review covered `backend/main.py`, `gedcom_utils.py`, `research_confidence.py`, Google Books, Wikidata and other tools, plus the React, TypeScript, Vite and D3 frontend. Dependencies include FastAPI, uvicorn, httpx, python-gedcom and the Copilot SDK installed from Git.

Treepilot offers editing, history and search in an interactive interface. The confidence module sets a 0.90 threshold for automatic additions and includes a source-count component. That score alone cannot establish independent provenance. Direct integration would require its runtime and services.

The README claims MIT and references a LICENSE file absent from this snapshot. The project assumes no reuse rights and incorporates no Treepilot code or assets. Relationship inspection and journaling were developed separately.

## Additional projects and map data

- [ItIsCuthNotCup/genealogy-agent-skills](https://github.com/ItIsCuthNotCup/genealogy-agent-skills/tree/6f82faed3a8ec7f943d31afb57d4fc01ab83a5c1) — Apache 2.0 with Jacob Cuthbertson's NOTICE. Reviewed the two regional skills, `arab_mena_cli.py` and `sephardic_mizrahi_cli.py`. Useful topics include calendar arithmetic, name chains, Internet Archive and Europeana queries, and place spellings for Alliance records. Some regional guidance groups Morocco with Tunisia. Tabular arithmetic cannot establish an observed local lunar date. Leads were checked separately and functions implemented independently. No files or excerpts were redistributed.
- [cjcovell/family-tree-skill](https://github.com/cjcovell/family-tree-skill/tree/f652d36d9ffe621556e90e021c453fbf0f653f46) — MIT, contributors. A Claude plugin with a Python `verify.py` command usable from either environment. It checks structural consistency and flags branches missing a documented next step. Tested externally.
- [sliday/genealogy-research](https://github.com/sliday/genealogy-research/tree/2cd8e1be7328f4c5d462a85e62e51cfa2ec3d31d) — MIT, Stas Kulesh. Reviewed `SKILL.md`, `AGENTS.md`, `evidence_audit.py`, `gedcom_check.py`, scan handling and comparison workflows. The standalone CLI checks citations, coverage and privacy. Tested externally.
- The [Natural Earth 1:50m coastline](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_coastline.geojson) is public-domain map data clipped with `tools/coast.py`. It does not depict historical political borders.

## Measurements and limitations

Static counts used tiktoken 0.14.0, `o200k_base`, UTF-8 files and Python's normalized line endings. Individual counts exclude system instructions, tools and on-demand references. The Treepilot README is a documentation reference only. These numbers cannot rank actual Claude or Codex session costs.

| Input | Tokens |
|---|---:|
| Autoresearch family-history | 1,634 |
| ex-ussr SKILL | 6,618 |
| family-tree-research SKILL | 6,585 |
| Open-Genealogy GRA SKILL | 5,316 |
| Treepilot README | 1,709 |
| Arab / Maghreb SKILL | 4,437 |
| Sephardic / Maghrebi SKILL | 5,910 |
| sliday SKILL | 2,798 |
| cjcovell SKILL | 1,737 |
| This project's AGENTS.md alone | 102 |
| This project's CLAUDE.md alone | 68 |
| Shared English protocol in docs/agents.md | 838 |
| Synthetic C brief as indented JSON | 976 |

### GEDCOM comparison

Run `python -m tools.compare` with the reviewed snapshots. The fixture has four people, three links marked challenged for exchange and two SOUR records. All four external checkers returned zero on the baseline. The cjcovell checker flagged two endpoints without a research note. After changing the father's birth year from 1900 to 1940 for a child born around 1934, Autoresearch `check --strict` returned 1 and the other three returned 0.

This framework flagged `parent_under_12` using the same Autoresearch function. The checkers have different scopes. The independent python-gedcom 1.1.0 reader also accepted the file in strict mode. Projects without comparable interfaces were excluded from this comparison.

### Synthetic evidence decisions

`python -m tools.bench` applies nine controlled variations to a fictional link. All nine review eligibility decisions matched expectations. All eight insufficient cases were blocked. Both supplied citations contained source, origin, excerpt and locator. Four unique local searches produced zero repeats on resume. Two replays matched after removing timestamps. The deterministic test made no model calls. These figures measure the rules on constructed cases and do not estimate accuracy on real families.

### OCR

Windows tests used Tesseract 5.5.4, tesserocr, tessdata_fast and pypdfium2. Three short printed lines were each tested as an image and a PDF. All six matched after retrying empty output with sparse segmentation. Handwriting and degraded pages remain unmeasured.
