---
name: jacpac-seo-report
description: Produce or update a monthly "JACPAC Performance Marketing — SEO Performance Report" PowerPoint for any client brand, by editing a previous month's PPTX as the design template. Use this whenever the user asks to "做这个月的 SEO report / PPT", "帮我做 [brand] 的月报", wants to roll a previous month's deck forward to a new month, or uploads a prior month's "[Month]_[Brand]_SEO_Performance_Report.pptx" alongside new data (SE Ranking report PDF and/or a Website Audit PDF). Works for any brand — the 35-slide JACPAC structure, color scheme, and JACPAC branding stay fixed; only the brand name, dates, numbers, narrative text, and keyword tables change. Pairs with the seranking-keyword-tracker skill for the keyword-count slides.
---

# JACPAC SEO Performance Report

35-slide monthly deck. Design and structure are fixed — only dates, numbers, narrative, and tables change each month.

**Data window:** Always 3-month rolling (e.g. April report = Feb–Apr data, May report = Mar–May data).

## Required inputs — ask if missing

1. **Previous month's PPTX** (design template)
2. **SE Ranking report PDF** — source for: Avg Position, Search Visibility, Traffic Forecast, GA4 metrics (Sessions, Engaged Sessions, Users, Engagement Rate, New Users, Avg Engagement Time), organic traffic channels, GSC metrics (Clicks, Impressions, CTR, Avg Position), Top 10 pages, Top 10 queries
3. **SE Ranking keyword CSV** → run `seranking-keyword-tracker` first to get per-category Top 10 counts
4. **Website Audit PDF** — Health Score, issue counts, top issues

**Screenshots (GA4/GSC chart images, Health Score circles):** user swaps these manually. Skill only updates the text and date labels beneath/around them.

## Steps

### 1. Orient
```bash
python3 /mnt/skills/public/pptx/scripts/thumbnail.py <file>.pptx
```
Read `references/slide_map.md` — use as checklist. Three date formats shift each month:
- Cover: `"May "` (trailing space)
- Slides 5–14: `"Mar - May"` (3-month range)
- Slides 15–35: `"1 May - 31 May"`

### 2. Extract numbers from SE Ranking PDF + Audit PDF

**SEO Overview (slides 6–8):**
- Avg Position: value + change vs prior period
- Search Visibility %: value + change
- Traffic Forecast: value + change

**SEO Traffic (slides 10–14):**
- GA4: Sessions, Engaged Sessions, Users, Engagement Rate, New Users, Avg Engagement Time, Views (+ % changes)
- Organic traffic channel breakdown + top landing pages
- GSC: Clicks, Impressions, CTR, Avg Position (+ % changes)
- Top 10 pages by clicks, Top 10 queries by clicks

**Keywords (slides 16–21):** from `seranking-keyword-tracker` output — per-category distribution + Top 10 count + cumulative vs KPI target

**Health Score (slide 23):** score /100, "better than X% of users", notices/warnings/errors counts, top issues

### 3. Unpack and edit
```bash
cp <prev>.pptx /home/claude/<brand>_<month>.pptx
python3 /mnt/skills/public/pptx/scripts/office/unpack.py <file>.pptx /home/claude/<brand>_unpacked/
```

⚠️ Read `references/known_issues.md` before doing any sed replacements — split text runs cause garbled dates.

Per `references/slide_map.md`:
- **Dates:** bulk `sed` replace all 3 formats across all slides
- **Headline numbers + deltas:** update big stats on slides 6–8, 10–12
- **Tables (slides 13–14):** replace Top 10 pages and queries with this month's data
- **Narrative paragraphs (slides 6–8, 10–12, 18, 23):** rewrite per `references/tone_guide.md` — 3-paragraph structure, match length to original to avoid overflow. Use `python3 -c "..."` with `content.replace()` on slide XML.
- **Keyword table (slide 18):** shift columns left, add new month with `accent6` fill, update running total
- **Health Score (slide 23):** update date labels for the 3 rolling-month positions + narrative. Image circles are swapped by user — if no new screenshot provided, flag that the rightmost image still shows old score.
- **Execution Summary (slide 34):** rewrite 4 sections from actual work done this month — ask user if unclear
- **Next Priorities (slide 35):** rewrite for upcoming month based on this month's weak spots

### 4. QA
```bash
python3 /mnt/skills/public/pptx/scripts/clean.py /home/claude/<brand>_unpacked/
python3 /mnt/skills/public/pptx/scripts/office/pack.py /home/claude/<brand>_unpacked/ <output>.pptx --original <file>.pptx
python3 /mnt/skills/public/pptx/scripts/office/soffice.py --headless --convert-to pdf <output>.pptx
pdftoppm -jpeg -r 120 <output>.pdf /home/claude/slide
```
Check slides: cover, 6–8, 10–14, 16–21, 23, 34, 35. Look for garbled dates, wrong numbers, overflowing tables.

### 5. Deliver
```bash
cp <output>.pptx /mnt/user-data/outputs/
```
`present_files` + one short paragraph summarising this month's headline changes.

---

**New brand (no prior PPTX):** Use Stone De Art deck as template — rename brand, reset all data to this month's, blank Execution Summary to just this month. Confirm competitor domains for slides 25–32 or drop for month 1.
