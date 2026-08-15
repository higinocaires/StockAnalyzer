from sectors import canonical_sector


def test_gics_and_yahoo_aliases_collapse():
    assert canonical_sector("Information Technology") == "Information Technology"
    assert canonical_sector("Technology") == "Information Technology"
    assert canonical_sector("Health Care") == "Health Care"
    assert canonical_sector("Healthcare") == "Health Care"


def test_blank_sector_is_unknown():
    assert canonical_sector(None) == "Unknown"
    assert canonical_sector("") == "Unknown"
