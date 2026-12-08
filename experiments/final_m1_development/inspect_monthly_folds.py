"""Development-only labels/folds audit; no models or strategy evaluation.

The candidate inputs are exploratory and remain subject to M2 acceptance. Uses
existing monthly open-to-open labels, never the archived 21-session target.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from etfmom.labels import compute_labels
from etfmom.cv import split_fold, summarize_fold


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(panel_path, features_path, output):
    if output.exists():
        raise FileExistsError(f'Refusing to overwrite {output}')
    panel = pd.read_parquet(panel_path)
    features = pd.read_parquet(features_path)
    for name, frame in [('panel', panel), ('features', features)]:
        if frame.empty or frame.date.isna().any() or frame.date.max() >= pd.Timestamp('2024-01-01'):
            raise ValueError(f'{name} empty, invalid dates, or holdout detected')
        if frame.duplicated(['date', 'symbol']).any():
            raise ValueError(f'{name} has duplicate dates/symbols')
    if not panel.cash_rate.eq(0).all():
        raise ValueError('cash0 is required; rates and IRX must not be used')
    if len(panel.symbol.unique()) != 20 or set(panel.symbol) != set(features.symbol):
        raise ValueError('expected matching 20-ETF candidate universe')
    labels = compute_labels(panel)
    dataset = labels.merge(features, on=['date', 'symbol'], how='left', validate='one_to_one', indicator=True)
    if not dataset._merge.eq('both').all():
        raise ValueError('missing monthly feature row')
    dataset = dataset.drop(columns='_merge')
    feature_cols = [x for x in features.columns if x not in ('date', 'symbol')]
    if len(feature_cols) != 20:
        raise ValueError('expected exactly 20 diagnostic features')
    rows = []
    for year in range(2013, 2024):
        parts = split_fold(dataset, year)
        rows.append(summarize_fold(parts, year))
        for earlier, later in [('inner_train', 'inner_validation'), ('final_fit', 'calibration'), ('calibration', 'outer')]:
            if parts[earlier].label_end.max() >= parts[later].date.min():
                raise AssertionError('label endpoint overlaps next partition')
    output.mkdir(parents=True)
    folds = output / 'folds.csv'
    pd.DataFrame(rows).to_csv(folds, index=False)
    receipt = {'classification': 'DIAGNOSTIC_ONLY_NOT_FINAL', 'models_trained': False,
               'holdout_used': False, 'cash_rate': 0, 'label': 'decision close -> next open to following decision next open; gross distributions, no cash rate',
               'input_sha256': {panel_path.name: digest(panel_path), features_path.name: digest(features_path)},
               'candidate_symbols': sorted(panel.symbol.unique().tolist()), 'labels_rows': len(labels),
               'features_count': len(feature_cols), 'dataset_rows': len(dataset),
               'rows_with_all_features_finite': int(np.isfinite(dataset[feature_cols].to_numpy(dtype=float)).all(axis=1).sum()),
               'last_label_end': str(labels.label_end.max().date()), 'folds_sha256': digest(folds),
               'limitations': ['Inputs not certified PIT or accepted by M2', 'Retrospective survivor universe',
                   'Labels include gross ex-date distributions and are not proof of account buying-power treatment',
                   'Feature eligibility and fold-local preprocessing need review', 'No strategy/model/holdout result']}
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--panel', type=Path, required=True)
    p.add_argument('--features', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    print(json.dumps(inspect(args.panel, args.features, args.output), indent=2))

if __name__ == '__main__':
    main()
