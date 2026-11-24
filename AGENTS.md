# Claude Code Guidance: nycps-ece-sites

## Project overview

This repository generates and processes data on NYCPS Early Childhood Education (ECE) sites. It pulls site directory data from InfoHub, geocodes addresses via the NYC GeoClient API, and produces clean datasets for downstream use in a separate, private demand-forecasting repository.

The forecasting repo will install this package as a git dependency (`uv add git+https://github.com/MODA-NYC/nycps-ece-sites.git`), so everything here must work as a proper installable Python package.

## How to work with me

- **Go slowly. One step at a time.** Do not combine multiple changes into a single step.
- **Always check with me before proceeding.** Propose what you plan to do, wait for my approval, then do it. No exceptions.
- **Parsimony is key.** Write the minimum code needed. Do not add features, utilities, or abstractions I haven't asked for.
- **Do not refactor existing code unless I ask you to.** If you see something you'd like to clean up, mention it and wait for my go-ahead.
- **When you're unsure about a design choice, ask.** Don't guess.

## Repository structure

```
nycps-ece-sites/
├── pyproject.toml              # Package config (uv + uv_build)
├── uv.lock
├── .python-version             # Python 3.11+
├── .env                        # NYC GeoClient API key (gitignored)
├── README.md
├── data/
│   ├── raw/                    # Site directory xlsx files (2019-2026; gitignored)
│   └── geocode/
│       ├── site_dir_geo_{year}.csv  # Geocoded CSVs (2019-2026)
│       ├── address_cache.csv        # Cache of successful GeoClient responses, keyed on address
│       └── archive/                 # Original hand-built geocoded CSVs (2019-2025); not used by the pipeline
├── notebooks/
│   ├── explore.py              # Interactive exploration of raw data
│   └── geocode_explore.py      # Interactive geocoding workflow (new year / debugging corrections)
├── src/nycps_ece_sites/
│   ├── __init__.py             # Exports main() and load_sites()
│   ├── main.py                 # Pipeline entry point: extract -> geocode -> transform, with flags
│   ├── data/transformed/       # Transformed parquet files (2019-2026); bundled with the package
│   ├── pipeline/
│   │   ├── extract.py          # Downloads site directory xlsx from InfoHub
│   │   ├── load.py             # load_sites(years): returns transformed DataFrame for one or more years
│   │   └── transform/
│   │       ├── main.py         # Coordinates merge_geo + reshape; writes to src/.../data/transformed/
│   │       ├── address_corrections.py  # Year-specific address correction dicts (REPLACE_ADDRESS_DICTS)
│   │       ├── geocode.py      # Address formatting + cached, parallel NYC GeoClient geocoding
│   │       ├── merge_geo.py    # Merges geocoded CSVs onto raw site data on schooldbn
│   │       └── program_code_reshape.py  # Reshapes wide program codes to long format
│   └── utils/
│       ├── config_params.py    # Project parameters; sets `year_list`
│       └── config_paths.py     # Project root detection + path constants (RAW_DATA_DIR, GEOCODE_DIR, TRANSFORMED_DIR)
└── tests/
    ├── conftest.py              # Fixtures: raw_site_df, formatted_geo_df
    ├── test_extract.py          # Extract reads the correct sheet
    ├── test_geocode_cache.py    # Cache hits/misses/refresh, find_failures, geocode_site_data (API mocked)
    ├── test_geocode_format.py   # Geocode formatting function tests
    └── test_main.py             # Pipeline flags (extract/geocode/transform mocked)
```

## Data overview

**Raw site directories** (`data/raw/site_dir_{year}.xlsx`): One file per year (2019-2026). Each row is a site × admission_process combination. Key identifiers: `schooldbn` (site ID), `admission_process` (3K, PK, or K). 167 columns in recent years, 122 columns are stable across all years. Contains address, program-level admissions info (seats, apps, priorities for up to 7 programs), and site metadata. Starting in 2026, the InfoHub workbook has `Notes` and `Data Dictionary` sheets before the `Data` sheet; `extract.py` reads the `Data` sheet when present.

**Geocoded data** (`data/geocode/site_dir_geo_{year}.csv`): Produced by `geocode_site_data(year)`. Columns: `schooldbn`, `address`, `borough`, `zip`, `house_number`, `street_name`, `latitude`, `longitude`, `xCoordinate`, `yCoordinate`, `communityDistrict`, `communitySchoolDistrict`, `message`. `address` and the address parts reflect any corrections applied. `message` holds the GeoClient error for addresses that failed (blank otherwise). One row per `schooldbn` (deduplicated from the raw data, which has multiple rows per schooldbn due to admission_process). `merge_geo.py` only reads the columns in its `GEO_COLS` list.

**Address cache** (`data/geocode/address_cache.csv`): Successful GeoClient responses keyed on (`house_number`, `street_name`, `borough`, `zip`) after corrections and formatting. Failures are never cached, so re-running only re-queries failed addresses. Shared across years.

**Transformed data** (`src/nycps_ece_sites/data/transformed/site_dir_{year}.parquet`): Produced by `transform/main.py`. Bundled with the package so the forecasting repo can access it after `uv add git+...`. One row per `(schooldbn, admission_process, program_code)`. Contains all non-prog site columns (including geo) merged back in after reshape. Column counts by year: 2019 (56), 2020 (56), 2021 (55), 2022 (47), 2023–2026 (51); `load_sites` adds a `year` column. Column order is deterministic. `communityDistrict` is int64 in years with complete geocoding and float64 in years with any GeoClient failures (2021).

**Key facts:**
- Geocoding is complete for all years (2019-2026) except one permanent failure: `25H531` in 2021 ("ADDRESS NUMBER OUT OF RANGE")
- Geocoded sites per year: 2019 (1,856), 2020 (1,865), 2021 (3,014), 2022 (1,968), 2023 (3,769), 2024 (3,208), 2025 (3,630), 2026 (3,927)
- 2019-2025 were re-geocoded through the current pipeline in Nov 2026. Versus the archived CSVs: ~13 sites moved by ≤42 m (GeoClient data updates; no community district changes), and 8 previously failing 2022 sites now geocode because their corrections are applied
- The data is unique at the (`schooldbn`, `admission_process`) level
- Each `schooldbn` has exactly one address (verified)
- Column counts vary by year: 2019 (176), 2020 (183), 2021 (177), 2022 (129), 2023–2026 (167)
- Raw row counts: 2019 (3,057), 2020 (3,133), 2021 (4,799), 2022 (3,967), 2023 (5,911), 2024 (5,335), 2025 (5,781), 2026 (6,115)
- `admission_process` values are always: 3K, PK, K

## Running the pipeline

`main()` (in `src/nycps_ece_sites/main.py`) runs extract -> geocode -> transform for each year. By default nothing expensive runs: only years that already have both a raw file and a geocoded CSV are transformed, and missing files are reported with the flag needed to create them.

| Argument | CLI flag | Effect |
|---|---|---|
| `years` | `--year 2025 2026` | Years to process (int or list); defaults to all of `year_list` |
| `extract` | `--extract` | Download raw files that are missing |
| `redownload` | `--redownload` | Re-download raw files even if they exist (implies `extract`; requires `years`) |
| `geocode` | `--geocode` | Geocode years with no geocoded CSV |
| `regeocode` | `--regeocode` | Rebuild geocoded CSVs even if they exist, using the cache (implies `geocode`). Use after editing `address_corrections.py`; only uncached addresses hit the API |
| `refresh` | `--refresh` | Rebuild geocoded CSVs ignoring the cache; every address hits the API (implies `regeocode`; requires `years`). New results overwrite the cache |
| `max_workers` | `--max-workers` | Parallel GeoClient calls (default 8) |

Every CLI flag maps to a function argument of the same name, so the pipeline can be run interactively, e.g. `main(years=[2026], geocode=True)`. The same holds for `geocode.py` (`geocode_site_data(year, refresh=..., max_workers=..., sample_size=...)` / `--year`, `--refresh`, `--max-workers`, `--sample-size`). `sample_size` geocodes a random sample and does not save.

**When to refresh the cache:** `regeocode` is the normal choice (cheap; reuses cached results). Use `refresh` only to pick up changes in GeoClient's underlying data. Deleting `address_cache.csv` has the same effect as `refresh` for all years.

### Adding a new year

1. Add the year to `year_list` in `utils/config_params.py`.
2. Extract: `main(years=[YEAR], extract=True)`.
3. Check address formatting with `notebooks/geocode_explore.py` (no API calls). Unrecognized boroughs are printed by `_01_replace_borough`.
4. Geocode: `main(years=[YEAR], geocode=True)`. Failures (with the GeoClient message) are printed via `find_failures`.
5. For each failure, add a correction to `address_corrections.py` (start a `replace_address_dict_{YEAR}` and add it to `REPLACE_ADDRESS_DICTS`). Corrections from prior years often apply. Use this format so results can be checked in Google Maps:
    ```
        # url
        'SCHOOLDBN': {
            'INCORRECT ADDRESS':
            'ASSUMED CORRECT ADDRESS'
        },
    ```
6. Re-run with `main(years=[YEAR], regeocode=True)` until failures are resolved or confirmed permanent.

## Current state and remaining work

### 1. Geocode all years — COMPLETE

All years 2019-2026 are geocoded through the cached pipeline. The NYC GeoClient API key must be in `.env` as `NYC_API`.

### 2. Transform steps — PARTIALLY COMPLETE

- **Merge geo** (`merge_geo.py`) — COMPLETE: joins geocoded CSVs onto raw site data on `schooldbn`
- **Reshape program codes** (`program_code_reshape.py`) — COMPLETE: reshapes wide `_progN` columns to long format; one row per `(schooldbn, admission_process, program_code)`
- **Coordinate transform** (`transform/main.py`) — COMPLETE: runs merge → reshape → saves to `data/transformed/`; called from `src/nycps_ece_sites/main.py`
- **Filter/select** — DEFERRED: reduce columns to only those needed for forecasting. Column list not yet specified.

### 3. Testing (`tests/`)

Use `pytest` (`uv run pytest`). Keep tests simple and focused. Test data should use small fixtures (hand-built DataFrames with a few rows), not the full dataset. Tests should not call the GeoClient API or InfoHub; mock them with `monkeypatch` and write to `tmp_path`.

Fixtures live in `tests/conftest.py`: `raw_site_df` (mimics raw xlsx input) and `formatted_geo_df` (mimics output of `_00_set_up_geocode_df`, used as input for `_01`/`_02`). Note: `borough_list` is defined inside `_01_replace_borough`, not at module level — borough tests assert on known expected values rather than importing the list.

Note: `nycps_ece_sites.main` (the module) is shadowed by the re-exported `main()` function in `__init__.py`; tests load the module with `importlib.import_module('nycps_ece_sites.main')`.

#### Remaining tests to write

**From `notebooks/explore.py` — data integrity (these apply to raw data per year):**
- Data is unique at (`schooldbn`, `admission_process`)
- Each `schooldbn` has exactly one `address`
- All `code_prog*` column values either start with the `schooldbn` value or are NA

**Other:**
- **Schema stability**: Key columns (`schooldbn`, `admission_process`, `address`, `district`, `name`) are present in all years
- **Geocode output schema**: CSVs in `data/geocode/` have the expected 13 columns
- **Load interface**: `load_sites(year)` returns the expected schema for each year; output is ready for joining on `schooldbn`

### 4. Load interface — COMPLETE

`load_sites(years)` in `pipeline/load.py` accepts a single year (int) or list of years and returns a concatenated DataFrame. Exported from `__init__.py` so the forecasting repo can call `from nycps_ece_sites import load_sites`. Reads from `src/nycps_ece_sites/data/transformed/` via a `__file__`-relative path, so it works both locally and when installed as a git dependency.

## Technical notes

- Package manager: `uv`
- Build backend: `uv_build`
- Python: 3.11+
- `geocode.py` contains only functions and a thin CLI. Interactive geocoding cells (formatting checks, sample runs, debugging a single failed address) live in `notebooks/geocode_explore.py`.
- Address correction dicts in `address_corrections.py` are year-specific and maintained by hand — don't try to automate or restructure these unless asked. `geocode_site_data` looks them up at call time, so `importlib.reload(address_corrections)` picks up edits in an interactive session.
- `config_paths.py` finds the project root by walking up to `pyproject.toml` — all path references go through this module. Path constants: `RAW_DATA_DIR`, `GEOCODE_DIR`, `TRANSFORMED_DIR`
- The `nycps-ece-sites` console script (in `pyproject.toml`) calls `main()` with no arguments, so it only transforms years that are ready. Use `python src/nycps_ece_sites/main.py --...` or call `main(...)` to pass flags.

## Coding conventions

- Follow existing patterns in the codebase (function signatures, naming, docstring style)
- Use `pandas` for data manipulation
- Use `pathlib.Path` for file paths (via `config_paths`)
- Print progress with `print_output` flags, matching the existing style
- Any CLI argument must map to a function argument of the same name, so code can be run interactively
- Keep `if __name__ == '__main__'` blocks for interactive use where they exist