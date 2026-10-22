# CFO Insight — Free Financial Publications Workflow

**Status:** Proposed workflow; internal review only. Not a production automation or live Webflow integration.

## Goal
Maintain a curated stream of recently released, genuinely free financial publications with useful Arabic and English descriptions and direct links to original publishers.

## Weekly workflow
1. Discover publications from the official source catalog in `config/publication_sources.json` and the publishers' own publication/news pages.
2. Prefer items released/updated in the last 30 days. Record the date and timezone/date format as shown by the publisher; do not infer missing dates.
3. Verify that the full report, guide, research paper, dataset, or educational resource is accessible without payment. Clearly label any free registration requirement. Exclude abstracts, trials, paid standards, and landing pages that do not provide the full item.
4. De-duplicate by canonical URL and normalized title.
5. Produce an Arabic and English draft using the required fields in `.github/agents/financial-publications-researcher.md`.
6. Attach the direct original source link and a concise access-evidence note.
7. Submit candidates for human review. Reject or revise anything with an unsupported claim, missing source/date, ambiguous access terms, weak relevance, or excessive copied text.
8. Keep all output in draft status until a reviewer approves it.

## Editorial acceptance checklist
- [ ] Original publisher verified.
- [ ] Title, publisher, date and direct URL match the source.
- [ ] Full item is free to access; access conditions are stated accurately.
- [ ] Publication is relevant to CFO Insight audiences and not merely promotional.
- [ ] Arabic and English introductions are accurate, useful, and independently readable.
- [ ] Key takeaways are faithful to the publication and clearly presented as a summary.
- [ ] Copyright, attribution and reuse restrictions are respected.
- [ ] Duplicate check completed.
- [ ] No personalized financial, tax, legal or investment advice is presented.
- [ ] Reviewer approval recorded.

## Website integration and safety gates
The current CFO Insight Webflow site has no CMS collections configured, and this repository's MVP README says external integrations and automated sharing are not implemented. Therefore, the current baseline must create reviewable draft artifacts only. It must not claim that a Webflow CMS post has been created until a verified integration exists.

Before automatic creation of Webflow CMS draft items can be enabled:
1. Create and approve a Webflow CMS collection for financial publications with fields for bilingual title/slug, bilingual summary, publisher, publication date, category, source URL, access status, and editorial status.
2. Configure a least-privilege Webflow API credential as a GitHub Actions secret; never commit it or print it in logs.
3. Add a tested adapter that creates **draft/unpublished** CMS items only.
4. Add retry limits, rate limiting, safe error logging, idempotency by canonical URL, and tests for duplicate prevention and draft status.
5. Verify API permissions and test against a non-production/draft item.
6. Keep Webflow publishing and site navigation changes disabled. Publishing requires separate explicit approval.

## Suggested review metrics
- Number of verified candidates per week.
- Percentage with confirmed full free access.
- Duplicate rate.
- Percentage accepted after editorial review.
- Source-link validity and publication-date completeness.
- Arabic/English editorial correction rate.
