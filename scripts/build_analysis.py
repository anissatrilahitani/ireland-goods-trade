"""Clean the trade tables, check the published headlines, and export Power BI files."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
POWERBI = ROOT / "data" / "powerbi"
OUTPUTS = ROOT / "outputs"

SECTION = {
    "101": ("0", "Total"),
    "10": ("9", "Other"),
    "12": ("9", "Other"),
}


def section_for(code: str) -> tuple[str, str]:
    if code in SECTION:
        return SECTION[code]
    if code.startswith("1"):
        return "0", "Food and live animals"
    if code.startswith("2"):
        return "1", "Beverages and tobacco"
    if code.startswith("3"):
        return "2", "Crude materials"
    if code.startswith("4"):
        return "3", "Mineral fuels"
    if code.startswith("5"):
        return "4", "Animal and vegetable oils"
    if code.startswith("6"):
        return "5", "Chemicals and related products"
    if code.startswith("7"):
        return "6", "Manufactured goods"
    if code.startswith("8"):
        return "7", "Machinery and transport equipment"
    if code.startswith("9"):
        return "8", "Miscellaneous manufactured articles"
    return "9", "Other"


def billion(value: float) -> float:
    return round(value / 1e9, 2)


def pct(new: float, old: float) -> float:
    return round((new / old - 1) * 100, 1)


def main() -> None:
    for folder in (PROCESSED, POWERBI, OUTPUTS):
        folder.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(PROCESSED / "trade.duckdb"))
    con.execute(f"SET file_search_path = '{ROOT.as_posix()}'")
    con.execute((ROOT / "sql" / "01_clean.sql").read_text(encoding="utf-8"))
    con.execute((ROOT / "sql" / "02_analysis.sql").read_text(encoding="utf-8"))

    area = con.execute("SELECT * FROM area_trade").df()
    country = con.execute("SELECT * FROM country_trade").df()
    partner = con.execute("SELECT * FROM partner_trade").df()

    latest = area["trade_date"].max()
    latest_ts = pd.Timestamp(latest)
    year = int(latest_ts.year)
    month = int(latest_ts.month)

    def area_value(frame_date, flow, commodity, area_code) -> float:
        rows = area[
            (area["trade_date"] == frame_date)
            & (area["flow"] == flow)
            & (area["commodity_code"] == commodity)
            & (area["area_code"] == area_code)
        ]
        return float(rows["value_eur"].sum())

    def ytd(flow, commodity, area_code, y, last_month) -> float:
        rows = area[
            (area["trade_date"].dt.year == y)
            & (area["trade_date"].dt.month <= last_month)
            & (area["flow"] == flow)
            & (area["commodity_code"] == commodity)
            & (area["area_code"] == area_code)
        ]
        return float(rows["value_eur"].sum())

    def country_month(code, flow, when) -> float:
        rows = country[
            (country["trade_date"] == when)
            & (country["country_code"] == code)
            & (country["flow"] == flow)
        ]
        return float(rows["value_eur"].sum())

    def country_ytd(code, flow, y, last_month) -> float:
        rows = country[
            (country["trade_date"].dt.year == y)
            & (country["trade_date"].dt.month <= last_month)
            & (country["country_code"] == code)
            & (country["flow"] == flow)
        ]
        return float(rows["value_eur"].sum())

    exports = area_value(latest, "Exports", "101", "WORLD")
    imports = area_value(latest, "Imports", "101", "WORLD")
    exports_ly = area_value(latest - pd.DateOffset(years=1), "Exports", "101", "WORLD")
    pharma = area_value(latest, "Exports", "6004", "WORLD")
    office = area_value(latest, "Exports", "8005", "WORLD")
    organic = area_value(latest, "Exports", "6001", "WORLD")
    chemicals = float(
        area[
            (area["trade_date"] == latest)
            & (area["flow"] == "Exports")
            & (area["area_code"] == "WORLD")
            & (area["commodity_code"].isin([str(code) for code in range(6001, 6010)]))
        ]["value_eur"].sum()
    )
    machinery = float(
        area[
            (area["trade_date"] == latest)
            & (area["flow"] == "Exports")
            & (area["area_code"] == "WORLD")
            & (area["commodity_code"].isin([str(code) for code in range(8001, 8010)]))
        ]["value_eur"].sum()
    )
    us_exports = country_month("US", "Exports", latest)
    eu_exports = area_value(latest, "Exports", "101", "EU272020")
    uk_exports = area_value(latest, "Exports", "101", "GB")
    gb_exports = country_month("XB", "Exports", latest)
    ni_exports = country_month("XI", "Exports", latest)

    ytd_exports = ytd("Exports", "101", "WORLD", year, month)
    ytd_exports_prev = ytd("Exports", "101", "WORLD", year - 1, month)
    ytd_pharma = ytd("Exports", "6004", "WORLD", year, month)
    ytd_pharma_prev = ytd("Exports", "6004", "WORLD", year - 1, month)
    ytd_us = country_ytd("US", "Exports", year, month)
    ytd_us_prev = country_ytd("US", "Exports", year - 1, month)
    ytd_office = ytd("Exports", "8005", "WORLD", year, month)
    ytd_office_prev = ytd("Exports", "8005", "WORLD", year - 1, month)

    partner_exports = float(
        partner[
            (partner["trade_date"] == latest)
            & (partner["flow"] == "Exports")
            & (partner["commodity_code"] == "101")
        ]["value_eur"].sum()
    )
    country_exports = float(
        country[(country["trade_date"] == latest) & (country["flow"] == "Exports")]["value_eur"].sum()
    )

    checks = {
        "latest_month": latest_ts.strftime("%Y-%m"),
        "exports_bn": billion(exports),
        "imports_bn": billion(imports),
        "balance_bn": billion(exports - imports),
        "exports_yoy_pct": pct(exports, exports_ly),
        "chemicals_bn": billion(chemicals),
        "machinery_bn": billion(machinery),
        "pharma_bn": billion(pharma),
        "pharma_share_pct": round(pharma / exports * 100, 1),
        "office_bn": billion(office),
        "organic_bn": billion(organic),
        "us_exports_bn": billion(us_exports),
        "eu_exports_bn": billion(eu_exports),
        "uk_exports_bn": billion(uk_exports),
        "gb_plus_ni_bn": billion(gb_exports + ni_exports),
        "ytd_exports_bn": billion(ytd_exports),
        "ytd_exports_prev_bn": billion(ytd_exports_prev),
        "ytd_exports_yoy_pct": pct(ytd_exports, ytd_exports_prev),
        "ytd_pharma_bn": billion(ytd_pharma),
        "ytd_pharma_prev_bn": billion(ytd_pharma_prev),
        "ytd_pharma_yoy_pct": pct(ytd_pharma, ytd_pharma_prev),
        "ytd_pharma_share_pct": round(ytd_pharma / ytd_exports * 100, 1),
        "ytd_us_bn": billion(ytd_us),
        "ytd_us_prev_bn": billion(ytd_us_prev),
        "ytd_us_yoy_pct": pct(ytd_us, ytd_us_prev),
        "ytd_office_bn": billion(ytd_office),
        "ytd_office_prev_bn": billion(ytd_office_prev),
        "ytd_office_yoy_pct": pct(ytd_office, ytd_office_prev),
        "partner_coverage_pct": round(partner_exports / exports * 100, 1),
        "country_coverage_pct": round(country_exports / exports * 100, 1),
    }

    # Published October 2026 release, 16 December 2026.
    expected = {
        "exports_bn": 18.8,
        "imports_bn": 16.3,
        "chemicals_bn": 8.7,
        "machinery_bn": 5.8,
        "us_exports_bn": 4.7,
        "eu_exports_bn": 7.4,
        "uk_exports_bn": 2.9,
    }
    mismatches = []
    for key, published in expected.items():
        if abs(checks[key] - published) > 0.06:
            mismatches.append(f"{key}: table {checks[key]} vs release {published}")
    if abs(checks["uk_exports_bn"] - checks["gb_plus_ni_bn"]) > 0.02:
        mismatches.append("United Kingdom total does not match Great Britain plus Northern Ireland")
    if checks["partner_coverage_pct"] < 99.5 or checks["country_coverage_pct"] < 99.5:
        mismatches.append("Country tables do not cover the world export total")
    if mismatches:
        raise SystemExit("Headline checks failed:\n" + "\n".join(mismatches))

    dates = pd.DataFrame({"date": sorted(area["trade_date"].unique())})
    dates["date"] = pd.to_datetime(dates["date"])
    dates["year"] = dates["date"].dt.year
    dates["month"] = dates["date"].dt.month
    dates["month_name"] = dates["date"].dt.strftime("%B")
    dates["year_month"] = dates["date"].dt.strftime("%Y-%m")
    dates["month_label"] = dates["date"].dt.strftime("%b %Y")

    commodities = (
        area[["commodity_code", "commodity"]]
        .drop_duplicates()
        .sort_values("commodity_code")
        .reset_index(drop=True)
    )
    sections = commodities["commodity_code"].map(section_for)
    commodities["section_code"] = [item[0] for item in sections]
    commodities["section"] = [item[1] for item in sections]
    commodities["is_total"] = commodities["commodity_code"].eq("101")
    commodities["is_headline"] = commodities["commodity_code"].isin(["6004", "6001", "8005"])

    areas = (
        area[["area_code", "area"]]
        .drop_duplicates()
        .sort_values("area_code")
        .reset_index(drop=True)
    )

    countries = pd.concat(
        [
            country[["country_code", "country"]],
            partner[["country_code", "country"]],
        ],
        ignore_index=True,
    ).drop_duplicates("country_code")
    countries = countries.sort_values("country").reset_index(drop=True)

    fact_area = area.rename(columns={"trade_date": "date"})[
        ["date", "commodity_code", "area_code", "flow", "value_eur"]
    ]
    fact_country = country.rename(columns={"trade_date": "date"})[
        ["date", "country_code", "flow", "value_eur"]
    ]
    fact_partner = partner.rename(columns={"trade_date": "date"})[
        ["date", "commodity_code", "country_code", "flow", "value_eur"]
    ]

    dates.to_csv(POWERBI / "dim_date.csv", index=False, date_format="%Y-%m-%d")
    commodities.to_csv(POWERBI / "dim_commodity.csv", index=False)
    areas.to_csv(POWERBI / "dim_area.csv", index=False)
    countries.to_csv(POWERBI / "dim_country.csv", index=False)
    fact_area.to_csv(POWERBI / "fact_area.csv", index=False, date_format="%Y-%m-%d")
    fact_country.to_csv(POWERBI / "fact_country.csv", index=False, date_format="%Y-%m-%d")
    fact_partner.to_csv(POWERBI / "fact_partner.csv", index=False, date_format="%Y-%m-%d")

    (OUTPUTS / "summary.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    print(json.dumps(checks, indent=2))
    con.close()


if __name__ == "__main__":
    main()
