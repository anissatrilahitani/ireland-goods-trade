# Ireland Goods Trade and Pharma Export Monitor

Data analyst portfolio project on Ireland's goods exports. The monitor asks which products and countries drive those exports, and how large the 2026 fall is in pharmaceutical exports and exports to the United States.

The project reads the official CSO merchandise trade tables, cleans them in SQL, checks the October 2026 headlines, and publishes the result as a Power BI report.

## Business question

Which products and countries drive Ireland's goods exports, and how large is the 2026 fall in pharmaceutical exports and exports to the United States?

## Sources

| Source | Use |
| --- | --- |
| [CSO TSM09](https://data.cso.ie/table/TSM09) | Monthly goods trade by commodity and area |
| [CSO TSM10](https://data.cso.ie/table/TSM10) | Monthly goods trade by commodity and partner country |
| [CSO TSM13](https://data.cso.ie/table/TSM13) | Monthly goods trade by country, from 2020 |
| [CSO Goods Exports and Imports](https://www.cso.ie/en/statistics/externaltrade/goodsexportsandimports/) | October 2026 release, published 16 December 2026 |

## Method

1. Download the source files with `scripts/download_data.py`.
2. Clean the tables with `sql/01_clean.sql`. Commodity codes are stored as text after an integer cast, so `00101` becomes `101`.
3. Check the headline month and products with `sql/02_analysis.sql`.
4. Validate the October figures and export Power BI files with `scripts/build_analysis.py`.
5. Build the Power BI project with `scripts/build_powerbi.py`.
6. Read the decision memo in `memo/decision-memo.md` and the briefing in `memo/ireland-goods-trade-briefing.pdf`.

Values in the CSO files are euro thousand. The cleaned tables store euro. Year-to-date means January to October. Chemicals are the sum of SITC divisions 51 to 59. Machinery and transport equipment are the sum of divisions 71 to 79. CSO revises recent months, so this project uses the current tables, not an earlier published vintage.

## Main result

In October 2026 Ireland exported €18.84bn of goods and imported €16.33bn. The trade balance was €2.51bn. Exports were 16.2% higher than in October 2025.

Pharmaceutical exports were €6.99bn, 37.1% of world goods exports. Exports to the United States were €4.73bn. European Union exports were €7.41bn. United Kingdom exports were €2.90bn.

January to October 2026 is a different picture. Goods exports were €174.18bn, down 22.7% on the same months of 2025. Pharmaceutical exports were €64.48bn, down 48.5%. Exports to the United States were €45.13bn, down 56.7%. Office-machine exports were €17.83bn, up 169.0%.

## Products

- Power BI project: `powerbi/Ireland Goods Trade Monitor.pbip`
- Briefing PDF: `memo/ireland-goods-trade-briefing.pdf`
- Memo: `memo/decision-memo.md`
- Validated headlines: `outputs/summary.json`

The report has four pages: Overview, Products, Destinations, and Methods.

The briefing PDF is rebuilt with `python scripts/build_pdf.py` after the report page images are saved in `outputs/screenshots/`.

## Rebuild

```powershell
python -m pip install -r requirements.txt
python scripts/download_data.py
python scripts/build_analysis.py
python scripts/build_powerbi.py
```

Open `powerbi/Ireland Goods Trade Monitor.pbip` in Power BI Desktop, then refresh. The model reads the CSV files in `data/powerbi/`. Those paths are the local project folder on this computer. If the folder moves, run `python scripts/build_powerbi.py` again.

Publishing to the Power BI service needs the author's own Power BI login.

## Limits

These are goods values from customs records. They do not include services, royalties or intellectual-property flows. CSO revises recent months. The United Kingdom area in TSM09 is Great Britain plus Northern Ireland. A rise in export value is not the same thing as a rise in the quantity shipped.
