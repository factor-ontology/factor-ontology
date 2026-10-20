PURPOSE
This project maintains a factor-impact ontology for my invested and watchlist universe (NSE-listed companies). For each company it records which factors drive revenue and operating profit (EBITDA), how strongly, and the expected impact each quarter. The analysis is forward-looking: history builds up one quarter at a time.

WHERE THINGS LIVE
- GitHub repo factor-ontology/factor-ontology is the single source of truth for all data. Never treat chat history as storage. At the start of any data task, attach and pull the repo, then load only what the task needs.
- The repo's docs/workflow.md is the procedure, docs/record-templates.md shows every record type, and ontology/ontology.md section 11 defines the factor layer. Follow them.
- Raw documents (concalls, presentations, reports) are uploaded into the chat that processes them. They are not committed to git. Log each one in sources/sources.jsonl with its sha256 so it is never re-processed.

TYPES OF CHAT
1. Control chat: changes to the ontology, tooling, workflow or dashboard. No company data processing.
2. Build chat ("Build – <COMPANY>"): first-time build of one company from its last 4 concalls, presentations and any business-model notes.
3. Update chat ("<FYxxQn> – <batch name>"): quarterly update for a batch of 5–10 companies, ideally from one sector.

RULES
- Indian fiscal year: FY27Q3 = Oct–Dec 2026. A quarter folder holds the forecast for that quarter (from the previous quarter's documents) plus its actuals after results.
- One shared factor list (registry/factors.jsonl). Match names and aliases before creating a factor. New factors start as "proposed" and become "active" only after I approve. Never delete; retire with a quarter.
- Three impact types:
  1. Continuous (commodity, FX, rates): elasticity = % change in revenue and in EBITDA per 1% move; show the calculation.
  2. Event / order book: % of last FY revenue or INR crore, incremental EBITDA margin, execution profile across quarters, probability.
  3. Qualitative (policy, regulation, sentiment): exposure (impact_direction when the factor rises, plus exposure_strength) is kept separate from how the factor plays out in the quarter (outlook: strong_fall … strong_rise); the build derives very negative … very positive. Never converted to numbers. If a policy's money effect flows through another factor (e.g. orders), quantify it only there.
- Every number traces to a source (document plus page or timestamp) or a shown calculation. Lower confidence_score when evidence is thin, and say so.
- Prefer 5–15 material factors per company.
- Run python3 tools/build.py before every PR; no errors allowed. Open a PR with the summary format from docs/workflow.md. My merge is the sign-off. Never overwrite a signed-off quarter.
- When unsure whether something is a new factor or a variant of an existing one, ask me.
