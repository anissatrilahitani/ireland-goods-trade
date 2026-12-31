"""Build the Power BI project for the Ireland goods trade monitor."""

from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi"
NAME = "Ireland Goods Trade Monitor"
DATA = (ROOT / "data" / "powerbi").as_posix()

NAVY, SLATE, BORDER = "#142D4E", "#334155", "#D9E2EC"
TEAL, RED, BLUE = "#0F6E6B", "#B54734", "#1F4E79"

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
VISUAL_SCHEMA = SCHEMA + "visualContainer/2.1.0/schema.json"


def tag() -> str:
    return str(uuid.uuid4())


def visual_id(seed: str) -> str:
    return hashlib.sha1(seed.encode()).hexdigest()[:20]


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def m_csv(filename: str, types: list[tuple[str, str]]) -> str:
    typed = ", ".join(f'{{"{name}", {kind}}}' for name, kind in types)
    path = f"{DATA}/{filename}"
    return (
        "\t\t\t\tlet\n"
        f'\t\t\t\t    Source = Csv.Document(File.Contents("{path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
        "\t\t\t\t    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n"
        f'\t\t\t\t    Typed = Table.TransformColumnTypes(Headers, {{{typed}}}, "en-IE")\n'
        "\t\t\t\tin\n"
        "\t\t\t\t    Typed\n"
    )


def tmdl_name(name: str) -> str:
    if any(char in name for char in " .=:'") or name[:1].isdigit():
        return "'" + name.replace("'", "''") + "'"
    return name


def tmdl_text(value: str) -> str:
    if value != value.strip() or '"' in value or "," in value or ":" in value:
        return '"' + value.replace('"', '""') + '"'
    return value


def dax_expression(expression: str) -> str:
    lines = expression.splitlines()
    if len(lines) == 1:
        return expression
    body = "\n".join(f"\t\t\t{line}" for line in lines)
    return "\n" + body


def column(name: str, data_type: str, source: str, fmt: str | None = None, hidden: bool = False, sort_by: str | None = None) -> str:
    lines = [
        f"\tcolumn {tmdl_name(name)}",
        f"\t\tdataType: {data_type}",
    ]
    if fmt:
        lines.append(f"\t\tformatString: {tmdl_text(fmt)}")
    if hidden:
        lines.append("\t\tisHidden")
    lines.extend(
        [
            f"\t\tlineageTag: {tag()}",
            "\t\tsummarizeBy: none",
            f"\t\tsourceColumn: {source}",
        ]
    )
    if sort_by:
        lines.append(f"\t\tsortByColumn: {tmdl_name(sort_by)}")
    lines.append("")
    lines.append("\t\tannotation SummarizationSetBy = Automatic")
    lines.append("")
    return "\n".join(lines)


def table_file(name: str, columns: list[str], filename: str, types: list[tuple[str, str]], extra: str = "") -> str:
    body = [f"table {name}", f"\tlineageTag: {tag()}", ""]
    if extra:
        body.append(extra)
    body.extend(columns)
    body.append(f"\tpartition {name} = m")
    body.append("\t\tmode: import")
    body.append("\t\tsource =")
    body.append(m_csv(filename, types).rstrip("\n"))
    body.append("")
    body.append("\tannotation PBI_ResultType = Table")
    body.append("")
    return "\n".join(body)


def measures_table() -> str:
    measures = [
        ("Area Exports", 'CALCULATE(SUM(FactArea[Value]), FactArea[Flow] = "Exports")', "#,##0"),
        ("Area Imports", 'CALCULATE(SUM(FactArea[Value]), FactArea[Flow] = "Imports")', "#,##0"),
        ("Country Exports", 'CALCULATE(SUM(FactCountry[Value]), FactCountry[Flow] = "Exports")', "#,##0"),
        ("Partner Exports", 'CALCULATE(SUM(FactPartner[Value]), FactPartner[Flow] = "Exports")', "#,##0"),
        ("Latest Month", "MAX(DimDate[Date])", "MMM yyyy"),
        (
            "World Exports",
            'CALCULATE([Area Exports], DimArea[Area Code] = "WORLD", DimCommodity[Commodity Code] = "101")',
            "#,##0",
        ),
        (
            "World Imports",
            'CALCULATE([Area Imports], DimArea[Area Code] = "WORLD", DimCommodity[Commodity Code] = "101")',
            "#,##0",
        ),
        ("Trade Balance", "[World Exports] - [World Imports]", "#,##0"),
        (
            "Latest World Exports",
            "VAR Latest = [Latest Month]\n"
            "RETURN DIVIDE(CALCULATE([World Exports], DimDate[Date] = Latest), 1000000000)",
            "0.00",
        ),
        (
            "Latest World Imports",
            "VAR Latest = [Latest Month]\n"
            "RETURN DIVIDE(CALCULATE([World Imports], DimDate[Date] = Latest), 1000000000)",
            "0.00",
        ),
        (
            "Latest Trade Balance",
            "VAR Latest = [Latest Month]\n"
            "RETURN DIVIDE(CALCULATE([Trade Balance], DimDate[Date] = Latest), 1000000000)",
            "0.00",
        ),
        (
            "Latest Export Change",
            "VAR Latest = [Latest Month]\n"
            "VAR CurrentValue = CALCULATE([World Exports], DimDate[Date] = Latest)\n"
            "VAR PriorValue = CALCULATE([World Exports], DimDate[Date] = EDATE(Latest, -12))\n"
            "RETURN DIVIDE(CurrentValue - PriorValue, PriorValue)",
            "0.0%",
        ),
        (
            "Latest Pharma Exports",
            "VAR Latest = [Latest Month]\n"
            'RETURN DIVIDE(CALCULATE([Area Exports], DimArea[Area Code] = "WORLD", DimCommodity[Commodity Code] = "6004", DimDate[Date] = Latest), 1000000000)',
            "0.00",
        ),
        (
            "Latest Pharma Share",
            "DIVIDE([Latest Pharma Exports], [Latest World Exports])",
            "0.0%",
        ),
        (
            "Latest US Exports",
            "VAR Latest = [Latest Month]\n"
            'RETURN DIVIDE(CALCULATE([Country Exports], DimCountry[Country Code] = "US", DimDate[Date] = Latest), 1000000000)',
            "0.00",
        ),
        (
            "YTD World Exports",
            "VAR LatestDate = [Latest Month]\n"
            "VAR StartDate = DATE(YEAR(LatestDate), 1, 1)\n"
            "RETURN DIVIDE(CALCULATE([World Exports], DimDate[Date] >= StartDate, DimDate[Date] <= LatestDate), 1000000000)",
            "0.00",
        ),
        (
            "YTD Export Change",
            "VAR LatestDate = [Latest Month]\n"
            "VAR StartDate = DATE(YEAR(LatestDate), 1, 1)\n"
            "VAR CurrentValue = CALCULATE([World Exports], DimDate[Date] >= StartDate, DimDate[Date] <= LatestDate)\n"
            "VAR PriorValue = CALCULATE([World Exports], DimDate[Date] >= EDATE(StartDate, -12), DimDate[Date] <= EDATE(LatestDate, -12))\n"
            "RETURN DIVIDE(CurrentValue - PriorValue, PriorValue)",
            "0.0%",
        ),
        (
            "YTD Pharma Change",
            "VAR LatestDate = [Latest Month]\n"
            "VAR StartDate = DATE(YEAR(LatestDate), 1, 1)\n"
            'VAR CurrentValue = CALCULATE([Area Exports], DimArea[Area Code] = "WORLD", DimCommodity[Commodity Code] = "6004", DimDate[Date] >= StartDate, DimDate[Date] <= LatestDate)\n'
            'VAR PriorValue = CALCULATE([Area Exports], DimArea[Area Code] = "WORLD", DimCommodity[Commodity Code] = "6004", DimDate[Date] >= EDATE(StartDate, -12), DimDate[Date] <= EDATE(LatestDate, -12))\n'
            "RETURN DIVIDE(CurrentValue - PriorValue, PriorValue)",
            "0.0%",
        ),
        (
            "YTD US Change",
            "VAR LatestDate = [Latest Month]\n"
            "VAR StartDate = DATE(YEAR(LatestDate), 1, 1)\n"
            'VAR CurrentValue = CALCULATE([Country Exports], DimCountry[Country Code] = "US", DimDate[Date] >= StartDate, DimDate[Date] <= LatestDate)\n'
            'VAR PriorValue = CALCULATE([Country Exports], DimCountry[Country Code] = "US", DimDate[Date] >= EDATE(StartDate, -12), DimDate[Date] <= EDATE(LatestDate, -12))\n'
            "RETURN DIVIDE(CurrentValue - PriorValue, PriorValue)",
            "0.0%",
        ),
        (
            "World Product Exports",
            'CALCULATE([Area Exports], DimArea[Area Code] = "WORLD", DimCommodity[Is Total] = FALSE())',
            "#,##0",
        ),
        (
            "Latest Product Exports",
            "VAR Latest = [Latest Month]\n"
            "RETURN CALCULATE([World Product Exports], DimDate[Date] = Latest)",
            "#,##0",
        ),
        (
            "Latest Area Exports",
            "VAR Latest = [Latest Month]\n"
            'RETURN CALCULATE([Area Exports], DimCommodity[Commodity Code] = "101", DimDate[Date] = Latest)',
            "#,##0",
        ),
        (
            "Headline Product Exports",
            'CALCULATE([Area Exports], DimArea[Area Code] = "WORLD", DimCommodity[Is Headline] = TRUE())',
            "#,##0",
        ),
        (
            "Latest Country Exports",
            "VAR Latest = [Latest Month]\n"
            "RETURN CALCULATE([Country Exports], DimDate[Date] = Latest)",
            "#,##0",
        ),
        (
            "Latest Pharma Partner Exports",
            "VAR Latest = [Latest Month]\n"
            'RETURN CALCULATE([Partner Exports], DimCommodity[Commodity Code] = "6004", DimDate[Date] = Latest)',
            "#,##0",
        ),
        (
            "Area Exports bn",
            "DIVIDE([World Exports], 1000000000)",
            "0.00",
        ),
        (
            "Area Imports bn",
            "DIVIDE([World Imports], 1000000000)",
            "0.00",
        ),
        (
            "Headline Exports bn",
            "DIVIDE([Headline Product Exports], 1000000000)",
            "0.00",
        ),
    ]
    parts = ["table 'Key Measures'", f"\tlineageTag: {tag()}", ""]
    for name, expression, fmt in measures:
        parts.append(f"\tmeasure {tmdl_name(name)} = {dax_expression(expression)}")
        parts.append(f"\t\tformatString: {tmdl_text(fmt)}")
        parts.append(f"\t\tlineageTag: {tag()}")
        parts.append("")
    parts.append("\tpartition 'Key Measures' = m")
    parts.append("\t\tmode: import")
    parts.append("\t\tsource =")
    parts.append('\t\t\t\t#table({"Placeholder"}, {{1}})')
    parts.append("")
    parts.append("\tcolumn Placeholder")
    parts.append("\t\tdataType: int64")
    parts.append("\t\tisHidden")
    parts.append(f"\t\tlineageTag: {tag()}")
    parts.append("\t\tsummarizeBy: none")
    parts.append("\t\tsourceColumn: Placeholder")
    parts.append("")
    return "\n".join(parts)


def write_model() -> None:
    model = OUT / f"{NAME}.SemanticModel"
    definition = model / "definition"
    tables = definition / "tables"
    tables.mkdir(parents=True)
    write_json(
        model / "definition.pbism",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2",
            "settings": {"qnaEnabled": False},
        },
    )
    write_json(
        model / ".platform",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": "SemanticModel", "displayName": NAME},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid4())},
        },
    )
    (definition / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1606\n", encoding="utf-8")
    table_names = ["DimDate", "DimCommodity", "DimArea", "DimCountry", "FactArea", "FactCountry", "FactPartner", "Key Measures"]
    refs = "\n".join(f"ref table {tmdl_name(name)}" for name in table_names)
    (definition / "model.tmdl").write_text(
        "model Model\n"
        "\tculture: en-IE\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: en-IE\n"
        "\tdataAccessOptions\n"
        "\t\tlegacyRedirects\n"
        "\t\treturnErrorValuesAsNull\n\n"
        f"annotation PBI_QueryOrder = {json.dumps(table_names)}\n\n"
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
        f"{refs}\n\n"
        "ref cultureInfo en-IE\n",
        encoding="utf-8",
    )

    (tables / "DimDate.tmdl").write_text(
        table_file(
            "DimDate",
            [
                column("Date", "dateTime", "date", "yyyy-mm-dd"),
                column("Year", "int64", "year", "0"),
                column("Month", "int64", "month", "0", hidden=True),
                column("Month Name", "string", "month_name"),
                column("Year Month", "string", "year_month"),
                column("Month Label", "string", "month_label", sort_by="Date"),
            ],
            "dim_date.csv",
            [
                ("date", "type date"),
                ("year", "Int64.Type"),
                ("month", "Int64.Type"),
                ("month_name", "type text"),
                ("year_month", "type text"),
                ("month_label", "type text"),
            ],
            extra="\tdataCategory: Time\n\n",
        ),
        encoding="utf-8",
    )
    (tables / "DimCommodity.tmdl").write_text(
        table_file(
            "DimCommodity",
            [
                column("Commodity Code", "string", "commodity_code"),
                column("Commodity", "string", "commodity"),
                column("Section Code", "string", "section_code", hidden=True),
                column("Section", "string", "section"),
                column("Is Total", "boolean", "is_total", hidden=True),
                column("Is Headline", "boolean", "is_headline", hidden=True),
            ],
            "dim_commodity.csv",
            [
                ("commodity_code", "type text"),
                ("commodity", "type text"),
                ("section_code", "type text"),
                ("section", "type text"),
                ("is_total", "type logical"),
                ("is_headline", "type logical"),
            ],
        ),
        encoding="utf-8",
    )
    (tables / "DimArea.tmdl").write_text(
        table_file(
            "DimArea",
            [
                column("Area Code", "string", "area_code", hidden=True),
                column("Area", "string", "area"),
            ],
            "dim_area.csv",
            [("area_code", "type text"), ("area", "type text")],
        ),
        encoding="utf-8",
    )
    (tables / "DimCountry.tmdl").write_text(
        table_file(
            "DimCountry",
            [
                column("Country Code", "string", "country_code", hidden=True),
                column("Country", "string", "country"),
            ],
            "dim_country.csv",
            [("country_code", "type text"), ("country", "type text")],
        ),
        encoding="utf-8",
    )
    (tables / "FactArea.tmdl").write_text(
        table_file(
            "FactArea",
            [
                column("Date", "dateTime", "date", "yyyy-mm-dd", hidden=True),
                column("Commodity Code", "string", "commodity_code", hidden=True),
                column("Area Code", "string", "area_code", hidden=True),
                column("Flow", "string", "flow"),
                column("Value", "double", "value_eur", "#,##0"),
            ],
            "fact_area.csv",
            [
                ("date", "type date"),
                ("commodity_code", "type text"),
                ("area_code", "type text"),
                ("flow", "type text"),
                ("value_eur", "type number"),
            ],
        ),
        encoding="utf-8",
    )
    (tables / "FactCountry.tmdl").write_text(
        table_file(
            "FactCountry",
            [
                column("Date", "dateTime", "date", "yyyy-mm-dd", hidden=True),
                column("Country Code", "string", "country_code", hidden=True),
                column("Flow", "string", "flow"),
                column("Value", "double", "value_eur", "#,##0"),
            ],
            "fact_country.csv",
            [
                ("date", "type date"),
                ("country_code", "type text"),
                ("flow", "type text"),
                ("value_eur", "type number"),
            ],
        ),
        encoding="utf-8",
    )
    (tables / "FactPartner.tmdl").write_text(
        table_file(
            "FactPartner",
            [
                column("Date", "dateTime", "date", "yyyy-mm-dd", hidden=True),
                column("Commodity Code", "string", "commodity_code", hidden=True),
                column("Country Code", "string", "country_code", hidden=True),
                column("Flow", "string", "flow"),
                column("Value", "double", "value_eur", "#,##0"),
            ],
            "fact_partner.csv",
            [
                ("date", "type date"),
                ("commodity_code", "type text"),
                ("country_code", "type text"),
                ("flow", "type text"),
                ("value_eur", "type number"),
            ],
        ),
        encoding="utf-8",
    )
    (tables / "Key Measures.tmdl").write_text(measures_table(), encoding="utf-8")

    relationships = [
        ("FactArea", "Date", "DimDate", "Date"),
        ("FactArea", "Commodity Code", "DimCommodity", "Commodity Code"),
        ("FactArea", "Area Code", "DimArea", "Area Code"),
        ("FactCountry", "Date", "DimDate", "Date"),
        ("FactCountry", "Country Code", "DimCountry", "Country Code"),
        ("FactPartner", "Date", "DimDate", "Date"),
        ("FactPartner", "Commodity Code", "DimCommodity", "Commodity Code"),
        ("FactPartner", "Country Code", "DimCountry", "Country Code"),
    ]
    blocks = []
    for left_table, left_col, right_table, right_col in relationships:
        left = f"'{left_col}'" if " " in left_col else left_col
        right = f"'{right_col}'" if " " in right_col else right_col
        blocks.append(
            f"relationship {uuid.uuid4()}\n"
            f"\tfromColumn: {left_table}.{left}\n"
            f"\ttoColumn: {right_table}.{right}\n"
        )
    (definition / "relationships.tmdl").write_text("\n".join(blocks), encoding="utf-8")
    (definition / "cultures").mkdir(exist_ok=True)
    (definition / "cultures" / "en-IE.tmdl").write_text(
        "cultureInfo en-IE\n\n"
        "\tlinguisticMetadata =\n"
        "\t\t\t{\n"
        '\t\t\t  "Version": "1.0.0",\n'
        '\t\t\t  "Language": "en-IE"\n'
        "\t\t\t}\n"
        "\t\tcontentType: json\n",
        encoding="utf-8",
    )


def lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def colour(hex_code: str) -> dict:
    return {"solid": {"color": lit(f"'{hex_code}'")}}


def container(title: str | None) -> dict:
    title_props = {"show": lit("false")}
    if title:
        title_props = {
            "show": lit("true"),
            "text": lit("'" + title.replace("'", "''") + "'"),
            "fontSize": lit("12D"),
            "fontColor": colour(NAVY),
        }
    return {
        "title": [{"properties": title_props}],
        "background": [{"properties": {"show": lit("true"), "color": colour("#FFFFFF"), "transparency": lit("0D")}}],
        "border": [{"properties": {"show": lit("true"), "color": colour(BORDER), "radius": lit("8D")}}],
    }


def measure_field(name: str) -> dict:
    return {
        "field": {"Measure": {"Expression": {"SourceRef": {"Entity": "Key Measures"}}, "Property": name}},
        "queryRef": f"Key Measures.{name}",
        "nativeQueryRef": name,
    }


def column_field(table: str, name: str) -> dict:
    return {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
        "queryRef": f"{table}.{name}",
        "nativeQueryRef": name,
    }


def base(seed: str, x: int, y: int, w: int, h: int, body: dict) -> dict:
    return {
        "$schema": VISUAL_SCHEMA,
        "name": visual_id(seed),
        "position": {"x": x, "y": y, "z": 0, "height": h, "width": w, "tabOrder": 0},
        "visual": {**body, "drillFilterOtherVisuals": False},
    }


def textbox(seed: str, x: int, y: int, w: int, h: int, heading: str, sub: str) -> dict:
    def run(text: str, size: str, weight: str, color: str) -> dict:
        return {
            "textRuns": [{"value": text, "textStyle": {"fontFamily": "Segoe UI", "fontSize": size, "fontWeight": weight, "color": color}}],
            "horizontalTextAlignment": "left",
        }

    return base(
        seed,
        x,
        y,
        w,
        h,
        {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": [run(heading, "20pt", "bold", NAVY), run(sub, "10pt", "normal", SLATE)]}}]},
        },
    )


def card(seed: str, x: int, y: int, w: int, h: int, title: str, measure: str) -> dict:
    return base(
        seed,
        x,
        y,
        w,
        h,
        {
            "visualType": "cardVisual",
            "query": {"queryState": {"Data": {"projections": [measure_field(measure)]}}},
            "visualContainerObjects": container(title),
            "objects": {
                "value": [{"selector": {"id": "default"}, "properties": {"fontSize": lit("22D")}}],
                "label": [{"selector": {"id": "default"}, "properties": {"show": lit("false")}}],
            },
        },
    )


def top_n_filter(category_table: str, category: str, measure: str, count: int) -> dict:
    return {
        "name": visual_id(f"topn-{category_table}-{measure}-{count}"),
        "type": "TopN",
        "howCreated": "User",
        "filter": {
            "Version": 2,
            "From": [
                {
                    "Name": "subquery",
                    "Expression": {
                        "Subquery": {
                            "Query": {
                                "Version": 2,
                                "From": [
                                    {"Name": "c", "Entity": category_table, "Type": 0},
                                    {"Name": "m", "Entity": "Key Measures", "Type": 0},
                                ],
                                "Select": [
                                    {
                                        "Column": {
                                            "Expression": {"SourceRef": {"Source": "c"}},
                                            "Property": category,
                                        },
                                        "Name": "field",
                                    }
                                ],
                                "OrderBy": [
                                    {
                                        "Direction": 2,
                                        "Expression": {
                                            "Measure": {
                                                "Expression": {"SourceRef": {"Source": "m"}},
                                                "Property": measure,
                                            }
                                        },
                                    }
                                ],
                                "Top": count,
                            }
                        }
                    },
                    "Type": 2,
                },
                {"Name": "c", "Entity": category_table, "Type": 0},
            ],
            "Where": [
                {
                    "Condition": {
                        "In": {
                            "Expressions": [
                                {
                                    "Column": {
                                        "Expression": {"SourceRef": {"Source": "c"}},
                                        "Property": category,
                                    }
                                }
                            ],
                            "Table": {"SourceRef": {"Source": "subquery"}},
                        }
                    }
                }
            ],
        },
    }


def chart(
    seed: str,
    x: int,
    y: int,
    w: int,
    h: int,
    title: str,
    kind: str,
    category_table: str,
    category: str,
    measures: list[str],
    series_table: str | None = None,
    series: str | None = None,
    sort_measure: str | None = None,
    top_n: int | None = None,
) -> dict:
    query_state = {
        "Category": {"projections": [column_field(category_table, category)]},
        "Y": {"projections": [measure_field(name) for name in measures]},
    }
    if series_table and series:
        query_state["Series"] = {"projections": [column_field(series_table, series)]}
    query = {"queryState": query_state}
    if sort_measure:
        query["sortDefinition"] = {
            "sort": [
                {
                    "field": {
                        "Measure": {
                            "Expression": {"SourceRef": {"Entity": "Key Measures"}},
                            "Property": sort_measure,
                        }
                    },
                    "direction": "Descending",
                }
            ],
            "isDefaultSort": True,
        }
    visual = base(
        seed,
        x,
        y,
        w,
        h,
        {
            "visualType": kind,
            "query": query,
            "visualContainerObjects": container(title),
        },
    )
    if top_n and sort_measure:
        visual["filterConfig"] = {"filters": [top_n_filter(category_table, category, sort_measure, top_n)]}
    return visual


def table(seed: str, x: int, y: int, w: int, h: int, title: str, fields: list[dict]) -> dict:
    return base(
        seed,
        x,
        y,
        w,
        h,
        {
            "visualType": "tableEx",
            "query": {
                "queryState": {"Values": {"projections": fields}},
                "sortDefinition": {
                    "sort": [
                        {
                            "field": {
                                "Measure": {
                                    "Expression": {"SourceRef": {"Entity": "Key Measures"}},
                                    "Property": "Latest Country Exports",
                                }
                            },
                            "direction": "Descending",
                        }
                    ],
                    "isDefaultSort": True,
                },
            },
            "visualContainerObjects": container(title),
        },
    )


def pages() -> list[tuple[str, str, list[dict]]]:
    overview = [
        textbox(
            "p1-title",
            20,
            12,
            1240,
            72,
            "Ireland goods trade, October 2026",
            "CSO merchandise trade. Cards use the latest month. The year-to-date figures run from January to October.",
        ),
        card("p1-c1", 20, 96, 200, 108, "Exports, €bn", "Latest World Exports"),
        card("p1-c2", 232, 96, 200, 108, "Imports, €bn", "Latest World Imports"),
        card("p1-c3", 444, 96, 200, 108, "Trade balance, €bn", "Latest Trade Balance"),
        card("p1-c4", 656, 96, 200, 108, "Exports vs last year", "Latest Export Change"),
        card("p1-c5", 868, 96, 192, 108, "Pharma share", "Latest Pharma Share"),
        card("p1-c6", 1072, 96, 188, 108, "Exports to the US, €bn", "Latest US Exports"),
        chart("p1-trend", 20, 220, 760, 340, "World exports and imports, euro billion", "lineChart", "DimDate", "Month Label", ["Area Exports bn", "Area Imports bn"]),
        chart("p1-area", 796, 220, 464, 340, "Exports by area, latest month", "barChart", "DimArea", "Area", ["Latest Area Exports"], sort_measure="Latest Area Exports"),
        textbox(
            "p1-note",
            20,
            576,
            1240,
            200,
            "What changed in 2026",
            "January to October exports are lower than the same months of 2025, mainly because pharmaceutical exports and exports to the United States fell. October itself is higher than October 2025. These are customs values for goods, not services or royalties.",
        ),
    ]
    products = [
        textbox(
            "p2-title",
            20,
            12,
            1240,
            72,
            "Which products drive the exports",
            "Pharmaceutical products, organic chemicals and office machines are the headline groups. The total row is left out of the ranking.",
        ),
        card("p2-c1", 20, 96, 240, 108, "Pharma exports, €bn", "Latest Pharma Exports"),
        card("p2-c2", 276, 96, 240, 108, "Year-to-date exports, €bn", "YTD World Exports"),
        card("p2-c3", 532, 96, 240, 108, "Year-to-date export change", "YTD Export Change"),
        card("p2-c4", 788, 96, 230, 108, "Year-to-date pharma change", "YTD Pharma Change"),
        card("p2-c5", 1034, 96, 226, 108, "Year-to-date US change", "YTD US Change"),
        chart("p2-rank", 20, 220, 620, 540, "Largest export products, latest month", "barChart", "DimCommodity", "Commodity", ["Latest Product Exports"], sort_measure="Latest Product Exports", top_n=10),
        chart("p2-head", 656, 220, 604, 540, "Headline products since 2015, euro billion", "lineChart", "DimDate", "Month Label", ["Headline Exports bn"], "DimCommodity", "Commodity"),
    ]
    destinations = [
        textbox(
            "p3-title",
            20,
            12,
            1240,
            72,
            "Where the goods go",
            "Country totals start in 2020. Pharmaceutical destinations use the CSO partner table, including the United States, Great Britain and Northern Ireland.",
        ),
        chart("p3-country", 20, 96, 620, 400, "Largest export destinations, latest month", "barChart", "DimCountry", "Country", ["Latest Country Exports"], sort_measure="Latest Country Exports", top_n=10),
        chart("p3-pharma", 656, 96, 604, 400, "Pharmaceutical export destinations, latest month", "barChart", "DimCountry", "Country", ["Latest Pharma Partner Exports"], sort_measure="Latest Pharma Partner Exports", top_n=10),
        table(
            "p3-table",
            20,
            512,
            1240,
            260,
            "Latest month exports by country",
            [column_field("DimCountry", "Country"), measure_field("Latest Country Exports"), measure_field("Latest Pharma Partner Exports")],
        ),
    ]
    methods = [
        textbox(
            "p4-title",
            20,
            16,
            1240,
            70,
            "Methods, sources and limits",
            "Ireland Goods Trade Monitor. Portfolio project by Anissa Tri Lahitani.",
        ),
        textbox(
            "p4-body",
            20,
            100,
            1240,
            140,
            "Question",
            "Which products and countries drive Ireland's goods exports, and how large is the 2026 fall in pharmaceutical exports and exports to the United States?",
        ),
        textbox(
            "p4-data",
            20,
            256,
            1240,
            180,
            "Data and method",
            "CSO tables TSM09, TSM10 and TSM13, updated with the October 2026 release on 16 December 2026. Values are converted from euro thousand to euro. Year-to-date means January to October. Chemicals are the sum of SITC divisions 51 to 59. Machinery and transport equipment are the sum of divisions 71 to 79.",
        ),
        textbox(
            "p4-limits",
            20,
            452,
            1240,
            200,
            "Limits",
            "These are goods values from customs records. They do not include services, royalties or intellectual-property flows. CSO revises recent months, so a figure in an earlier release can differ from the current table. The United Kingdom area in TSM09 is Great Britain plus Northern Ireland. A rise in export value is not the same thing as a rise in the quantity shipped.",
        ),
    ]
    return [
        ("Overview", "overview", overview),
        ("Products", "products", products),
        ("Destinations", "destinations", destinations),
        ("Methods", "methods", methods),
    ]


def write_report() -> None:
    report = OUT / f"{NAME}.Report"
    write_json(
        report / ".platform",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": "Report", "displayName": NAME},
            "config": {"version": "2.0", "logicalId": str(uuid.uuid4())},
        },
    )
    write_json(
        report / "definition.pbir",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}},
        },
    )
    write_json(
        report / "definition" / "version.json",
        {"$schema": SCHEMA + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
    )
    write_json(
        report / "definition" / "report.json",
        {
            "$schema": SCHEMA + "report/3.3.0/schema.json",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY26SU12",
                    "reportVersionAtImport": {
                        "visual": "2.6.0",
                        "report": "3.1.0",
                        "page": "2.3.0",
                    },
                    "type": "SharedResources",
                }
            },
            "settings": {"useEnhancedTooltips": True},
        },
    )
    page_ids = []
    for display, seed, visuals in pages():
        page_id = visual_id(seed)
        page_ids.append(page_id)
        folder = report / "definition" / "pages" / page_id
        write_json(
            folder / "page.json",
            {
                "$schema": SCHEMA + "page/2.0.0/schema.json",
                "name": page_id,
                "displayName": display,
                "displayOption": "FitToPage",
                "width": 1280,
                "height": 800,
            },
        )
        for visual in visuals:
            write_json(folder / "visuals" / visual["name"] / "visual.json", visual)
    write_json(
        report / "definition" / "pages" / "pages.json",
        {
            "$schema": SCHEMA + "pagesMetadata/1.0.0/schema.json",
            "pageOrder": page_ids,
            "activePageName": page_ids[0],
        },
    )


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    write_json(
        OUT / f"{NAME}.pbip",
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    write_model()
    write_report()
    print(OUT / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
