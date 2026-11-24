# %%
import importlib

import pytest

# `nycps_ece_sites.main` is shadowed by the re-exported main() function in
# __init__.py, so load the module explicitly
pipeline = importlib.import_module('nycps_ece_sites.main')


@pytest.fixture
def fake_pipeline(monkeypatch, tmp_path):
    """
    Point RAW_DIR/GEOCODE_DIR at tmp_path and replace extract/geocode/transform
    with fakes that record calls and create the expected files.
    """
    raw_dir = tmp_path / 'raw'
    geo_dir = tmp_path / 'geocode'
    raw_dir.mkdir()
    geo_dir.mkdir()
    monkeypatch.setattr(pipeline, 'RAW_DIR', raw_dir)
    monkeypatch.setattr(pipeline, 'GEOCODE_DIR', geo_dir)

    calls = {'extract': [], 'geocode': [], 'refresh': [], 'transform': []}

    def fake_get_site_data(year_list, print_output=False):
        for year in year_list:
            calls['extract'].append(year)
            (raw_dir / f'site_dir_{year}.xlsx').touch()

    def fake_geocode_site_data(year, refresh=False, max_workers=8, print_output=False):
        import pandas as pd
        calls['geocode'].append(year)
        calls['refresh'].append(refresh)
        (geo_dir / f'site_dir_geo_{year}.csv').touch()
        return pd.DataFrame({'latitude': [1.0]})

    def fake_transform_site_data(years, print_output=False):
        calls['transform'].extend(years)

    monkeypatch.setattr(pipeline, 'get_site_data', fake_get_site_data)
    monkeypatch.setattr(pipeline, 'geocode_site_data', fake_geocode_site_data)
    monkeypatch.setattr(pipeline, 'transform_site_data', fake_transform_site_data)

    def make_files(year, raw=True, geo=True):
        if raw:
            (raw_dir / f'site_dir_{year}.xlsx').touch()
        if geo:
            (geo_dir / f'site_dir_geo_{year}.csv').touch()

    return calls, make_files


def test_missing_files_skipped_without_flags(fake_pipeline):
    calls, make_files = fake_pipeline
    make_files(2024)
    make_files(2025, geo=False)

    ready = pipeline.main(years=[2024, 2025, 2026], print_output=False)

    assert ready == [2024]
    assert calls['extract'] == [] and calls['geocode'] == []
    assert calls['transform'] == [2024]


def test_flags_fill_only_missing(fake_pipeline):
    calls, make_files = fake_pipeline
    make_files(2024)
    make_files(2025, geo=False)

    ready = pipeline.main(years=[2024, 2025, 2026], extract=True, geocode=True, print_output=False)

    assert ready == [2024, 2025, 2026]
    assert calls['extract'] == [2026]
    assert calls['geocode'] == [2025, 2026]


def test_redo_flags_rerun_existing(fake_pipeline):
    calls, make_files = fake_pipeline
    make_files(2025)

    pipeline.main(years=[2025], redownload=True, print_output=False)
    assert calls['extract'] == [2025] and calls['geocode'] == []

    pipeline.main(years=[2025], regeocode=True, print_output=False)
    assert calls['geocode'] == [2025] and calls['refresh'] == [False]

    pipeline.main(years=[2025], refresh=True, print_output=False)
    assert calls['geocode'] == [2025, 2025] and calls['refresh'] == [False, True]


@pytest.mark.parametrize('flag', ['redownload', 'refresh'])
def test_expensive_flags_require_years(fake_pipeline, flag):
    with pytest.raises(ValueError):
        pipeline.main(**{flag: True}, print_output=False)

# %%
