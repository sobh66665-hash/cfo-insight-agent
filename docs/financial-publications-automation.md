# CFO Insight — Weekly Publication Discovery Automation

## What runs
The GitHub Actions workflow `.github/workflows/weekly-publications-discovery.yml` is scheduled for Mondays at 05:00 UTC and can also be run manually. It visits only the official index URLs in `config/publication_sources.json`, extracts a small number of relevant same-domain links, de-duplicates candidates, and writes a dated JSON queue under `data/publications/inbox/`. The workflow opens or updates a review-only pull request for that queue.

## What it does not do
- It does not use an LLM to write Arabic or English summaries.
- It does not establish a publication date from a listing page.
- It does not verify that the full publication is free to access.
- It does not assess reuse rights or provide financial/tax/legal advice.
- It does not create or publish Webflow CMS items. The current site has no CMS collection configured and no verified Webflow CMS adapter in this repository.

Each record is explicitly marked `needs_review`, `access_status: unverified`, and `date_verification: not_checked`. These labels must not be upgraded automatically.

## Human review before website entry
A reviewer must open the original publication URL and verify its title, publisher, date, full-text access conditions, relevance, copyright/reuse terms, and summary accuracy. Only then should an editor prepare the bilingual introductions and key takeaways described in `.github/agents/financial-publications-researcher.md`.

## Permissions
The workflow uses the repository-scoped `GITHUB_TOKEN` and requests only `contents: write` and `pull-requests: write` for creating a candidate-queue PR. It has no Webflow token, no client-data access, and no permission or step for publishing website content. Workflow activation requires merging the workflow code into a branch where GitHub Actions is enabled; this PR itself does not activate the schedule.
