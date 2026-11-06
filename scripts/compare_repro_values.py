"""Compare development CSV values; diagnostic only, not an independent signoff.

Byte-exact comparison in reproduce_m1.py remains the authoritative existing gate.
This conservative comparator requires identical row order and reports differences.
"""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

SKIP = {'manual_fill_checks.csv', 'lag1_signal_diagnostic.csv', 'ridge_break_even_replays.csv'}
DISCRETE = {'year', 'trial', 'risk_stage', 'final_risk_stage', 'shares', 'release_index',
            'max_depth', 'num_leaves', 'min_child_samples', 'best_iteration', 'n',
            'longest_underwater_sessions', 'n_eff_assumed'}
MONEY = {'nav', 'prior_close_nav', 'risk_peak', 'cash', 'sale_receivables',
         'distribution_receivables', 'position_value', 'cost', 'traded_notional',
         'amount', 'notional', 'total_cost', 'final_nav', 'final_dividend_receivables'}
METRICS = {'cagr', 'sharpe', 'mdd'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def equal_cell(column, left, right):
    if left == right:
        return True
    if column == 'weights':
        try:
            a, b = json.loads(left), json.loads(right)
            if not isinstance(a, dict) or not isinstance(b, dict) or a.keys() != b.keys():
                return False
            return all(equal_cell('weight', str(a[k]), str(b[k])) for k in a)
        except (ValueError, TypeError):
            return False
    x, y = number(left), number(right)
    if x is None or y is None:
        return False
    if not math.isfinite(x) or not math.isfinite(y):
        return False
    if column in DISCRETE or column.startswith('shares_') or column.endswith(('_months', '_rows')):
        return x == y
    tolerance = .01 if column in MONEY else (1e-6 if column in METRICS else 1e-8)
    return math.isclose(x, y, abs_tol=tolerance, rel_tol=0 if column in MONEY | METRICS else 1e-12)


def compare_file(ref, actual):
    result = {'reference_sha256': digest(ref), 'actual_sha256': None, 'byte_match': False,
              'value_match': False, 'first_difference': None}
    if not actual.is_file():
        result['first_difference'] = {'kind': 'missing_actual'}
        return result
    result['actual_sha256'] = digest(actual)
    result['byte_match'] = result['reference_sha256'] == result['actual_sha256']
    if result['byte_match']:
        result['value_match'] = True
        return result
    with ref.open(newline='', encoding='utf-8-sig') as a, actual.open(newline='', encoding='utf-8-sig') as b:
        left, right = csv.reader(a), csv.reader(b)
        h1, h2 = next(left, []), next(right, [])
        if h1 != h2 or len(set(h1)) != len(h1):
            result['first_difference'] = {'kind': 'header', 'reference': h1, 'actual': h2}
            return result
        for line, (x, y) in enumerate(itertools.zip_longest(left, right), start=2):
            if x is None or y is None:
                result['first_difference'] = {'kind': 'row_count', 'line': line}
                return result
            if len(x) != len(h1) or len(y) != len(h1):
                result['first_difference'] = {'kind': 'row_width', 'line': line}
                return result
            for column, v1, v2 in zip(h1, x, y):
                if not equal_cell(column, v1, v2):
                    result['first_difference'] = {'kind': 'value_or_order', 'line': line,
                                                  'column': column, 'reference': v1, 'actual': v2}
                    return result
    result['value_match'] = True
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('actual', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output already exists; use a new file')
    files = sorted(p for p in args.reference.rglob('*.csv') if p.name not in SKIP)
    if len(files) != 63:
        parser.error(f'Expected 63 reference CSVs, found {len(files)}')
    results = {str(p.relative_to(args.reference)): compare_file(p, args.actual / p.relative_to(args.reference)) for p in files}
    total, byte, values = len(results), sum(v['byte_match'] for v in results.values()), sum(v['value_match'] for v in results.values())
    report = {'status': 'DIAGNOSTIC_ONLY_NOT_SIGNOFF', 'policy': 'row-order exact; discrete exact; abs=1e-8 rel=1e-12; USD abs=0.01; CAGR/Sharpe/MDD abs=1e-6',
              'reference_count': total, 'byte_matches': byte, 'value_matches': values, 'files': results,
              'limits': ['No independent operator verification', 'Does not rehash raw input files or approve setup', 'No risk/pay-date/PIT/holdout gate certification']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(f'Diagnostic only: {byte}/{total} byte matches, {values}/{total} value matches. See {args.output}')
    raise SystemExit(0 if values == total else 1)


if __name__ == '__main__':
    main()
