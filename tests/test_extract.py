# %%
import pandas as pd
import pytest

from nycps_ece_sites.pipeline import extract


@pytest.mark.parametrize('sheet_names', [['Sheet1'], ['Notes', 'Data Dictionary', 'Data']])
def test_get_site_data_reads_data_sheet(sheet_names, raw_site_df, tmp_path, monkeypatch):
    source_path = tmp_path / 'source.xlsx'
    with pd.ExcelWriter(source_path) as writer:
        for name in sheet_names:
            sheet_df = raw_site_df if name in ('Sheet1', 'Data') else pd.DataFrame({'Notes': ['x']})
            sheet_df.to_excel(writer, sheet_name=name, index=False)

    raw_dir = tmp_path / 'raw'
    raw_dir.mkdir()
    monkeypatch.setattr(extract, 'RAW_DIR', raw_dir)
    real_read_excel = pd.read_excel
    monkeypatch.setattr(extract.pd, 'read_excel', lambda url, **kwargs: real_read_excel(source_path, **kwargs))

    extract.get_site_data(year_list=[1900])

    saved = real_read_excel(raw_dir / 'site_dir_1900.xlsx')
    pd.testing.assert_frame_equal(saved, raw_site_df)

# %%
