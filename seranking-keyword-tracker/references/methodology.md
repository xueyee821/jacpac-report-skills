# Methodology Reference

## Why "-" is not treated as rank 101

SE Ranking's "positions detailed" CSV export shows `-` for a keyword on
a given day when the crawler did not find that keyword in the tracked
SERP depth (commonly top 100) at the moment it checked.

For low/medium search-volume keywords, Google often shows different
results to different users/regions/times ("SERP rotation", regional
IP variance, freshness testing on new pages, etc). A single crawl can
easily miss a page that real users are seeing in Top 10. Google Search
Console data for the same period frequently confirms the page WAS
shown in Top 5-10 to real searchers on days SE Ranking recorded `-`.

Treating `-` as 101 (a common naive convention) therefore systematically
*understates* true performance, especially for:
- New pages still in their "testing" phase
- Low search-volume / long-tail keywords
- Keywords hovering right around rank 10-15

## The fill rule (implemented in `fill_dashes()`)

For each keyword, walk through the days in order:

1. If the day has a real numeric rank → record it, and remember
   `last_real_rank = rank`.
2. If the day is `-`:
   - If a `last_real_rank` has been seen so far (even from several days
     ago) → fill this day as `min(last_real_rank_based_fill + 10, 100)`.
   - Consecutive `-` days do **not** keep adding +10 — they all get the
     *same* filled value (the one computed when the dash streak started).
   - If NO real rank has EVER been seen for this keyword (up to this
     point, or in the whole month) → leave as blank/excluded.

3. **Monthly average** = mean of all real values + all filled values,
   ignoring blanks. If a keyword has zero real values for the whole
   month, its average is `None` (counted as "No Data" in the
   distribution, never as Top 10).

4. **Old method** (for comparison only) = mean treating every `-` as
   101, every real value as itself.

## Cumulative vs exclusive tier counts

The Ranking Distribution sheet uses **cumulative** tiers:

| Tier    | Includes keywords with monthly avg... |
|---------|----------------------------------------|
| Top 1   | ≤ 1                                      |
| Top 3   | ≤ 3  (includes Top 1)                    |
| Top 5   | ≤ 5  (includes Top 1, Top 3)             |
| Top 10  | ≤ 10 (includes Top 1, 3, 5)              |
| Top 30  | ≤ 30 (includes Top 1, 3, 5, 10)          |
| Top 100 | ≤ 100 (includes everything above)        |
| Out of Top 100 | > 100                              |
| No Data | average is None (never ranked all month) |

This matches how most SEO tools/dashboards report "X keywords in Top
10" — it's the total count of keywords currently performing at that
level or better, not a narrow band.

**If a user wants EXCLUSIVE bands instead** (Top 10 = ranks 6-10 only,
not including 1-5), the per-tier counts would need to be computed as
`count(avg <= t) - count(avg <= previous_t)`. This is a straightforward
tweak to `calc_group_stats()` / the overall-counts block in `main()` if
ever needed — just ask before changing the default, since cumulative is
the agreed convention.

## Category/folder auto-detection

SE Ranking CSV exports include each keyword folder/tag as its own row,
positioned immediately before its member keywords. A folder row is
detected when:

- `URL == '--'`, AND
- `Content Score` is blank/NaN

Real keyword rows always have an actual URL and either a numeric
Content Score or `-` (a dash, but as a *string* in that column — still
not NaN). This combination reliably distinguishes folder headers from
keywords across different SE Ranking projects/brands.

If a CSV has zero rows matching this pattern, the script falls back to
putting every keyword into a single category called "All Keywords".

## KPI progress

If the client has a stated KPI like "35 selected keywords, need 80
Top-10 *monthly appearances* across the year" — note this is a
**cumulative across months** target, not a single-month target. The
skill reports the **current month's** Top 10 count for the KPI
category; the user is expected to track the running total themselves
(or ask for a separate cross-month tracker — see the `xlsx` skill for
building a month-over-month accumulator if needed).
