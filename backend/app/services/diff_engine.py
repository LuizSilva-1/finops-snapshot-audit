from __future__ import annotations


def index_by_id(items: list[dict]) -> dict[str, dict]:
    return {str(i['resource_id']): i for i in items if i.get('resource_id')}


def compare_snapshots(previous: list[dict], current: list[dict]) -> dict:
    prev_idx = index_by_id(previous)
    curr_idx = index_by_id(current)

    new_ids = sorted([rid for rid in curr_idx if rid not in prev_idx])
    removed_ids = sorted([rid for rid in prev_idx if rid not in curr_idx])

    changed = []
    for rid in sorted([rid for rid in curr_idx if rid in prev_idx]):
        before = prev_idx[rid]
        after = curr_idx[rid]
        if before.get('fingerprint') != after.get('fingerprint'):
            changed.append({'resource_id': rid, 'before': before, 'after': after})

    return {
        'new_count': len(new_ids),
        'removed_count': len(removed_ids),
        'changed_count': len(changed),
        'new_items': [curr_idx[rid] for rid in new_ids],
        'removed_items': [prev_idx[rid] for rid in removed_ids],
        'changed_items': changed,
    }
