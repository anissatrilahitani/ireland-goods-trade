-- Headline checks against the CSO Goods Exports and Imports release.
-- Values are returned in euro billion, rounded for reading.

CREATE OR REPLACE TABLE headline_month AS
SELECT
    trade_date,
    ROUND(SUM(CASE WHEN flow = 'Exports' THEN value_eur END) / 1e9, 3) AS exports_bn,
    ROUND(SUM(CASE WHEN flow = 'Imports' THEN value_eur END) / 1e9, 3) AS imports_bn
FROM area_trade
WHERE area_code = 'WORLD'
  AND commodity_code = '101'
GROUP BY trade_date;

CREATE OR REPLACE TABLE headline_product AS
SELECT
    trade_date,
    commodity_code,
    commodity,
    ROUND(SUM(CASE WHEN flow = 'Exports' THEN value_eur END) / 1e9, 3) AS exports_bn
FROM area_trade
WHERE area_code = 'WORLD'
  AND commodity_code IN ('6004', '6001', '8005')
GROUP BY trade_date, commodity_code, commodity;
