import numpy as np
import pandas as pd
from shapely.geometry import box

from src.parsing import map_imar, map_tapu, parse_date, parse_emsal, parse_number, validate_listings


def test_numbers():
    assert parse_number("1.250.000 TL") == 1_250_000
    assert parse_number("1.250") == 1250            # Turkish thousands
    assert parse_number("32.606", False) == 32.606  # coordinate
    assert parse_number("1,5") == 1.5
    assert np.isnan(parse_number("Belirtilmemiş"))
    assert parse_emsal("%30") == 0.30


def test_dates():
    assert parse_date("15 Ekim 2026") == pd.Timestamp("2026-10-15")
    assert parse_date("15.10.2026") == pd.Timestamp("2026-10-15")
    assert parse_date("2026-10-15") == pd.Timestamp("2026-10-15")


def test_categories():
    assert map_imar("Ticari + Konut") == "Ticari_Konut"
    assert map_imar("Bağ & Bahçe") == "Tarim"
    assert map_imar("KONUT") == "Konut"
    assert map_tapu("Hisseli Tapu") == "Hisseli"
    assert map_tapu("Müstakil Parsel") == "Mustakil"


def test_validation_errors():
    area = box(32.5, 41.1, 32.8, 41.3)
    df = pd.DataFrame({"ilan_tarihi": ["2026-10-01", "x"], "latitude": ["41.2", "41.2"],
                       "longitude": ["32.6", "32.6"], "imar_durumu": ["Konut", "Konut"],
                       "area_m2": ["500", "0"], "fiyat_tl": ["1.000.000", "5"]})
    clean, errors, _ = validate_listings(df, area)
    assert len(clean) == 1 and clean.unit_tl_m2.iloc[0] == 2000
    assert set(errors.column) == {"ilan_tarihi", "area_m2"}
