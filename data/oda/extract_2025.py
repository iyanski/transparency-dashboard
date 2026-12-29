#!/usr/bin/env python3
"""Extract the CY 2025 ODA loan and grant lists from the DEPDev annex PDFs.

usage: python3 -I extract_2025.py <folder with the annex PDFs> <output folder>
Compares the row counts and totals with the figures printed in the 2025 report.
"""
import csv, datetime as dt, re, sys
from pathlib import Path
import pdfplumber

SRC, OUT, YEAR = Path(sys.argv[1]), Path(sys.argv[2]), 2025
clean = lambda c: re.sub(r'\s+', ' ', c or '').strip()

def rows(prefix, width):
    f = next(SRC.glob(prefix + '*.pdf'))
    with pdfplumber.open(f) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            for t in page.extract_tables():
                for r in t:
                    r = [clean(c) for c in r]
                    if r[0].isdigit():
                        if len(r) != width: raise SystemExit(f'{f.name} p{n}: {len(r)} columns: {r}')
                        yield n, r

def num(s):
    return float(s.replace(',', '')) if re.fullmatch(r'[\d,]*\.?\d+', s) else None

def date(s):
    for f in ('%d-%b-%y', '%d-%b-%Y'):
        try: return dt.datetime.strptime(s, f).date().isoformat()
        except ValueError: pass
    return None

# Annex 3-B: text of adjacent cells overlaps in the PDF for these two rows, so
# the title and partner are retyped from the page.
OVERLAP = {'L0740A': ('Facility for Accelerating Studies for Infrastructure Project', 'AIIB'),
           'PHL-27': ('Laguna Lakeshore Road Network Project, Phase I, Stage 1', 'Korea')}
# Annex 2-A: table detection misses these two rows; values read from the page text (no description kept).
MISSED = {'L0740A': ('INFRA', 40.16), 'PH-P284': ('INFRA', 69.41)}
DP = {'GOJ-JICA': 'Japan (JICA)', 'WB': 'World Bank'}

def regions(s):
    if re.search(r'nationwide|all regions', s, re.I): return 'Nationwide'
    t = re.sub(r'-\s+', '-', re.sub('CARAGA', 'XIII', s, flags=re.I)).replace('BARM M', 'BARMM').replace('CA R', 'CAR')
    return ';'.join(dict.fromkeys(x.strip() for x in re.split(r'[,;]|\band\b', t) if x.strip()))

def sector(s):
    m = re.search(r'\(([^)]*)\)', s)
    return m[1].replace(' ', '') if m else s

described = {r[1]: dict(description=r[3], sector=sector(r[5]), grant_element_pct=num(r[12]),
                        grant_element_note=None if num(r[12]) is not None else r[12])
             for _, r in rows('Annex 2-A', 15)}
for k, (s, g) in MISSED.items():
    described.setdefault(k, dict(description=None, sector=s, grant_element_pct=g, grant_element_note=None))

loans = []
for prefix, kind in (('Annex 3-A', 'program'), ('Annex 3-B', 'project')):
    for page, r in rows(prefix, 21):
        title, dp = OVERLAP.get(r[1], (r[2], r[3]))
        d = described.get(r[1], {})
        loans.append(dict(
            id=f'{YEAR}-{r[1]}', report_year=YEAR, loan_id=r[1], title=title,
            description=d.get('description'), loan_type=kind, status=r[20],
            development_partner=DP.get(dp, dp), partner_type=r[4],
            main_agency=r[5], implementing_agencies=r[6], sector=d.get('sector'),
            regions=regions(r[7]), regions_raw=r[7],
            signing_date=date(r[8]), effectivity_date=date(r[9]), original_closing_date=date(r[10]),
            revised_closing_date=date(r[11]), latest_closing_date=date(r[12]),
            net_commitment_usd_m=num(r[13]), target_disbursement_usd_m=num(r[14]),
            actual_disbursement_usd_m=num(r[15]), disbursement_rate_pct=num(r[16]),
            cumulative_availment_usd_m=num(r[17]), utilization_rate_pct=num(r[18]),
            time_elapsed_pct=num(r[19]), grant_element_pct=d.get('grant_element_pct'),
            grant_element_note=d.get('grant_element_note'),
            source=f'CY{YEAR} {prefix}', source_page=page))

grants = [dict(
    id=f'{YEAR}-G{int(r[0]):03d}', report_year=YEAR, row_no=int(r[0]),
    grant_id=None if r[1].lower() in ('no info', 'tbd', '') else r[1], title=r[2], description=r[3],
    fund_source=r[4], development_partner=r[5], implementing_agencies=r[6], sector=sector(r[7]),
    amount_usd_m=num(r[8]), start_date=date(r[9]), closing_date=date(r[10]), regions_raw=r[11],
    status=r[12], source=f'CY{YEAR} Annex 2-B', source_page=page) for page, r in rows('Annex 2-B', 13)]

OUT.mkdir(parents=True, exist_ok=True)
for name, data, amount, n, total in (('loans', loans, 'net_commitment_usd_m', 112, 39708.79),
                                     ('grants', grants, 'amount_usd_m', 340, 2133.41)):
    with open(OUT / f'{name}_{YEAR}.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, data[0].keys()); w.writeheader(); w.writerows(data)
    got = sum(d[amount] or 0 for d in data)
    print(f'{name}: {len(data)} rows, printed {n}; total {got:,.2f}, printed {total:,.2f}, difference {got - total:+.2f}')
    print('  empty:', {c: v for c in data[0] if (v := sum(d[c] in (None, '') for d in data))})
