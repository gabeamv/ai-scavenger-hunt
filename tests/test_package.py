def test_package_import():
    # The installed package is importable by its expected name.
    import scavenger_hunt
    assert scavenger_hunt.__name__ == "scavenger_hunt"
