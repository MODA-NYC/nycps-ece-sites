# %%
from pathlib import Path

from nycps_ece_sites.utils.config_params import year_list
import pandas as pd

_TRANSFORMED_DIR = Path(__file__).parent.parent / 'data' / 'transformed'

YEARS = year_list

# %%

def load_sites(years):
    """
    Load transformed site data for one or more years.

    Parameters:
    - years: a single year (int) or a list of years

    Returns a DataFrame at (schooldbn, admission_process, program_code) grain.
    If multiple years are requested, returns a concatenated DataFrame.
    """
    if isinstance(years, int):
        years = [years]

    pieces = []
    for year in years:
        path = _TRANSFORMED_DIR / f'site_dir_{year}.parquet'
        df = pd.read_parquet(path)
        df['year'] = year
        pieces.append(df)

    return pd.concat(pieces, ignore_index=True)

# %%

if __name__ == '__main__':
    df = load_sites(2025)
    print(f'2025: {len(df):,} rows, {len(df.columns)} columns')

    df_multi = load_sites([2024, 2025, 2026])
    print(f'2024-2026: {len(df_multi):,} rows')
# %%
