# Research framework progress

- Added an offline PDF association graph with source grouping, Arabic name-chain hints, place routing, quoted page offsets and annotations. See [network analysis](docs/Network.md) for the scoring limits and test procedure.
- Added generic research-quality upgrades: optional `reading_status` gating (`scan-verified`, `ocr`, `inventory`, `hypothesis`, `failed`) in `engine/case.py`, linear register/requisition chronological calibration (`engine/calibrate.py`, `gen.py calibrate`), bilingual gazette / land-registry / archival-split rules in `docs/agents.md` and `docs/Morocco.md`, and 4 Moroccan official/OCR/archive entries in `docs/Sources.md` (37 total).

- Cloned all five shallow snapshots under ignored .audit. Reviewed licensing, instruction conflicts, architecture and key source paths. Selected Autoresearch's offline readers and checks, copied with MIT notice.
- Design decision: one local SQLite writer, bounded read-only workers, no silent external disclosure or automatic acceptance. Separate explicit attestation from mechanically checked evidence.
- Additional audit of three proposed repositories, including both Maghreb skills. GAMT and AIU routes checked. Eight upstream snapshots in total. See [audit](docs/Audit.md).
- Implemented local cases, CLI intake, original files, query logs, checkpoints, explicit consent for online work, bounded parallel workers and optional local AI prompts. Agent host instructions are in AGENTS.md and CLAUDE.md.
- Implemented named documentary evidence screening, overlap checks, dispute flags, human review and revision invalidation. Register expansion uses assigned IDs. Search results and model output remain leads.
- Added multilingual search forms, calendar conversion in both directions, regional routing data and [27 documented resources](docs/Sources.md). Only the Moroccan pack is supplied.
- Implemented private HTML, approximate event map with modern coastline and date filter, timeline, Markdown vault, GEDCOM subset, JSON export and read-only local Gramps preview.

## Verification on this workstation

- Python 3.12.10. 30 tests passed including parallel execution, interruption, cycles, evidence handling, import/export, CLI intake and JavaScript controls in a Node DOM stub.
- Two public queries for the generic phrase Archives marocaines returned five metadata hits each on Internet Archive and Gallica. No family data used.
- Six short printed OCR checks matched after fixing Arabic rendering and retrying empty results with sparse segmentation. No manuscript accuracy estimate.
- Static token counts, synthetic decision matrix, four external GEDCOM checks, independent strict reader and reproducibility results in docs/Audit.md. No comparative accuracy advantage claimed.

## Outstanding work and limitations

- No live llama.cpp inference, Gramps Web server, Claude Code session or browser rendering test. Client contracts and controls tested using mocks or a lightweight DOM. Model role separation is not independent historical testimony. Runtime model budgets outside the CLI are not controlled.
- No real family data, restricted portals, orders, onsite files or paid services tested. Public adapters retrieve metadata, not full document collections. Historical manuscripts still require skilled readers. Gazetteer and language coverage are examples, not exhaustive.
- The geographic display does not reconstruct political boundaries. The GEDCOM subset does not preserve every structure. Preserve the original and SQLite case. Files are private by convention and storage location, not encrypted by this tool.
- Future work includes dated boundary layers, broader regional packs, controlled correction of disputed assertions, more OCR evaluation and real deployments of the optional integrations.

