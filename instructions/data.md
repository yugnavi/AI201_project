# Data

| ID | Source | Script | Notes |
|---|---|---|---|
| W | Open-Meteo Historical Weather API, ERA5 only, daily precip + mean temp, 1940→ | `src/download_weather.py` | No key (non-commercial). Credit Copernicus. Region = mean of 1–3 points (approx. city coords; replace with rice-area centroids later) |
| ONI | NOAA CPC `oni.ascii.txt` | `src/download_oni.py` | Season mapped to centre month |
| PSA | OpenStat matrix 2E4EVCP0: palay by ecosystem (irrigated/rainfed), quarter, province, 1987–2025 | `src/download_psa.py` | API path unverified; manual steps in the script. Max 100,000 cells per query → select only irrigated + rainfed palay, quarters |

Raw data in `data/raw/{weather,oni,psa}/` is never edited. Processed: `data/processed/region_monthly.csv`.

## Known issues — handle, don't hide
- ERA5 rainfall is less reliable in the tropics and before ~1979. State it; CHIRPS in the paper.
- Province boundaries change over time (OpenStat footnotes). Aggregate PSA data to regions consistent with `config/regions.yaml`.
- Negros Island Region: Bacolod point in R06, Dumaguete in R07 (pre-2024 regions). Document in methods.
- Latest PSA year is preliminary.

## First run (go/no-go)
`python src/check_data.py` → `results/data_check.txt`.
GO if: no large gaps, and most regions show SPI-3 <= -1 during 1997–98 and 2015–16.
If almost none do, STOP: check units/aggregation before modelling.

## Commands
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/base.txt
python src/spi.py                       # self-test
python src/download_weather.py --test   # connectivity
python src/download_weather.py          # ~45 points x 9 chunks; resumable
python src/download_oni.py
python src/download_psa.py              # or manual steps in the docstring
python src/build_monthly.py
python src/check_data.py                # read results/data_check.txt before continuing
```
