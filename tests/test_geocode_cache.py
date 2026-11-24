# %%
import pandas as pd
import pytest

from nycps_ece_sites.pipeline.transform import geocode
from nycps_ece_sites.pipeline.transform.geocode import (
    find_failures,
    geocode_df,
    geocode_site_data,
)

BAD_HOUSE_NUMBER = '999'


@pytest.fixture
def fake_api(monkeypatch):
    """Replace the API call; addresses with house_number '999' fail. Records calls."""
    calls = []

    def fake_geocode_address(row, return_all=False, print_errors=False, session=None):
        calls.append(row['house_number'])
        ok = row['house_number'] != BAD_HOUSE_NUMBER
        result = {col: (1.0 if ok else None) for col in geocode.response_columns}
        result['message'] = None if ok else 'NOT FOUND'
        return pd.Series(result)

    monkeypatch.setattr(geocode, 'geocode_address', fake_geocode_address)
    return calls


@pytest.fixture
def address_df():
    return pd.DataFrame({
        'id': ['A', 'B', 'C'],
        'house_number': ['100', '200', BAD_HOUSE_NUMBER],
        'street_name': ['MAIN STREET'] * 3,
        'borough': ['queens'] * 3,
        'zip': ['11368'] * 3,
    })


def test_geocode_df_only_retries_uncached(fake_api, address_df, tmp_path):
    cache_path = tmp_path / 'cache.csv'

    geocode_df(address_df, cache_path=cache_path)
    assert sorted(fake_api) == ['100', '200', BAD_HOUSE_NUMBER]
    # failures are not cached
    assert len(pd.read_csv(cache_path)) == 2

    fake_api.clear()
    result = geocode_df(address_df, cache_path=cache_path)
    assert fake_api == [BAD_HOUSE_NUMBER]
    assert result['latitude'].notna().sum() == 2


def test_geocode_df_refresh_ignores_cache(fake_api, address_df, tmp_path):
    cache_path = tmp_path / 'cache.csv'
    geocode_df(address_df, cache_path=cache_path)

    fake_api.clear()
    geocode_df(address_df, cache_path=cache_path, refresh=True)
    assert sorted(fake_api) == ['100', '200', BAD_HOUSE_NUMBER]


def test_find_failures(fake_api, address_df, tmp_path):
    result = geocode_df(address_df, cache_path=tmp_path / 'cache.csv')
    failures = find_failures(result)
    assert list(failures['id']) == ['C']
    assert list(failures['message']) == ['NOT FOUND']


def test_geocode_df_mixed_cache_keeps_int_columns(monkeypatch, address_df, tmp_path):
    """Cached + new API rows should round-trip through csv as ints, like the API alone."""
    def fake_geocode_address(row, return_all=False, print_errors=False, session=None):
        result = {col: '0989802' for col in geocode.response_columns}
        result['latitude'] = '40.1'
        result['message'] = None
        return pd.Series(result)

    monkeypatch.setattr(geocode, 'geocode_address', fake_geocode_address)
    cache_path = tmp_path / 'cache.csv'
    geocode_df(address_df.iloc[:1], cache_path=cache_path)
    result = geocode_df(address_df, cache_path=cache_path)

    result.to_csv(tmp_path / 'geo.csv', index=False)
    assert pd.read_csv(tmp_path / 'geo.csv')['xCoordinate'].dtype == 'int64'


def test_geocode_site_data_saves_only_full_run(fake_api, raw_site_df, tmp_path, monkeypatch):
    year = 1900
    raw_site_df.to_excel(tmp_path / f'site_dir_{year}.xlsx', index=False)
    monkeypatch.setattr(geocode, 'RAW_DIR', tmp_path)
    monkeypatch.setattr(geocode, 'GEOCODE_DIR', tmp_path)
    save_path = tmp_path / f'site_dir_geo_{year}.csv'

    geocode_site_data(year, sample_size=2, cache_path=tmp_path / 'cache.csv')
    assert not save_path.exists()

    result = geocode_site_data(year, cache_path=tmp_path / 'cache.csv')
    assert save_path.exists()
    assert set(result['schooldbn']) == set(raw_site_df['schooldbn'])

# %%
