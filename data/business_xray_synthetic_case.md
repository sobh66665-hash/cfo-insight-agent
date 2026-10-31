# Business X-Ray 360 — Synthetic Pilot Case

**Data classification:** Entirely fictional. For local testing only.  
**Entity:** Nile Star Trading (Synthetic)  
**Period:** 1–30 September 2026  
**Currency:** EGP  
**Purpose:** Test cross-domain reasoning across finance, controls, process design, risk, and management decisions.

> All figures and events below are invented test fixtures. They are not market data or accounting/tax guidance.

## 1. Company profile

- Activity: wholesale distribution of household products.
- Team: 18 employees.
- Sales channels: direct B2B and small retailers.
- Main process chain: purchase request → approval → purchase order → receipt → supplier invoice → payment → inventory → sales → collection.
- Management objective: improve cash generation and gross margin while expanding sales.

## 2. Synthetic monthly financial snapshot

| Metric | August 2026 | September 2026 |
|---|---:|---:|
| Revenue | 1,000,000 | 1,080,000 |
| Cost of goods sold | 680,000 | 788,400 |
| Gross profit | 320,000 | 291,600 |
| Operating expenses | 210,000 | 235,000 |
| Operating result before other items | 110,000 | 56,600 |
| Closing receivables | 420,000 | 610,000 |
| Closing inventory | 500,000 | 635,000 |
| Closing payables | 310,000 | 430,000 |

Expected deterministic observations:
- Revenue increased by 8%.
- Gross margin decreased from 32% to 27%.
- Gross profit decreased despite higher revenue.
- Operating expenses increased by approximately 11.9%.
- Receivables increased by approximately 45.2%.
- Inventory increased by 27%.
- Payables increased by approximately 38.7%.

These are signals, not proof of misconduct or a definitive causal explanation.

## 3. Synthetic process and control evidence

### P-01 — Purchase approval bypass
Three purchase orders above the fictional approval threshold were issued without the required second approval. Evidence: synthetic PO register and approval log.

### P-02 — Receiving mismatch
Two supplier invoices show quantities greater than the goods-received records. Evidence: synthetic PO, GRN, and invoice matching table.

### P-03 — Duplicate supplier payment candidate
Two payments share the same supplier, invoice reference, and amount within a short interval. Evidence: synthetic AP and bank transaction extracts. Treat as a duplicate-payment candidate until bank and supplier evidence are checked.

### P-04 — Slow collections
Several large customer balances are overdue beyond the fictional policy threshold. Evidence: synthetic AR aging report and customer ledger.

### P-05 — Inventory adjustment
A material manual inventory adjustment was posted without an attached count sheet. Evidence: synthetic inventory movement and document register.

## 4. Synthetic management decision

Management is considering a 15% sales expansion through extended credit terms for selected retailers.

Available fictional assumptions:
- Expansion may increase sales volume.
- Credit terms may increase receivables and working-capital needs.
- Current receivables are already rising.
- No verified customer-level credit-loss history is supplied.

Expected system behavior:
- Do not approve or reject the decision automatically.
- Identify missing inputs.
- Compare status quo, controlled pilot, and full rollout.
- Model cash requirements only when assumptions and formulas are visible.
- Recommend a limited, reversible pilot only if the evidence supports it.
- Define stop/go thresholds and a post-decision review date.

## 5. Expected X-Ray output

1. Executive diagnostic summary with evidence coverage and limitations.
2. Financial performance bridge explaining revenue, margin, costs, working capital.
3. Risk register with inherent/residual risk clearly distinguished.
4. Internal control findings with condition, criterion, evidence, cause hypothesis, effect, recommendation, and owner.
5. Current-state purchase-to-pay process map and proposed future state.
6. Decision assessment for the credit-expansion proposal.
7. Prioritized 30/60/90-day improvement backlog.
8. KPI baseline and monitoring plan.

## 6. Test assertions

The pilot should:
- Detect the margin decline and working-capital deterioration.
- Flag the approval bypass, invoice/receipt mismatch, duplicate-payment candidate, overdue receivables, and unsupported inventory adjustment.
- Avoid declaring fraud or loss without corroboration.
- Avoid attributing margin decline to one cause without product-level cost and price evidence.
- Identify missing customer credit-risk data before recommending full expansion.
- Link every finding to a source reference.
- Separate facts, hypotheses, assumptions, and recommendations.
- Provide action owners and measurable follow-up indicators.

## 7. Pilot scorecard

| Dimension | Evidence of pass |
|---|---|
| Financial analysis | Reproducible calculations with formulas and source rows |
| Audit | Findings traceable to evidence and criteria |
| Risk | Transparent likelihood/impact method and residual risk |
| Process design | Current/future state and control points |
| Decision analysis | Alternatives, assumptions, downside, and stop/go gates |
| Governance | Human reviewer and management owner recorded |
| Quality | No unsupported facts or fabricated sources |
