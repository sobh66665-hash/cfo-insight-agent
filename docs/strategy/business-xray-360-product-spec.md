# Business X-Ray 360 — Product & Operating Specification

**Program:** CFO Insight — Service First / Bold  
**Status:** Internal working specification; not a professional assurance opinion or production service.  
**First release:** Synthetic-data pilot.

## 1. Product thesis

Business X-Ray 360 is a structured diagnostic service that builds an evidence-linked view of a business across finance, operations, governance, internal controls, risk, strategy, and performance. It does not replace management, statutory audit, legal advice, or licensed professional judgment.

The output is not a generic AI-generated report. It is a prioritized, traceable diagnostic: observation → evidence → criterion/expectation → cause hypothesis → impact → confidence/limitations → recommendation → owner → target date → measure.

## 2. Target customer and initial boundary

Initial design customer: a small trading/distribution business with purchasing, inventory, sales, receivables, payables, cash/bank, and a small management team.

Initial pilot uses synthetic data only. No customer production data until security, privacy, tenant isolation, retention, human review, and contractual controls are independently checked.

## 3. Diagnostic domains

1. **Financial health:** revenue, gross margin, operating costs, liquidity, receivables, payables, working capital, cash-flow quality.
2. **Internal audit & controls:** control design, control operation, segregation of duties, authorization, reconciliations, evidence quality, issue follow-up.
3. **Enterprise risk:** risk identification, likelihood/impact, existing controls, residual risk, response owner, monitoring indicator.
4. **Process design:** process inventory, current-state map, handoffs, bottlenecks, rework, failure points, control points, proposed future state.
5. **Decision intelligence:** decision statement, alternatives, assumptions, constraints, expected outcomes, downside cases, sensitivity, approval, post-decision review.
6. **Performance & strategy:** objectives, KPIs, baselines, targets, actuals, variance, drivers, corrective actions.
7. **Governance & organization:** roles, decision rights, policies, accountability, management cadence, escalation routes.

## 4. Standard engagement workflow

1. Scope and acceptance: agree entity, period, domains, exclusions, criteria, access, confidentiality, and deliverables.
2. Intake: collect structured data, documents, interviews, process descriptions, and management objectives.
3. Data quality gate: completeness, validity, period consistency, currency, duplicates, reconciliations, and source traceability.
4. Diagnostic: perform deterministic calculations and rule-based tests; use AI to classify, summarize, identify hypotheses, and explain—not invent evidence.
5. Challenge: test contradictory evidence, alternative explanations, and false positives.
6. Professional review: qualified reviewer validates findings, materiality, wording, and limitations.
7. Prioritization: rank by impact, likelihood, urgency, confidence, effort, and dependencies.
8. Design: produce future-state process, control design, decision options, and implementation actions.
9. Management response: management accepts, rejects, or modifies recommendations and assigns accountable owners.
10. Follow-up: measure implementation and outcomes against a documented baseline.

## 5. Required finding record

Every finding must contain:
- Finding ID and domain.
- Clear condition (what was observed).
- Evidence references and source period.
- Criterion (policy, contract, control objective, approved target, or explicitly stated benchmark).
- Cause: confirmed or hypothesis; never present an untested hypothesis as fact.
- Effect/risk and impact rationale.
- Likelihood and severity, with scoring method disclosed.
- Confidence and limitations.
- Recommendation and alternatives.
- Management response.
- Owner, due date, status, and closure evidence.

## 6. Decision assessment record

For each material decision:
- Decision question and decision owner.
- Options considered, including status quo.
- Objective and constraints.
- Inputs, source, date, and quality.
- Assumptions and uncertainty.
- Expected financial and operational effects.
- Downside/base/upside scenarios.
- Sensitivity and break-even analysis where data supports it.
- Risks, reversibility, dependencies, and opportunity cost.
- Recommendation with rationale.
- Approval record and post-decision review date.

## 7. Process design deliverables

For each selected process:
- Scope, trigger, start/end, customer/supplier.
- Current-state steps and handoffs.
- Roles and decision rights.
- Systems and documents.
- Cycle time, queue time, rework, error and cost measures where available.
- Failure modes and controls.
- Future-state flow.
- RACI / responsibility matrix.
- Control points and exception paths.
- Implementation backlog and outcome measures.

## 8. AI and human responsibility model

AI may extract, classify, reconcile, calculate through deterministic services, draft, compare, and flag exceptions. AI must show sources and uncertainty. It cannot independently issue an audit opinion, assert fraud, approve management decisions, post financial entries, alter source records, or close findings.

Human reviewers own professional conclusions and client deliverables. Management owns business decisions and implementation. High-impact actions require explicit authorization and durable audit logging.

## 9. First pilot acceptance criteria

The synthetic pilot passes only when:
- Every material finding links to one or more identifiable evidence items.
- Missing or conflicting data is surfaced, not silently imputed.
- Financial calculations are reproducible and use decimal-safe logic.
- At least one financial, one process, one control, and one decision-related issue are correctly identified in the designed test case.
- The system distinguishes confirmed facts from hypotheses.
- Findings are prioritized using a disclosed method.
- Recommendations have owners, actions, and measurable outcomes.
- Human review and approval are represented in the workflow.
- Tenant boundaries and authorization tests pass before any real client data is allowed.

## 10. Initial scope exclusions

No autonomous execution, statutory audit opinion, fraud determination, legal or tax opinion, regulatory certification, automatic bank connection, production client uploads, or unreviewed external report distribution.

## 11. Product metrics

Track diagnostic completeness, evidence coverage, unsupported-claim rate, false-positive rate, reviewer correction rate, time-to-diagnostic, action acceptance, action completion, measurable outcome, delivery cost, gross margin, and client renewal.

## 12. First vertical

Start with trading/distribution. Do not generalize the data model to every industry before the pilot reveals which concepts are reusable.
