---
name: seranking-keyword-tracker
description: Build a monthly SEO keyword ranking distribution and KPI report from an SE Ranking "positions detailed" CSV export, for any brand/client. Use this skill whenever the user uploads or refers to an SE Ranking keyword positions/rankings CSV export and wants to know how many keywords are in Top 1/3/5/10/30/100 (or "out of SERP"), wants a monthly ranking report, wants to check KPI progress (e.g. "X keywords in Top 10"), or asks to redo/automate the keyword ranking analysis "like before" / "like last time" / "same as [previous brand]". Works for ANY brand, not just one specific client — the CSV's keyword folders/categories are auto-detected. Also use this when the user mentions "SERanking", "排名分布", "keyword distribution", "top 10 KPI", or pastes a daily-positions export with date columns (YYYY-MM-DD) and "-" for missing days.
---

# SE Ranking Keyword Tracker

Turns a raw SE Ranking "Rankings → Export → CSV" file into a polished
Excel workbook showing how many keywords sit in each ranking tier
(Top 1 / Top 3 / Top 5 / Top 10 / Top 30 / Top 100 / Out of Top 100 /
No Data), broken down by keyword category/folder, plus a per-category
detail sheet with daily color-coded positions.

This generalizes the workflow originally built for Stone De Art — it
works for any brand whose SE Ranking project has keywords organized
into folders/tags (e.g. "Selected", "Branded", "Material", "Use Case",
or whatever the client calls them).

## When to use this

- User uploads a CSV with columns like `Keyword, URL, Content Score,
  Search vol., ..., 2026-05-01, 2026-05-02, ...` and values that are
  either numbers or `-`.
- User asks things like: "帮我做这个月的 keyword ranking report",
  "how many keywords are in top 10 this month", "redo this for
  [new brand]", "做一个跟上次一样的 distribution".
- User references a KPI like "35 selected keywords need 80 top-10
  appearances this year" — use `--kpi-category` / `--kpi-target`.

## The core method (why "-" isn't treated as "out of rankings")

SE Ranking shows `-` when its crawler simply didn't detect a ranking
that day — not necessarily that the keyword fell out of the results.
Treating every `-` as rank 101 (a common naive approach) massively
understates performance for low-search-volume keywords.

This skill instead fills `-` using: **previous real rank + 10, capped
at 100**. Consecutive `-` days keep the same filled value. If a keyword
has *never* shown a real rank in the whole period, its `-` stays
excluded from the average entirely (rather than dragging it down).

The monthly average per keyword = mean of (real + filled) values. A
keyword counts as "Top 10" if that average is ≤ 10.

Full rationale is in `references/methodology.md` — read it if the user
asks *why* this method is used, wants to tweak it, or pushes back on
the numbers.

## Workflow

1. **Locate the CSV.** It's usually at `/mnt/user-data/uploads/`. If the
   user hasn't uploaded one yet but is asking for this kind of report,
   ask them to upload the SE Ranking export.

2. **Identify brand, month, and KPI settings** from the conversation or
   ask briefly:
   - Brand/client name (for the report title)
   - Month label (e.g. "May 2026") — if not given, try to infer from
     the date columns in the CSV
   - If the user has a KPI target (e.g. "35 selected keywords, 80
     Top-10 appearances target"), find the exact category name to use
     as `--kpi-category` (run the script once without `--kpi-category`
     first — it prints the auto-detected category names — then re-run
     with the right one) and pass `--kpi-target`.

   Don't over-ask — if this is clearly a repeat of a previous brand's
   report in the same conversation, reuse those settings without
   re-confirming everything.

3. **Run the script:**
   ```bash
   python3 scripts/build_ranking_report.py <input.csv> <output.xlsx> \
       --brand "Brand Name" --month "May 2026" \
       --kpi-category "SDA(Selected)" --kpi-target 80
   ```
   Categories are auto-detected from the CSV's folder structure (see
   `references/methodology.md` for the detection rule). If
   `--kpi-category` doesn't match any detected category, the script
   prints a warning with the list of detected category names — re-run
   with the corrected name.

   If the CSV has no folder structure at all, everything is grouped
   under a single category called "All Keywords".

4. **Recalculate formulas** (the workbook has no live formulas by
   default, but always run this for safety/consistency with other xlsx
   outputs):
   ```bash
   python /mnt/skills/public/xlsx/scripts/recalc.py <output.xlsx> 60
   ```

5. **Copy to outputs and present:**
   ```bash
   cp <output.xlsx> /mnt/user-data/outputs/
   ```
   Then use `present_files`.

6. **Summarize in chat** — don't just dump the file. Give the headline
   numbers conversationally, e.g.:
   - Overall Top 10 count vs total keywords
   - KPI progress if applicable (`X / target`)
   - Any standout category (e.g. "Branded keywords are performing best
     at 9/23 in Top 10")

   Keep this brief — the Excel has all the detail. Match the tone used
   in this conversation (concise, numbers-first, minimal headers).

## Output structure

- **📈 Ranking Distribution** (first sheet) — one row per category +
  an OVERALL row, columns for each tier (Top1/3/5/10/30/100/>100/No
  Data) plus Total. Color-coded green→orange→red, best to worst. KPI
  callout box at the bottom if `--kpi-category`/`--kpi-target` given.
- **One sheet per category** — every keyword in that category, 1
  column per day (color-coded by position: dark green Top3, green
  Top4-10, orange Top11-20, red >20, blue = estimated/filled, gray =
  no data), plus monthly avg (new method), monthly avg (old method,
  dash=101), days tracked, days estimated, and a Top 10 flag. Footer
  lists which keywords made Top 10.

## Re-running for a different brand / month

Just re-run step 3 with a new CSV, brand name, and month — no other
changes needed. The category detection and fill-dash math are fully
data-driven. If the new brand's KPI structure differs (different
target, different category name, no KPI at all), adjust or drop the
`--kpi-*` flags accordingly.

## Edge cases

- **No folder structure in CSV** → everything becomes "All Keywords".
  Mention this to the user so they're not confused why there's only
  one category sheet.
- **Category name has special characters** that exceed Excel's 31-char
  sheet name limit → the script truncates automatically; if two
  categories truncate to the same name, ask the user to rename one or
  manually adjust.
- **User wants exclusive (non-cumulative) tier counts** (i.e. "Top 10"
  meaning *only* ranks 6-10, not including 1-5) — the default is
  cumulative (matches standard SEO reporting convention and what was
  agreed for Stone De Art). If the user explicitly wants exclusive
  counts, see `references/methodology.md` for how to adjust.
- **Very large CSVs / many categories** — the script handles this fine,
  but if a category has 0 keywords with real data (all `-` all month),
  it will show up entirely in "No Data" — flag this to the user as it
  may indicate a tracking setup issue rather than a ranking issue.
