# ODA loans data

Builds the files behind `/loans` from the ODA Portfolio Reviews of the Department of Economy, Planning, and
Development (DEPDev, formerly NEDA).

| File in `public/data/oda/` | Contents |
| --- | --- |
| `loans.json` | One row per loan per yearly list. Rows are arrays in the order of `metadata.fields`. |
| `descriptions.json` | Project descriptions, by `project\|key`. |
| `aggregates/yearly_totals.json` | Loan count and net commitment stated in each report, 2001 to 2025. |

Amounts are in **millions of US dollars**. A loan is listed in every year it stays active, so never add
commitments across years.

## Rebuild

Put the reports in one folder with a subfolder for each year, then:

```bash
pip install pdfplumber openpyxl
python3 data/oda/extract_annexes.py <reports folder> <work folder>
python3 data/oda/build_loans.py <work folder>
```

`build_loans.py` prints each year's count and total beside the figures in the report. `loans_2025.csv` holds the
2025 list and comes from `extract_2025.py`.

## Corrections and gaps

- **2001–2005, 2016–2018:** the reports give totals only. There is no list of active loans.
- **2014:** Annex 2-C prints net commitments beside the wrong loans. The total is right, so it is kept and each
  loan's amount is left empty.
- **2015:** the list has 69 loans worth US$12.01 billion. The report states 73 loans worth US$12.66 billion. The
  column headed "Effectivity Date" holds revised closing dates, so effectivity is left empty.
- **2017:** the report gives both 70 loans and 58 + 11. The dataset uses 70.
- **2021:** Annex 2-G prints loan IDs beside the wrong titles. IDs are matched by title, signing date and amount
  from the 2020 and 2022 lists.
- **2024:** Annex 2-A has no loan IDs. They come from Annexes 3-A and 3-B.
- **Areas:** the lists name regions, not provinces, and do not split a loan between regions. The 2019 and 2020
  lists have no areas; loans take theirs from later lists. Earlier years mostly have none.
- **Type and sector** are filled the same way when a list leaves them out.
- **Projects** group loans that share an ID or a title. Phases, tranches and subprograms stay separate.
