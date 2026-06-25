# Known Issues & Pitfalls

## 1. Split text runs break bulk `sed` date replacement

PowerPoint frequently splits what looks like one piece of text (e.g.
"28 Feb 26") across MULTIPLE `<a:r>` runs with different formatting —
e.g. `<a:t>28 Feb</a:t>` in one run, then `<a:t xml:space="preserve">
26</a:t>` in a separate run right after.

If you bulk `sed` replace `"28 Feb"` → `"31 Mar"` but the trailing
`" 26"` lives in a SEPARATE run that your replacement didn't touch,
LibreOffice/PowerPoint may render them concatenated oddly — we saw
`"3130 Apr 26"` appear because an orphaned `"31 "` run from a previous
edit sat next to a new `"30 Apr 26"` run.

**Fix procedure:**
1. After any date-related `sed`, `grep -o '<a:t>[^<]*</a:t>' slideN.xml`
   to see EVERY text run on the slide.
2. Look for any short numeric fragments (`"31"`, `" 26"`, etc.) sitting
   near your edited date — these are likely orphans from the template's
   original split-run structure.
3. Either merge them into the main run's text, or delete the orphan run
   entirely (find its enclosing `<a:r>...</a:r>` and remove it with
   `str_replace`/Python).
4. Always re-render to image and visually check every date label after
   editing — don't trust the XML alone.

## 2. `recalc.py` and `clean.py` before packing

Always run, in this order, before `pack.py`:
```bash
python /mnt/skills/public/pptx/scripts/clean.py /home/claude/<brand>_unpacked/
python /mnt/skills/public/pptx/scripts/office/pack.py /home/claude/<brand>_unpacked/ <output>.pptx --original <original>.pptx
```
`pack.py` runs validation — if it reports errors, fix them before
proceeding (don't ship a file that failed validation).

## 3. Visual QA is mandatory, not optional

LibreOffice's PDF rendering can differ slightly from PowerPoint's, but
it's still the best available check for:
- Garbled/overlapping text from the split-run issue above
- Text overflow (narrative paragraph too long for its box)
- Tables that got misaligned after column add/remove

Convert to PDF and `pdftoppm` to JPEGs, then `view` each EDITED slide
(not necessarily all 35 — just the ones touched). Budget for at least
one extra fix-and-recheck cycle.

## 4. Editing the Top 10 Keyword Count table (slide 18 pattern)

This table has a fixed visual structure: header row with month
abbreviations, a "Times" row with counts, a highlighted (accent6 fill)
cell for the CURRENT month, and a running total row ("Total : X / 80").

When rolling forward:
- The highlighted cell moves to the new rightmost column
- If the table has a fixed number of month columns and is already full,
  you may need to either (a) drop the oldest month's column, or (b)
  just update values in place if the brand wants a longer rolling
  history — confirm with the user which approach matches their existing
  template before changing the table's column count (changing column
  count is more error-prone in raw XML).
- The total = sum of all months' counts shown. Recompute it — don't
  just add the delta, in case earlier values were also revised.

## 5. Embedded screenshot images (Health Score, Competitor slides)

Slides 23, 25-32 contain raster screenshots from SE Ranking, NOT
editable charts. The skill can update SURROUNDING text (dates,
narrative) but cannot regenerate these images from PDF/CSV data.

If the user hasn't supplied new screenshots for the current month:
- Update what text you can (dates, narrative)
- Explicitly tell the user which slides still show OLD screenshots and
  that they should either provide new ones (then you can swap via
  `Claude in Chrome` -> screenshot -> replace image in pptx media/, or
  manual `str_replace` of the image relationship) or accept the
  slightly-stale visual for this cycle.

## 6. Verifying narrative numbers against source PDFs

Before writing/replacing any narrative paragraph, re-derive the number
from the source PDF/CSV yourself rather than trusting a number the user
mentions in chat — PDFs often have multiple similarly-named metrics
(e.g. "Average position" appears for both the whole site AND per
keyword-group breakdowns; "Clicks" appears for both GA and GSC with
different magnitudes). Cite the specific PDF page/table you pulled each
number from in your own working notes so you can answer follow-up
questions.
