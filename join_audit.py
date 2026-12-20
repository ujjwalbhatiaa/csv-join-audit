"""Audit CSV join cardinality without materializing the join or printing row data."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def load_keys(path, keys):
    counts = Counter()
    blanks = 0
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError(f'{path}: duplicate column names')
        missing = set(keys) - set(headers)
        if missing:
            raise ValueError(f'{path}: missing key columns: {", ".join(sorted(missing))}')
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f'{path}: incorrect field count near line {reader.line_num}')
            key = tuple(row[field] for field in keys)
            if any(v == '' for v in key):
                blanks += 1
            else:
                counts[key] += 1
    return counts, blanks


def audit(left, right, left_blank=0, right_blank=0):
    both = left.keys() & right.keys()
    left_only = sum(n for key, n in left.items() if key not in right) + left_blank
    right_only = sum(n for key, n in right.items() if key not in left) + right_blank
    inner = sum(left[key] * right[key] for key in both)
    return {
        'left_rows': sum(left.values()) + left_blank,
        'right_rows': sum(right.values()) + right_blank,
        'distinct_matched_keys': len(both),
        'left_unmatched_rows': left_only,
        'right_unmatched_rows': right_only,
        'left_blank_key_rows': left_blank,
        'right_blank_key_rows': right_blank,
        'left_duplicate_keys': sum(n > 1 for n in left.values()),
        'right_duplicate_keys': sum(n > 1 for n in right.values()),
        'many_to_many_keys': sum(left[key] > 1 and right[key] > 1 for key in both),
        'inner_join_rows': inner,
        'left_join_rows': inner + left_only,
        'full_join_rows': inner + left_only + right_only,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('left')
    p.add_argument('right')
    p.add_argument('--key', action='append', required=True, metavar='COLUMN',
                   help='repeat to build a composite key with matching headers')
    p.add_argument('--expect', choices=['one-to-one', 'many-to-one', 'one-to-many'],
                   help='exit 1 if either constrained side has duplicate nonblank keys')
    args = p.parse_args(argv)
    if len(set(args.key)) != len(args.key):
        p.error('key names must be unique')
    try:
        left, lb = load_keys(args.left, args.key)
        right, rb = load_keys(args.right, args.key)
    except (ValueError, OSError, csv.Error) as exc:
        p.error(str(exc))
    output = audit(left, right, lb, rb)
    violated = bool(
        (args.expect in {'one-to-one', 'one-to-many'} and output['left_duplicate_keys'])
        or (args.expect in {'one-to-one', 'many-to-one'} and output['right_duplicate_keys'])
    )
    print(json.dumps({**output, 'expected_cardinality': args.expect,
                      'cardinality_violation': violated}, indent=2))
    return int(violated)


if __name__ == '__main__':
    raise SystemExit(main())
