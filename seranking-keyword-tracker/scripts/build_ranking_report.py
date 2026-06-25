#!/usr/bin/env python3
"""
SE Ranking Keyword Distribution & KPI Report Builder
======================================================

Takes a SE Ranking "positions detailed" CSV export and produces an Excel
workbook with:
  - A "Ranking Distribution" sheet: Top1/Top3/Top5/Top10/Top30/Top100/
    Out-of-Top100/No-Data counts per category + an OVERALL row
    (cumulative tiers: Top10 includes Top1/3/5, etc.)
  - One detail sheet per category with daily color-coded positions,
    monthly average (new method), monthly average (old method, dash=101),
    and a Top10 flag per keyword.
  - Optional KPI summary if --kpi-category and --kpi-target are given.

THE "-" FILL ALGORITHM ("new method")
--------------------------------------
SE Ranking shows "-" when its crawler did not detect a ranking that day.
This does NOT mean the keyword truly fell out of the rankings -- it's
usually a scraping/visibility gap (Google rotates results, regional IP
mismatches, low search volume, etc).

Rule:
  - If the previous day had a real numeric rank N, fill "-" as N + 10
    (capped at 100).
  - Consecutive "-" days keep the SAME filled value (no repeated +10).
  - If a keyword has NEVER had a real rank in the whole period, its "-"
    values stay blank (excluded from the average entirely).
  - Monthly average = mean of all real + filled values (blanks excluded).
  - Top 10 = monthly average <= 10.

The "old method" (dash = 101) is also computed for comparison, since many
clients' existing KPI reports use that convention and it tends to be much
harsher.

CSV FORMAT EXPECTED
--------------------
A standard SE Ranking "Rankings -> Export -> CSV" export:
  - Row 1: a title row like "Google Malaysia, interface language: English"
    (skipped automatically)
  - Row 2: header row -- Keyword, URL, Content Score, Search vol.,
    Website SERP Features, Found SERP Features, Clicks, <date1>, <date2>, ...
  - Date columns are YYYY-MM-DD and contain either a number (rank) or "-".
  - CATEGORY HEADER ROWS: SE Ranking lets you organize keywords into
    folders/tags. When exported, each folder appears as its own row with
    a name in the Keyword column and EMPTY "Search vol." (no data),
    followed by its member keyword rows (which DO have a Search vol.).
    This script auto-detects those folder rows as category boundaries.
    If no folder rows are found, all keywords are placed into a single
    category called "All Keywords".

USAGE
-----
  python build_ranking_report.py <input.csv> <output.xlsx> \
      [--kpi-category "SDA(Selected)"] [--kpi-target 80] \
      [--brand "Stone De Art"] [--month "May 2026"]
"""

import sys
import math
import argparse
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# ─────────────────────────── Colors ────────────────────────────────
DARK_BG   = "1A2B4A"
MID_BG    = "2E4070"
WHITE     = "FFFFFF"
GRAY_BG   = "F2F3F4"
LIGHT_GRN = "D5F5E3"
LIGHT_RED = "FDEDEC"
LIGHT_BLU = "D6EAF8"
YELLOW    = "FFF9C4"

TOP3_C  = "1A7A45"
TOP10_C = "27AE60"
TOP20_C = "E67E22"
OUT_C   = "C0392B"
DASH_C  = "95A5A6"   # never-ranked, no data
FILL_C  = "7FB3D3"   # estimated (prev+10)
SUM_NEW = "D6EAF8"
SUM_OLD = "FDEDEC"

TIERS = [(1, 'Top 1'), (3, 'Top 3'), (5, 'Top 5'), (10, 'Top 10'),
         (30, 'Top 30'), (100, 'Top 100')]
TIER_LABELS = [t[1] for t in TIERS] + ['Out of Top 100', 'No Data']

TIER_BG = {
    'Top 1': "1A7A45", 'Top 3': "27AE60", 'Top 5': "52BE80",
    'Top 10': "A9DFBF", 'Top 30': "F0B27A", 'Top 100': "F5CBA7",
    'Out of Top 100': "F1948A", 'No Data': "BDC3C7",
}
TIER_FG = {
    'Top 1': WHITE, 'Top 3': WHITE, 'Top 5': WHITE,
    'Top 10': "1A5E2A", 'Top 30': "784212", 'Top 100': "784212",
    'Out of Top 100': WHITE, 'No Data': "555555",
}

GROUP_PALETTE = ["1A2B4A", "6C3483", "1A5276", "145A32", "B03A2E",
                  "7D6608", "1B4F72", "4A235A"]

thin  = Side(style='thin', color='CCCCCC')
thick = Side(style='medium', color='1A2B4A')
bdr       = Border(left=thin, right=thin, top=thin, bottom=thin)
bdr_thick = Border(left=thick, right=thick, top=thick, bottom=thick)


# ─────────────────────────── CSV parsing ───────────────────────────
def load_csv(path):
    """Load SE Ranking export, auto-detecting whether row 1 is a title row."""
    df = pd.read_csv(path)
    # If the real header row got pushed to row index 0 because row 1 was a
    # title row, 'Keyword' won't be a column -- retry skipping row 1.
    if 'Keyword' not in df.columns:
        df = pd.read_csv(path, skiprows=1)
    if 'Keyword' not in df.columns:
        raise ValueError("Could not find a 'Keyword' column. Is this a "
                         "valid SE Ranking positions export?")
    return df


def get_date_columns(df):
    date_cols = [c for c in df.columns if str(c)[:4].isdigit() and
                  len(str(c)) == 10 and str(c)[4] == '-']
    if not date_cols:
        raise ValueError("No date columns (YYYY-MM-DD) found in CSV.")
    return date_cols


def split_into_categories(df, date_cols):
    """
    Auto-detect category/folder header rows.

    SE Ranking exports each keyword folder/tag as its own row BEFORE its
    member keywords. A folder row is distinguished from a real keyword
    row by: URL == '--' AND Content Score is blank/NaN (folder rows carry
    an aggregate search-volume number but no URL or content score).

    Everything between two folder headers belongs to the first one.
    If there are no folder rows at all, everything goes into
    'All Keywords'.
    """
    has_url = 'URL' in df.columns
    has_cs = 'Content Score' in df.columns
    groups = {}
    current = None

    for _, row in df.iterrows():
        kw = str(row['Keyword']).strip()
        if kw.lower() in ('nan', '', '--'):
            continue

        is_folder_header = False
        if has_url and has_cs:
            url = str(row['URL']).strip()
            cs_blank = pd.isna(row['Content Score'])
            is_folder_header = (url == '--' and cs_blank)

        if is_folder_header:
            current = kw
            groups[current] = []
            continue

        if current is None:
            current = "All Keywords"
            groups[current] = []

        groups[current].append({
            'keyword': kw,
            'raw': [row[d] for d in date_cols],
        })

    # Drop any empty groups (e.g. trailing folder headers with no members)
    groups = {g: kws for g, kws in groups.items() if kws}

    if not groups:
        # Fallback: no folder structure detected at all
        groups['All Keywords'] = [
            {'keyword': str(row['Keyword']).strip(),
             'raw': [row[d] for d in date_cols]}
            for _, row in df.iterrows()
            if str(row['Keyword']).strip().lower() not in ('nan', '', '--')
        ]

    return groups


# ─────────────────────────── Calculations ──────────────────────────
def is_dash(v):
    return v == '-' or (isinstance(v, float) and math.isnan(v)) or \
           (isinstance(v, str) and v.strip() in ('', '-'))


def to_number(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fill_dashes(raw_vals):
    """Apply the prev+10 (capped 100) fill rule. Returns list of
    values-or-None, same length as raw_vals."""
    filled = []
    dash_fill = None
    for v in raw_vals:
        if is_dash(v):
            filled.append(dash_fill)  # None if never ranked yet
        else:
            num = to_number(v)
            if num is None:
                filled.append(dash_fill)
            else:
                dash_fill = min(num + 10, 100)
                filled.append(num)
    return filled


def monthly_avg_new(raw_vals):
    filled = fill_dashes(raw_vals)
    valid = [v for v in filled if v is not None]
    return sum(valid) / len(valid) if valid else None


def monthly_avg_old(raw_vals):
    """Old method: dash = 101."""
    vals = []
    for v in raw_vals:
        if is_dash(v):
            vals.append(101)
        else:
            num = to_number(v)
            if num is not None:
                vals.append(num)
    return sum(vals) / len(vals) if vals else None


def bucket_cumulative(avg):
    if avg is None:
        return 'No Data'
    for t, lbl in TIERS:
        if avg <= t:
            return lbl
    return 'Out of Top 100'


def calc_group_stats(kw_list):
    """Returns (distribution_counts_dict, per_keyword_results_list).

    Distribution counts are CUMULATIVE: 'Top 10' counts every keyword
    with monthly avg <= 10, which therefore also includes everything
    counted in 'Top 1', 'Top 3' and 'Top 5'.
    """
    per_kw = []
    avgs = []
    for kw in kw_list:
        raw = kw['raw']
        avg_new = monthly_avg_new(raw)
        avg_old = monthly_avg_old(raw)
        avgs.append(avg_new)

        filled = fill_dashes(raw)
        days_tracked = sum(1 for v in raw if not is_dash(v) and to_number(v) is not None)
        days_est = sum(
            1 for i, v in enumerate(filled)
            if v is not None and is_dash(raw[i])
        )

        per_kw.append({
            'keyword': kw['keyword'],
            'raw': raw,
            'filled': filled,
            'avg_new': avg_new,
            'avg_old': avg_old,
            'top10': avg_new is not None and avg_new <= 10,
            'days_tracked': days_tracked,
            'days_est': days_est,
        })

    counts = {}
    for t, lbl in TIERS:
        counts[lbl] = sum(1 for a in avgs if a is not None and a <= t)
    counts['Out of Top 100'] = sum(1 for a in avgs if a is not None and a > 100)
    counts['No Data'] = sum(1 for a in avgs if a is None)
    counts['Total'] = len(kw_list)
    return counts, per_kw


# ─────────────────────────── Excel building ────────────────────────
def style_header(c, val, bg=MID_BG, fg=WHITE, sz=9, bold=True, wrap=False, align='center'):
    c.value = val
    c.font = Font(name='Arial', bold=bold, size=sz, color=fg)
    c.fill = PatternFill('solid', start_color=bg)
    c.alignment = Alignment(horizontal=align, vertical='center', wrap_text=wrap)
    c.border = bdr


def style_cell(c, val=None, bg=WHITE, fg='000000', sz=9, bold=False, align='center', border=bdr):
    if val is not None:
        c.value = val
    c.font = Font(name='Arial', bold=bold, size=sz, color=fg)
    c.fill = PatternFill('solid', start_color=bg)
    c.alignment = Alignment(horizontal=align, vertical='center')
    c.border = border


def build_distribution_sheet(wb, group_results, overall_counts, brand, month,
                              kpi_category=None, kpi_target=None, group_colors=None):
    ws = wb.create_sheet("📈 Ranking Distribution", 0)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions['A'].width = 26
    for ci in range(2, 12):
        ws.column_dimensions[get_column_letter(ci)].width = 13

    title = f"{brand} — Keyword Ranking Distribution"
    if month:
        title += f"  ({month})"
    ws.merge_cells('A1:J1')
    style_header(ws['A1'], title, bg=DARK_BG, sz=13, align='left')
    ws.row_dimensions[1].height = 36

    ws.merge_cells('A2:J2')
    note = ("Monthly average per keyword  |  '-' filled as previous rank + 10 "
            "(capped at 100, never-ranked = excluded)  |  Cumulative tiers: "
            "Top 10 includes Top 1/3/5, etc.")
    c = ws['A2']
    c.value = note
    c.font = Font(name='Arial', italic=True, size=8, color='555555')
    c.fill = PatternFill('solid', start_color='F8F9FA')
    c.alignment = Alignment(horizontal='left', vertical='center', indent=1)
    ws.row_dimensions[2].height = 16

    HDR_ROW = 4
    style_header(ws.cell(row=HDR_ROW, column=1), "Category", bg=DARK_BG, align='left')
    ws.cell(row=HDR_ROW, column=1).alignment = Alignment(horizontal='left', vertical='center', indent=1)
    tier_cols = TIER_LABELS + ['Total\nKeywords']
    for ci, lbl in enumerate(tier_cols, 2):
        style_header(ws.cell(row=HDR_ROW, column=ci), lbl, bg=MID_BG, wrap=True)
    ws.row_dimensions[HDR_ROW].height = 30

    # color guide row
    CLR_ROW = 5
    ws.cell(row=CLR_ROW, column=1).value = "← BETTER"
    ws.cell(row=CLR_ROW, column=1).font = Font(name='Arial', italic=True, size=8, color='888888')
    ws.cell(row=CLR_ROW, column=1).alignment = Alignment(horizontal='right', vertical='center')
    ws.row_dimensions[CLR_ROW].height = 10
    for ci, lbl in enumerate(TIER_LABELS, 2):
        ws.cell(row=CLR_ROW, column=ci).fill = PatternFill('solid', start_color=TIER_BG.get(lbl, 'CCCCCC'))
    last_c = ws.cell(row=CLR_ROW, column=len(TIER_LABELS) + 1)
    last_c.value = "WORSE →"
    last_c.font = Font(name='Arial', italic=True, size=8, color='888888')
    last_c.alignment = Alignment(horizontal='left', vertical='center')

    DATA_START = 6
    group_names = list(group_results.keys())
    for gi, gname in enumerate(group_names):
        r = DATA_START + gi
        counts = group_results[gname]
        gc = group_colors[gname]

        c = ws.cell(row=r, column=1)
        style_cell(c, gname, bg=gc, fg=WHITE, bold=True, sz=10, align='left')
        c.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        ws.row_dimensions[r].height = 28

        for ci, lbl in enumerate(TIER_LABELS, 2):
            val = counts.get(lbl, 0)
            c = ws.cell(row=r, column=ci)
            if val > 0:
                style_cell(c, val, bg=TIER_BG.get(lbl, WHITE), fg=TIER_FG.get(lbl, '000000'),
                           bold=(lbl not in ('No Data',)), sz=12 if lbl not in ('No Data',) else 11)
            else:
                style_cell(c, '-', bg='FAFAFA', fg='CCCCCC', sz=11)

        c_tot = ws.cell(row=r, column=len(TIER_LABELS) + 2)
        style_cell(c_tot, counts['Total'], bg=gc, fg=WHITE, bold=True, sz=11)

    sep_r = DATA_START + len(group_names)
    ws.row_dimensions[sep_r].height = 6

    overall_r = sep_r + 1
    c = ws.cell(row=overall_r, column=1)
    style_cell(c, "OVERALL (All Categories)", bg=DARK_BG, fg=WHITE, bold=True, sz=11,
               align='left', border=bdr_thick)
    c.alignment = Alignment(horizontal='left', vertical='center', indent=1)
    ws.row_dimensions[overall_r].height = 32

    for ci, lbl in enumerate(TIER_LABELS, 2):
        val = overall_counts.get(lbl, 0)
        c = ws.cell(row=overall_r, column=ci)
        if val > 0:
            style_cell(c, val, bg=TIER_BG.get(lbl, WHITE), fg=TIER_FG.get(lbl, WHITE),
                       bold=True, sz=13, border=bdr_thick)
        else:
            style_cell(c, '-', bg='F0F0F0', fg='CCCCCC', sz=12, border=bdr_thick)

    c_tot = ws.cell(row=overall_r, column=len(TIER_LABELS) + 2)
    style_cell(c_tot, overall_counts['Total'], bg=DARK_BG, fg=WHITE, bold=True, sz=13, border=bdr_thick)

    # KPI callout
    if kpi_category and kpi_target and kpi_category in group_results:
        kpi_r = overall_r + 2
        top10_count = group_results[kpi_category]['Top 10']
        ws.merge_cells(f'A{kpi_r}:D{kpi_r}')
        kpi_c = ws.cell(row=kpi_r, column=1)
        style_cell(kpi_c, f"🎯  KPI Progress ({kpi_category} in Top 10):  {top10_count} / {kpi_target}",
                   bg=LIGHT_BLU, fg='1A2B4A', bold=True, sz=11, align='left')
        kpi_c.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        ws.row_dimensions[kpi_r].height = 28

        ws.merge_cells(f'E{kpi_r}:J{kpi_r}')
        note_c = ws.cell(row=kpi_r, column=5)
        style_cell(note_c, "Cumulative: Top 10 = all keywords with monthly avg ≤ 10 (includes Top 1/3/5)",
                   bg=LIGHT_BLU, fg='555555', sz=8, align='left')
        note_c.font = Font(name='Arial', italic=True, size=8, color='555555')
        note_c.alignment = Alignment(horizontal='left', vertical='center', indent=1)

    return ws


def build_group_sheet(wb, group_name, per_kw, day_labels, group_color, sheet_name):
    ws = wb.create_sheet(sheet_name)
    ws.sheet_view.showGridLines = False
    n_days = len(day_labels)

    last_col = get_column_letter(2 + n_days + 4)
    ws.merge_cells(f'A1:{last_col}1')
    style_header(ws['A1'], f"{group_name}  ({len(per_kw)} keywords)", bg=group_color, sz=12, align='left')
    ws.row_dimensions[1].height = 30

    # Legend row
    legend_items = [
        ("Top 3", TOP3_C, WHITE), ("Top 4–10", TOP10_C, WHITE),
        ("Top 11–20", TOP20_C, WHITE), (">20", OUT_C, WHITE),
        ("Estimated (+10)", FILL_C, WHITE), ("No data", DASH_C, '333333'),
    ]
    ws.cell(row=2, column=1).value = "Legend:"
    ws.cell(row=2, column=1).font = Font(name='Arial', bold=True, size=8)
    ws.cell(row=2, column=1).alignment = Alignment(horizontal='left', vertical='center')
    for ci, (lbl, bg, fg) in enumerate(legend_items, 2):
        c = ws.cell(row=2, column=ci)
        c.value = lbl
        c.fill = PatternFill('solid', start_color=bg)
        c.font = Font(name='Arial', size=8, color=fg)
        c.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[2].height = 16

    HDR = 3
    style_header(ws.cell(row=HDR, column=1), "Keyword", bg=MID_BG, align='left')
    ws.cell(row=HDR, column=1).alignment = Alignment(horizontal='left', vertical='center', indent=1)
    for di, day in enumerate(day_labels, 2):
        style_header(ws.cell(row=HDR, column=di), day, bg=MID_BG, sz=8)
    sc_start = 2 + n_days
    for sci, lbl in enumerate(["Avg\n(new)", "Avg\n(old=101)", "Days\nTracked", "Days\nEst.", "Top 10?"]):
        style_header(ws.cell(row=HDR, column=sc_start + sci), lbl, bg=MID_BG, sz=8, wrap=True)
    ws.row_dimensions[HDR].height = 28

    top10_kws = []
    for ki, kw in enumerate(per_kw):
        r = 4 + ki
        kw_bg = LIGHT_GRN if kw['top10'] else GRAY_BG
        c = ws.cell(row=r, column=1)
        style_cell(c, kw['keyword'], bg=kw_bg, bold=True, sz=8, align='left')
        c.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        ws.row_dimensions[r].height = 15

        for di, (raw_v, fill_v) in enumerate(zip(kw['raw'], kw['filled']), 2):
            c = ws.cell(row=r, column=di)
            if is_dash(raw_v) and fill_v is None:
                style_cell(c, '-', bg=DASH_C, fg='555555', sz=8)
            elif is_dash(raw_v) and fill_v is not None:
                style_cell(c, int(fill_v), bg=FILL_C, fg=WHITE, sz=8)
            else:
                num = to_number(raw_v)
                if num is None:
                    style_cell(c, raw_v, sz=8)
                else:
                    pos = int(num)
                    if pos <= 3:
                        style_cell(c, pos, bg=TOP3_C, fg=WHITE, bold=True, sz=8)
                    elif pos <= 10:
                        style_cell(c, pos, bg=TOP10_C, fg=WHITE, bold=True, sz=8)
                    elif pos <= 20:
                        style_cell(c, pos, bg=TOP20_C, fg=WHITE, sz=8)
                    else:
                        style_cell(c, pos, bg=OUT_C, fg=WHITE, sz=8)

        sc = sc_start
        avg_new, avg_old = kw['avg_new'], kw['avg_old']
        c_an = ws.cell(row=r, column=sc)
        style_cell(c_an, round(avg_new, 1) if avg_new is not None else '-',
                   bg=LIGHT_GRN if kw['top10'] else SUM_NEW,
                   fg='1A7A45' if kw['top10'] else '000000', bold=kw['top10'], sz=8)
        c_ao = ws.cell(row=r, column=sc + 1)
        style_cell(c_ao, round(avg_old, 1) if avg_old is not None else '-', bg=SUM_OLD, sz=8)
        style_cell(ws.cell(row=r, column=sc + 2), kw['days_tracked'] or '-', sz=8)
        style_cell(ws.cell(row=r, column=sc + 3), kw['days_est'] or '-',
                   bg=FILL_C if kw['days_est'] else WHITE, fg=WHITE if kw['days_est'] else '000000', sz=8)
        c_t = ws.cell(row=r, column=sc + 4)
        if kw['top10']:
            style_cell(c_t, '✓ TOP 10', bg=LIGHT_GRN, fg='1A7A45', bold=True, sz=8)
            top10_kws.append((kw['keyword'], round(avg_new, 1)))
        else:
            style_cell(c_t, '', sz=8)

    # Footer
    fr = 4 + len(per_kw) + 1
    ws.merge_cells(f'A{fr}:C{fr}')
    c_sum = ws.cell(row=fr, column=1)
    style_cell(c_sum, f"Keywords in Top 10: {len(top10_kws)}", bg=group_color, fg=WHITE, bold=True, sz=10, align='left')
    c_sum.alignment = Alignment(horizontal='left', vertical='center', indent=1)
    ws.row_dimensions[fr].height = 22

    for j, (kw_name, avg) in enumerate(top10_kws):
        r2 = fr + 1 + j
        c1 = ws.cell(row=r2, column=1)
        style_cell(c1, f"  ✓  {kw_name}", bg=LIGHT_GRN, fg='1A7A45', sz=9, align='left')
        c1.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        c2 = ws.cell(row=r2, column=2)
        style_cell(c2, f"avg {avg}", bg=LIGHT_GRN, fg='1A7A45', bold=True, sz=9)
        ws.row_dimensions[r2].height = 17

    ws.column_dimensions['A'].width = 30
    for di in range(2, 2 + n_days):
        ws.column_dimensions[get_column_letter(di)].width = 3.8
    ws.column_dimensions[get_column_letter(sc_start)].width = 9
    ws.column_dimensions[get_column_letter(sc_start + 1)].width = 11
    ws.column_dimensions[get_column_letter(sc_start + 2)].width = 8
    ws.column_dimensions[get_column_letter(sc_start + 3)].width = 8
    ws.column_dimensions[get_column_letter(sc_start + 4)].width = 11
    ws.freeze_panes = 'B4'


# ─────────────────────────── Main ───────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input_csv')
    ap.add_argument('output_xlsx')
    ap.add_argument('--brand', default='Brand')
    ap.add_argument('--month', default='')
    ap.add_argument('--kpi-category', default=None,
                     help="Exact category name to use for KPI progress (e.g. 'SDA(Selected)')")
    ap.add_argument('--kpi-target', type=int, default=None)
    args = ap.parse_args()

    df = load_csv(args.input_csv)
    date_cols = get_date_columns(df)
    day_labels = [d[8:] for d in date_cols]

    groups = split_into_categories(df, date_cols)

    group_results = {}
    group_per_kw = {}
    all_per_kw = []
    for gname, kws in groups.items():
        counts, per_kw = calc_group_stats(kws)
        group_results[gname] = counts
        group_per_kw[gname] = per_kw
        all_per_kw.extend(per_kw)

    overall_counts = {}
    all_avgs = [kw['avg_new'] for kw in all_per_kw]
    for t, lbl in TIERS:
        overall_counts[lbl] = sum(1 for a in all_avgs if a is not None and a <= t)
    overall_counts['Out of Top 100'] = sum(1 for a in all_avgs if a is not None and a > 100)
    overall_counts['No Data'] = sum(1 for a in all_avgs if a is None)
    overall_counts['Total'] = len(all_per_kw)

    group_colors = {g: GROUP_PALETTE[i % len(GROUP_PALETTE)] for i, g in enumerate(groups.keys())}

    wb = Workbook()
    wb.remove(wb.active)

    build_distribution_sheet(wb, group_results, overall_counts, args.brand, args.month,
                              kpi_category=args.kpi_category, kpi_target=args.kpi_target,
                              group_colors=group_colors)

    for gname, kws in groups.items():
        sheet_name = gname[:31]  # Excel sheet name limit
        build_group_sheet(wb, gname, group_per_kw[gname], day_labels, group_colors[gname], sheet_name)

    wb.save(args.output_xlsx)

    # Print summary to stdout
    print(f"Saved: {args.output_xlsx}")
    print(f"\n{'Category':<28}" + "".join(f"{l:>14}" for l in TIER_LABELS) + f"{'Total':>8}")
    for gname, counts in group_results.items():
        print(f"{gname:<28}" + "".join(f"{counts.get(l,0):>14}" for l in TIER_LABELS) + f"{counts['Total']:>8}")
    print(f"{'OVERALL':<28}" + "".join(f"{overall_counts.get(l,0):>14}" for l in TIER_LABELS) + f"{overall_counts['Total']:>8}")

    if args.kpi_category and args.kpi_target:
        if args.kpi_category in group_results:
            t10 = group_results[args.kpi_category]['Top 10']
            print(f"\nKPI Progress ({args.kpi_category}): {t10} / {args.kpi_target}")
        else:
            print(f"\nWARNING: --kpi-category '{args.kpi_category}' not found. "
                  f"Available categories: {list(groups.keys())}")


if __name__ == '__main__':
    main()
