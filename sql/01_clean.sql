-- Clean the CSO merchandise trade extracts.
-- Source values are euro thousand. The cleaned tables store euro.

CREATE OR REPLACE TABLE area_trade AS
SELECT
    CAST(strptime(CAST("TLIST(M1)" AS VARCHAR), '%Y%m') AS DATE) AS trade_date,
    CAST(CAST("C02487V03011" AS INTEGER) AS VARCHAR) AS commodity_code,
    "Commodity Group" AS commodity,
    CAST("C03409V04104" AS VARCHAR) AS area_code,
    CASE
        WHEN "C03409V04104" = 'WORLD' THEN 'World'
        WHEN "C03409V04104" = 'EU272020' THEN 'European Union'
        WHEN "C03409V04104" = 'GB' THEN 'United Kingdom'
        WHEN "C03409V04104" = 'ZZEUEX' THEN 'Outside the EU'
        ELSE "Area"
    END AS area,
    CASE
        WHEN "STATISTIC" = 'TSM09C02' THEN 'Exports'
        ELSE 'Imports'
    END AS flow,
    CAST("VALUE" AS DOUBLE) * 1000 AS value_eur
FROM read_csv_auto('data/raw/tsm09.csv', header = true)
WHERE "C03409V04104" IN ('WORLD', 'EU272020', 'GB', 'ZZEUEX')
  AND "VALUE" IS NOT NULL;

CREATE OR REPLACE TABLE country_trade AS
SELECT
    CAST(strptime(CAST("TLIST(M1)" AS VARCHAR), '%Y%m') AS DATE) AS trade_date,
    CAST("C03599V04340" AS VARCHAR) AS country_code,
    CASE
        WHEN "C03599V04340" = 'US' THEN 'United States'
        WHEN "C03599V04340" = 'XB' THEN 'Great Britain'
        ELSE "Countries and Territories"
    END AS country,
    CASE
        WHEN "STATISTIC" = 'TSM13C02' THEN 'Exports'
        ELSE 'Imports'
    END AS flow,
    CAST("VALUE" AS DOUBLE) * 1000 AS value_eur
FROM read_csv_auto('data/raw/tsm13.csv', header = true)
WHERE "VALUE" IS NOT NULL;

CREATE OR REPLACE TABLE partner_trade AS
SELECT
    CAST(strptime(CAST("TLIST(M1)" AS VARCHAR), '%Y%m') AS DATE) AS trade_date,
    CAST(CAST("C02487V03011" AS INTEGER) AS VARCHAR) AS commodity_code,
    "Commodity group" AS commodity,
    CAST("C03409V04104" AS VARCHAR) AS country_code,
    CASE
        WHEN "C03409V04104" = 'US' THEN 'United States'
        WHEN "C03409V04104" = 'XB' THEN 'Great Britain'
        ELSE "Countries and Territories"
    END AS country,
    CASE
        WHEN "STATISTIC" = 'TSM10C02' THEN 'Exports'
        ELSE 'Imports'
    END AS flow,
    CAST("VALUE" AS DOUBLE) * 1000 AS value_eur
FROM read_csv_auto('data/raw/tsm10.csv', header = true)
WHERE "VALUE" IS NOT NULL;
