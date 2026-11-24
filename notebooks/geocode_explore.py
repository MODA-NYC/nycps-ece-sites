# %%
# Interactive geocoding workflow. Run cell-by-cell when adding a new year or
# debugging address corrections. The production entry point is
# geocode_site_data() in nycps_ece_sites.pipeline.transform.geocode.
import importlib

import pandas as pd
from tabulate import tabulate

from nycps_ece_sites.utils import config_paths
from nycps_ece_sites.pipeline.transform import address_corrections
from nycps_ece_sites.pipeline.transform.geocode import (
    _format_df,
    check_address_fmt,
    geocode_address,
    geocode_site_data,
    find_failures,
)

RAW_DIR = config_paths.RAW_DATA_DIR

year = 2026

# %% Check address formatting (no API calls)
df = pd.read_excel(RAW_DIR / f'site_dir_{year}.xlsx')
geo_df = _format_df(
    df, print_output=True,
    replace_address_dict=address_corrections.REPLACE_ADDRESS_DICTS.get(year, {}))
check_address_fmt(geo_df, rand_seed=2, sample_size=5)

# %% Quick check: geocode a small random sample (does not save)
sample_df = geocode_site_data(year, sample_size=5, print_output=True, print_errors=True)
print(tabulate(sample_df, headers='keys', showindex=False))

# %% Geocode the full year and save. Cached addresses skip the API.
# To fix a failure: add a correction to address_corrections.py, then re-run
# this cell. Only failed addresses are sent to the API.
importlib.reload(address_corrections)
geo_df = geocode_site_data(year, print_output=True)
failures_df = find_failures(geo_df)
print(tabulate(failures_df, headers='keys', showindex=False))

# %% Debug a single failure: full API response and the site url (for Google Maps)
check_row = failures_df.iloc[0]
response = geocode_address(check_row, return_all=True)
for key, value in response['address'].items():
    print(f'{key}: {value}')
print(df.loc[df['schooldbn'] == check_row['schooldbn'], ['schooldbn', 'address', 'url']])

# %%
