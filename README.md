# nycps-ece-sites
Generate data on NYCPS ECE sites

## Using this package

Install as a git dependency:

```sh
uv add git+https://github.com/MODA-NYC/nycps-ece-sites.git
```

Then load site data for one or more years:

```python
from nycps_ece_sites import load_sites

# Single year
df = load_sites(2025)

# Multiple years — returns a concatenated DataFrame
df = load_sites([2023, 2024, 2025])
```

The returned DataFrame is at `(schooldbn, admission_process, program_code)` grain and includes geocoded coordinates, community district, and program-level admissions data. 

When updates have been made to this repo, remember to sync:

```sh
uv sync --upgrade-package nycps-ece-sites
```

## Running the pipeline

The pipeline runs extract -> geocode -> transform for each year. By default it only transforms years that already have raw and geocoded files; missing files are reported along with the flag needed to create them.

```python
from nycps_ece_sites import main

main()                                   # transform years that are ready
main(years=[2026], extract=True)         # download missing raw files
main(years=[2026], geocode=True)         # geocode years with no geocoded csv
main(years=[2026], regeocode=True)       # rebuild geocoded csv using the address cache
```

Or from the command line, with the same flag names:

```sh
uv run python src/nycps_ece_sites/main.py --year 2026 --geocode
```

| Flag | Effect |
|---|---|
| `extract` | Download raw files that are missing |
| `redownload` | Re-download raw files even if they exist (requires `years`) |
| `geocode` | Geocode years with no geocoded CSV |
| `regeocode` | Rebuild geocoded CSVs using the address cache. Use after editing address corrections |
| `refresh` | Rebuild geocoded CSVs ignoring the cache; calls the API for every address (requires `years`) |

### Address cache

Successful GeoClient responses are saved to `data/geocode/address_cache.csv`, keyed on the formatted address. Re-running only sends uncached (new or previously failed) addresses to the API. Use `regeocode` after editing corrections; use `refresh` (or delete the cache file) only to pick up changes in GeoClient's underlying data.

## Add new year of data

* Housekeeping
    - Run `git pull origin main`
    - Run `uv sync`
* Check if new year of data is available on InfoHub School Directory data: [link](https://infohub.nyced.org/reports/admissions-and-enrollment/directory-data).
* Add the year to `year_list` in `src/nycps_ece_sites/utils/config_params.py`.
* Extract: `main(years=[YEAR], extract=True)`.
* Check address formatting in `notebooks/geocode_explore.py` (no API calls).
* Geocode: `main(years=[YEAR], geocode=True)`. Any addresses that fail are printed with the GeoClient error message.
* For each failure, add a correction to `src/nycps_ece_sites/pipeline/transform/address_corrections.py` (a new `replace_address_dict_{YEAR}`, added to `REPLACE_ADDRESS_DICTS`). Corrections from prior years often apply.
* Re-run with `main(years=[YEAR], regeocode=True)` until failures are resolved or confirmed permanent.
* Run tests: `uv run pytest`.

## Geo-coding

1. Sign into [NYC API Developer's Portal](https://api-portal.nyc.gov/)
2. Request API key by subscribing to the [GeoClient V2 API](https://api-portal.nyc.gov/api-details#api=geoclient-current-v2&operation=get-address-housenumber-housenumber-street-street)
3. Save in `.env` at the project root as `NYC_API = ''`

### Miscellaneous notes

The data on sites has columns that are extraneous for current purposes, but may be of interest for future research. For example the 2025 directory data contains:
* Data on 14 admissions priorities for all programs (currently in a wide format; see `[priority1_prog1, ..., priority14_prog1, ... priority14_prog7]` ). If doing research on admissions priorities, it would be valuable to reshape data to the program level
