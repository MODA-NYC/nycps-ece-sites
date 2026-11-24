# %%
import argparse

from nycps_ece_sites.utils.config_params import year_list
from nycps_ece_sites.utils import config_paths
from nycps_ece_sites.pipeline.extract import get_site_data
from nycps_ece_sites.pipeline.transform.geocode import geocode_site_data, find_failures
from nycps_ece_sites.pipeline.transform.main import transform_site_data

from tabulate import tabulate

RAW_DIR = config_paths.RAW_DATA_DIR
GEOCODE_DIR = config_paths.GEOCODE_DIR

# %%
def main(
        years=None, extract=False, redownload=False,
        geocode=False, regeocode=False, refresh=False,
        max_workers=8, print_output=True
    ):
    """
    Run the pipeline: extract -> geocode -> transform.

    By default nothing expensive runs: only years that already have raw and
    geocoded files are transformed. Missing files are reported with the flag
    needed to create them.

    Parameters:
    - years: list of years (or a single year) to process; defaults to all years
    - extract: download raw site files that are missing
    - redownload: re-download raw site files even if they exist (implies extract)
    - geocode: geocode years with no geocoded csv
    - regeocode: re-build geocoded csvs even if they exist, using the address
      cache (implies geocode); use after editing address_corrections.py
    - refresh: re-build geocoded csvs ignoring the address cache, calling the
      API for every address (implies regeocode). Slow.
    - max_workers: number of parallel geocoding API calls
    - print_output: whether to print progress

    Returns:
    - list of years that were transformed
    """
    if (redownload or refresh) and years is None:
        raise ValueError('Pass `years` explicitly when using redownload or refresh.')
    if years is None:
        years = year_list
    if isinstance(years, int):
        years = [years]

    extract = extract or redownload
    regeocode = regeocode or refresh
    geocode = geocode or regeocode

    ready_years, skipped = [], {}
    for year in years:
        raw_path = RAW_DIR / f'site_dir_{year}.xlsx'
        geo_path = GEOCODE_DIR / f'site_dir_geo_{year}.csv'

        # 1. extract
        if redownload or not raw_path.exists():
            if not extract:
                skipped[year] = 'raw file missing; re-run with extract=True'
                continue
            if print_output:
                print(f'\nExtracting site data for {year}...')
            get_site_data(year_list=[year], print_output=print_output)

        # 2. geocode
        if regeocode or not geo_path.exists():
            if not geocode:
                skipped[year] = 'geocoded file missing; re-run with geocode=True'
                continue
            if print_output:
                print(f'\nGeocoding site data for {year}...')
            geo_df = geocode_site_data(
                year, refresh=refresh, max_workers=max_workers, print_output=print_output)
            failures_df = find_failures(geo_df)
            if print_output and len(failures_df) > 0:
                print(f'\nGeocoding failures for {year} (add corrections to address_corrections.py):')
                print(tabulate(failures_df, headers='keys', showindex=False))

        ready_years.append(year)

    # 3. transform
    if print_output:
        for year, reason in skipped.items():
            print(f'Skipping {year}: {reason}')
    if len(ready_years) > 0:
        if print_output:
            print(f'\nTransforming site data for {ready_years}...')
        transform_site_data(years=ready_years, print_output=print_output)

    return ready_years

# %%
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run the nycps-ece-sites pipeline.')
    parser.add_argument('--year', type=int, nargs='+', default=None, help='Year(s) to process; defaults to all years')
    parser.add_argument('--extract', action='store_true', help='Download raw site files that are missing')
    parser.add_argument('--redownload', action='store_true', help='Re-download raw site files even if they exist')
    parser.add_argument('--geocode', action='store_true', help='Geocode years with no geocoded csv')
    parser.add_argument('--regeocode', action='store_true', help='Re-build geocoded csvs using the address cache')
    parser.add_argument('--refresh', action='store_true', help='Re-build geocoded csvs ignoring the address cache (slow)')
    parser.add_argument('--max-workers', type=int, default=8, help='Number of parallel geocoding API calls')
    args = parser.parse_args()

    main(
        years=args.year, extract=args.extract, redownload=args.redownload,
        geocode=args.geocode, regeocode=args.regeocode, refresh=args.refresh,
        max_workers=args.max_workers)
# %%
