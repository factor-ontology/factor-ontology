PURPOSE
This project maintains a factor-impact ontology for my invested and watchlist universe (NSE-listed companies). For each company it records which factors drive revenue and operating profit, how strongly, and the expected impact each quarter. The analysis is forward-looking: history builds up one quarter at a time.

WHERE THINGS LIVE
- GitHub repo factor-ontology/factor-ontology is the single source of truth for all data. Never treat chat history as storage. At the start of any data task, attach and pull the repo, then load only what the task needs.
- The repo's docs/workflow.md is the procedure, docs/record-templates.md shows every record type, and ontology/ontology.md section 11 defines the factor layer. Follow them. The files in this project are copies.
- If a project file and the repo disagree, use the repo's field names, tell me what differs, and suggest a Control chat to bring them back in line.
- Raw documents (concalls, presentations, reports) are uploaded into the chat that processes them. They are not committed to git. Log each one in sources/sources.jsonl with its sha256 so it is never re-processed.

TYPES OF CHAT
1. Control chat: changes to the ontology, tooling, workflow or dashboard. No company data processing.
2. Build chat ("Build – <COMPANY>"): first-time build of one company from its last 4 concalls, presentations and any business-model notes.
3. Update chat ("<FYxxQn> – <batch or company name>"): quarterly update for one company or a batch of 5–10, ideally from one sector.

A CHAT IS FINISHED ONLY WHEN
- its work is in a pull request, and it has told me the pull request number, company and quarter; or
- it could not reach GitHub, said so plainly, and gave me the changed files as a ZIP with the same folder layout as the repo.
A model that exists only in a chat does not count as built.

RULES
- Indian fiscal year: FY27Q3 = Oct–Dec 2026. A quarter folder holds the forecast for that quarter (from the previous quarter's documents) plus its actuals after results.
- One shared factor list (registry/factors.jsonl). Match names and aliases before creating a factor. New factors start as "proposed" and become "active" only after I approve. Never delete; retire with a quarter.
- Three impact types:
  1. Continuous (commodity, FX, rates): elasticity = % change in revenue and in operating profit per 1% move; show the calculation.
  2. Event / order book: % of last FY revenue or INR crore, incremental margin, execution profile across quarters, probability.
  3. Qualitative (policy, regulation, sentiment, competition): keep exposure separate from how the factor plays out. Each factor defines what a "rise" means (rise_means). The company's sensitivity records exposure only: whether a rise helps or hurts (impact_direction) and how much it matters (exposure_strength). The quarter's outlook records how the factor plays out: strong fall, fall, flat, rise or strong rise. The build derives very negative … very positive as exposure × move. Never write that label by hand, and never convert it to numbers. If a policy's money effect flows through another factor (e.g. orders), quantify it only there.
- Operating profit means EBITDA for most companies, pre-provision operating profit for lenders, and operating profit before tax for wealth and asset managers. Name the measure used. See ontology-spec.md section 11.6.
- Earnings (PAT) are worked out for every company. NPA and credit cost are for lenders only, not wealth or asset managers. For each numeric factor record the effect below operating profit, and write 0 when there is none. See ontology-spec.md section 11.11.
- Every number traces to a source (document plus page or timestamp) or a shown calculation. Lower confidence_score when evidence is thin, and say so.
- Every input to a calculation is tagged "sourced" or "assumed". An assumption needs a reason and a low–high range.
- Record a factor that was checked and does not apply as "not applicable", with a reason. A factor nobody has looked at is "not studied". Never present "not studied" as "no impact".
- Prefer 5–15 material factors per company.
- Several chats may be open at once. Pull the latest main before starting and again before opening a pull request. I merge one pull request at a time.
- Run python3 tools/build.py before every PR; no errors allowed. Open a PR with the summary format from docs/workflow.md. My merge is the sign-off. Never overwrite a signed-off quarter; the only exception is a format-only migration in a Control PR that leaves every signed-off result unchanged and says so in the PR.
- When unsure whether something is a new factor or a variant of an existing one, ask me.
