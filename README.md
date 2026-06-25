# JACPAC Report Skills

Claude Code skills for producing the monthly JACPAC SEO Performance Report.

## Skills included

### `jacpac-seo-report`
Rolls forward the monthly 35-slide JACPAC SEO PowerPoint for any client brand. Provide last month's PPTX + SE Ranking report PDF + Website Audit PDF — the skill updates all dates, numbers, narrative text, and tables. GA4/GSC chart screenshots are swapped manually.

### `seranking-keyword-tracker`
Processes the SE Ranking keyword CSV export to produce per-category Top 10 counts and distribution tables. Run this first before `jacpac-seo-report`.

## Usage

1. Clone or download this repo
2. Install the skills into Claude Code
3. Each month: provide the 3 input files and invoke `jacpac-seo-report`

## Input files required each month

- Previous month's PPTX (design template)
- SE Ranking report PDF (3-month rolling window, e.g. Feb–Apr for April report)
- Website Audit PDF
- SE Ranking keyword CSV (feed into `seranking-keyword-tracker` first)
