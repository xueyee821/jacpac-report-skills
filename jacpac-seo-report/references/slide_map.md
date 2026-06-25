# Slide Structure Map (35 slides)

Based on the Stone De Art monthly report structure. Slide numbers refer
to position in the deck (1-indexed). "Date format" shows how date
ranges appear in that slide's title area.

| # | Slide | Content | Data source | Date format |
|---|-------|---------|-------------|-------------|
| 1 | Cover | "<Month> SEO REPORT", Prepared for <Brand>, Prepared by <name/role> | — | "<Mon> " (e.g. "May ") |
| 2 | Table of Contents | 1. SEO Overview / 2. SEO Traffic / 3. Keyword Performance / 4. Site Audit / 5. Execution Summary | — | — |
| 3 | SEO Metrics Explained | Definitions: Average Position, Search Visibility, Traffic Forecast (what/why) | — | — |
| 4 | SEO Metrics Explained (cont.) | "Important Note" about tracked keyword pool vs full site keywords | — | — |
| 5 | SEO Overview (divider) | Section title, "Refer to the full report (PDF)" | — | "<3-month range>" e.g. "Mar - May" |
| 6 | 1. Average Position | Chart image (avg position trend) + 3 narrative paragraphs | SEO Performance PDF p.2: "Average position" stat + "Average position trend" chart | "<3-month range>" |
| 7 | 2. Search visibility | Chart image + 3 narrative paragraphs | SEO Performance PDF p.2-3: "Search visibility" stat + trend chart | "<3-month range>" |
| 8 | 3. Traffic forecast | Chart image + 3 narrative paragraphs | SEO Performance PDF p.2: "Traffic forecast" stat + trend chart | "<3-month range>" |
| 9 | SEO Traffic (divider) | Section title | — | "<3-month range>" |
| 10 | 1. Organic Traffic | GA stats (Sessions, Engaged Sessions, Users, Engagement Rate, New Users, Avg Engagement Time) + 3 paragraphs | SEO Performance PDF: "Overview" GA section (Sessions/Engaged sessions/Users/etc with % changes) | "<3-month range>" |
| 11 | 2. Organic Traffic | Channel/page breakdown + 3 paragraphs | SEO Performance PDF: Organic traffic channel table, top landing pages | "<3-month range>" |
| 12 | 3. Search Visibility (Action) | GSC stats: Clicks, Impressions, CTR, Avg Position + paragraph | SEO Performance PDF: "Search Performance Key Metrics" (Clicks/Impressions/CTR/Avg Position) | "<3-month range>" |
| 13 | 4. Top 10 Pages by Clicks | Table | SEO Performance PDF: "All pages: Sessions" or GSC pages export, sorted by clicks | "<3-month range>" |
| 14 | 5. Top 10 queries by Clicks | Table | GSC queries export, sorted by clicks | "<3-month range>" |
| 15 | Keywords (divider) | Section title | — | "1 <Mon> - <last day> <Mon>" |
| 16 | 1. Selected Keyword Ranking | Screenshot/table of selected-category keyword positions | seranking-keyword-tracker: "Selected" category sheet | "1 <Mon> - <last day> <Mon>" |
| 17 | 2. Selected Keyword Ranking Summary | Summary table (Top1/3/5/10/30/100/>100 counts for Selected) per recent months | seranking-keyword-tracker: Selected category distribution | same |
| 18 | 3. Top 10 Keyword Count | Month-by-month table of Top10 count for Selected keywords, running total vs KPI target, narrative | seranking-keyword-tracker: Selected category "Top 10" cumulative count | same |
| 19 | 4. Extra Keyword Ranking Summary | Summary table for "Material"/extra category | seranking-keyword-tracker: Material category distribution | same |
| 20 | 5. Branded Keyword Ranking Summary | Summary table for Branded category | seranking-keyword-tracker: Branded category distribution | same |
| 21 | 6. Overall Keyword Progress | Summary table across all categories (Top1/3/5/10/30/100/>100 totals) | seranking-keyword-tracker: OVERALL row | same |
| 22 | Site Audit (divider) | Section title | — | "1 <Mon> - <last day> <Mon>" |
| 23 | Website Health Score | 3 rolling-month screenshots (health score circle + issue distribution donut) + narrative | Website Audit PDF p.1: Health Score, Issue Distribution, Top Issues | same; rolling 3-month dates shown per screenshot |
| 24 | Competitor Compare | Table comparing keyword positions vs competitors | SE Ranking competitor analysis | same |
| 25-26 | <brand domain> | Own-site keyword screenshots (2 slides) | SE Ranking keyword export screenshots | same |
| 27-28 | Competitor 1 domain | Competitor keyword screenshots (2 slides) | SE Ranking | same |
| 29-30 | Competitor 2 domain | Competitor keyword screenshots (2 slides) | SE Ranking | same |
| 31-32 | Competitor 3 domain | Competitor keyword screenshots (2 slides) | SE Ranking | same |
| 33 | Execution Summary (divider) | Section title | — | same |
| 34 | Execution Summary | 4 numbered sections (Published SEO content / Keyword growth & positioning / Content optimisation / Technical stability), each with 2-3 bullet points | This month's actual work (ask user if unclear) | same |
| 35 | Next Priorities (<NextMon>) | Same 4-section structure, forward-looking | Derived from this month's weak spots + ongoing plans | — |

## Notes on date formats

Three distinct date formats appear throughout the deck:
- **3-month rolling range** (slides 5-14): e.g. "Mar - May" — covers
  the SE Ranking PDF's 3-month reporting window
- **Single-month full range** (slides 15-35): e.g. "1 May - 31 May"
- **Cover month**: just the month abbreviation, e.g. "May "
  (note trailing space before "SEO REPORT")

When rolling forward one month, ALL THREE shift by one month. The
3-month range's earliest month drops off and the new month is added
(e.g. "Feb - Apr" → "Mar - May").

## Health Score slide (23) — 3 rolling screenshots

This slide shows 3 screenshots side by side, each labeled with a
month-end date (e.g. "31 Mar 26", "30 Apr 26", "31 May 26"). When
rolling forward:
- Oldest screenshot's date label → middle position's old date
- Middle screenshot's date label → newest position's old date
- Newest screenshot + its date label → this month's actual audit
  screenshot + "<last day> <Mon> 26"

If the user hasn't provided a new audit screenshot image, at minimum
update the date labels won't be accurate for the rightmost box — flag
this clearly rather than silently leaving a wrong score visible next to
correct-sounding narrative text.
