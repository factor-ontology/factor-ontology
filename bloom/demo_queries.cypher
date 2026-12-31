// Factor-ontology Cypher cheat-sheet.
// Paste one query at a time into Neo4j Query (Aura console). Set parameters first, e.g.
//   :param entity_id => 'ghcl'
//   :param factor_id => 'thermal_coal_price_imported'
//   :param node_id   => 'soda_ash'
//   :param quarter   => 'FY27Q2'
// Every node has labels :Node and its node_type, a unique `id`, and a readable `display_name`.
// Lines starting with "// @" are read by tools/neo4j_smoke.py, which runs every query in CI.

// @1 What drives a company this quarter, largest EBITDA effect first
MATCH (c:CorporateEntity {id: $entity_id})-[:HAS_FACTOR_SENSITIVITY]->(s:FactorSensitivitySnapshot)
      -[:MEASURES_FACTOR]->(f:Factor)
WHERE s.fiscal_quarter_label = $quarter
RETURN f.factor_name AS factor, s.factor_type AS type,
       s.revenue_elasticity AS rev_elasticity, s.ebitda_elasticity AS ebitda_elasticity,
       s.computed_qualitative_impact AS qualitative,
       round(s.computed_revenue_impact_pct, 2) AS revenue_impact_pct,
       round(s.computed_ebitda_impact_pct, 2) AS ebitda_impact_pct,
       s.confidence_score AS confidence
ORDER BY abs(coalesce(s.computed_ebitda_impact_pct, 0)) DESC;

// @2 Who is exposed to a factor (latest quarter), strongest first
MATCH (c:CorporateEntity)-[r:SENSITIVE_TO]->(f:Factor {id: $factor_id})
RETURN c.display_name AS company, r.latest_quarter AS quarter, r.impact_sign AS direction,
       r.ebitda_elasticity AS ebitda_elasticity, round(r.computed_ebitda_impact_pct, 2) AS ebitda_impact_pct
ORDER BY coalesce(r.abs_ebitda_elasticity, r.abs_ebitda_impact_pct, 0) DESC;

// @3 Universe scoreboard: net expected impact per company for a quarter
MATCH (c:CorporateEntity)-[:HAS_AGGREGATE_IMPACT]->(a:AggregateImpactSnapshot {fiscal_quarter_label: $quarter})
OPTIONAL MATCH (c)-[u:IN_UNIVERSE]->(:InvestmentUniverse)
RETURN c.display_name AS company, u.universe_status AS status,
       a.net_revenue_impact_pct AS revenue_pct, a.net_ebitda_impact_pct AS ebitda_pct,
       a.qualitative_net_label AS qualitative, a.top_negative_factor_id AS top_drag,
       a.top_positive_factor_id AS top_lift
ORDER BY a.net_ebitda_impact_pct;

// @4 Which factors measure a commodity / input / market node, and who is exposed through them
MATCH (f:Factor)-[:REPRESENTS]->(n:Node {id: $node_id})
OPTIONAL MATCH (c:CorporateEntity)-[r:SENSITIVE_TO]->(f)
RETURN n.display_name AS node, f.factor_name AS factor, collect(DISTINCT c.display_name) AS companies;

// @5 Shared factors: drivers that hit more than one company (contagion map)
MATCH (c:CorporateEntity)-[r:SENSITIVE_TO]->(f:Factor)
WITH f, collect(c.display_name) AS companies,
     sum(CASE WHEN r.impact_sign = 'negative' THEN 1 ELSE 0 END) AS hurt,
     sum(CASE WHEN r.impact_sign = 'positive' THEN 1 ELSE 0 END) AS helped
RETURN f.factor_name AS factor, size(companies) AS n_companies, hurt, helped, companies
ORDER BY n_companies DESC, factor;

// @6 Companies that share drivers with a given company
MATCH (c:CorporateEntity {id: $entity_id})-[:SENSITIVE_TO]->(f:Factor)<-[:SENSITIVE_TO]-(peer:CorporateEntity)
WHERE peer <> c
RETURN peer.display_name AS peer, collect(f.factor_name) AS shared_factors, count(f) AS n
ORDER BY n DESC;

// @7 Evidence trail: calculation and source pages behind each number for a company
MATCH (c:CorporateEntity {id: $entity_id})-[:HAS_FACTOR_SENSITIVITY]->(s:FactorSensitivitySnapshot)
OPTIONAL MATCH (s)-[e:EVIDENCED_BY]->(d:SourceDocument)
RETURN s.factor_id AS factor, s.fiscal_quarter_label AS quarter, s.calculation AS calculation,
       s.evidence_locator AS pages, collect(d.display_name) AS documents
ORDER BY factor;

// @8 Weak spots: large expected effects resting on low confidence
MATCH (s:FactorSensitivitySnapshot)
WHERE s.confidence_score < 0.5 AND abs(coalesce(s.computed_ebitda_impact_pct, 0)) >= 1
RETURN s.entity_id AS company, s.factor_id AS factor, s.fiscal_quarter_label AS quarter,
       round(s.computed_ebitda_impact_pct, 2) AS ebitda_impact_pct, s.confidence_score AS confidence
ORDER BY abs(s.computed_ebitda_impact_pct) DESC;

// @9 Factor trend: how a factor's sensitivity and impact moved quarter by quarter
MATCH (c:CorporateEntity)-[:HAS_FACTOR_SENSITIVITY]->(s:FactorSensitivitySnapshot)-[:MEASURES_FACTOR]->(f:Factor {id: $factor_id})
RETURN c.display_name AS company, s.fiscal_quarter_label AS quarter, s.change_classification AS change,
       s.ebitda_elasticity AS ebitda_elasticity, round(s.computed_ebitda_impact_pct, 2) AS ebitda_impact_pct
ORDER BY company, quarter;

// @10 Qualitative view: policy and sentiment ratings across the universe (never summed with numbers)
MATCH (c:CorporateEntity)-[:HAS_FACTOR_SENSITIVITY]->(s:FactorSensitivitySnapshot {factor_type: 'qualitative'})
      -[:MEASURES_FACTOR]->(f:Factor)
RETURN f.factor_name AS factor, s.fiscal_quarter_label AS quarter, s.computed_qualitative_impact AS rating, collect(c.display_name) AS companies
ORDER BY factor, rating;

// @11 Factors still waiting for approval, and where they are already used
MATCH (f:Factor {status: 'proposed'})
OPTIONAL MATCH (c:CorporateEntity)-[:SENSITIVE_TO]->(f)
RETURN f.factor_name AS factor, f.factor_category AS category, collect(c.display_name) AS used_by;

// @12 Ecosystem neighbourhood of a company, two hops (for the graph view)
MATCH p = (c:CorporateEntity {id: $entity_id})-[:SENSITIVE_TO]->(:Factor)-[:REPRESENTS]->()
RETURN p
UNION
MATCH p = (c:CorporateEntity {id: $entity_id})-[:CONSUMES|GENERATES_REVENUE_FROM|OWNS_FACILITY|SUPPLIES_TO|SERVES_CUSTOMER_SEGMENT]->()
RETURN p;

// @13 Which commit is loaded
MATCH (m:ExportMeta) RETURN m.commit AS commit, m.exported_at AS exported_at,
       m.node_count AS nodes, m.relationship_count AS relationships;
