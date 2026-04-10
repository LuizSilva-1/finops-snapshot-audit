from app.services.diff_engine import compare_snapshots


def test_compare_snapshots_detects_new_removed_and_changed():
    previous = [
        {"resource_id": "i-old", "fingerprint": "abc"},
        {"resource_id": "i-same", "fingerprint": "same"},
        {"resource_id": "i-change", "fingerprint": "before"},
    ]
    current = [
        {"resource_id": "i-same", "fingerprint": "same"},
        {"resource_id": "i-change", "fingerprint": "after"},
        {"resource_id": "i-new", "fingerprint": "xyz"},
    ]

    result = compare_snapshots(previous, current)

    assert result["new_count"] == 1
    assert result["removed_count"] == 1
    assert result["changed_count"] == 1
    assert result["new_items"][0]["resource_id"] == "i-new"
    assert result["removed_items"][0]["resource_id"] == "i-old"
    assert result["changed_items"][0]["resource_id"] == "i-change"
