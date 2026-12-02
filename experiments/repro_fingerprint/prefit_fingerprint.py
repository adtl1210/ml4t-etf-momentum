"""Development-only in-memory pre-fit fingerprints; standalone, not wired to engine."""
from __future__ import annotations

import hashlib
import json
from datetime import date
import numpy as np

CUTOFF = date(2024, 1, 1)


def _date(value: str) -> date:
    try:
        d = date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError('date must be YYYY-MM-DD') from exc
    if d.isoformat() != value:
        raise ValueError('date must be YYYY-MM-DD')
    return d


def fingerprint(X, y, *, feature_names, rows):
    """Hash ordered pre-fit float arrays and metadata without writing their values.

    rows is [(decision_iso, symbol, label_end_iso), ...] in actual model input order.
    Rejects holdout dates and nonfinite inputs. It cannot prove all source provenance,
    correctness of fold membership, model usage, or absence of exposure elsewhere.
    """
    X, y = np.asarray(X), np.asarray(y)
    if X.ndim != 2 or y.ndim != 1 or X.shape[0] != y.shape[0] or X.shape[0] == 0:
        raise ValueError('expected nonempty X[n,p] and y[n]')
    if len(rows) != X.shape[0] or len(feature_names) != X.shape[1]:
        raise ValueError('row and feature metadata must match array shapes')
    if any(not isinstance(col, str) or not col for col in feature_names) or len(set(feature_names)) != len(feature_names):
        raise ValueError('feature names must be unique and nonempty')
    clean_rows = []
    for row in rows:
        if len(row) != 3:
            raise ValueError('each row needs decision, symbol, and label end')
        decision, symbol, label_end = row
        if not isinstance(symbol, str) or not symbol:
            raise ValueError('symbol required')
        d, end = _date(decision), _date(label_end)
        if d >= CUTOFF or end >= CUTOFF or end < d:
            raise ValueError('reject holdout dates or invalid label interval')
        clean_rows.append([decision, symbol, label_end])
    if len({tuple(row) for row in clean_rows}) != len(clean_rows):
        raise ValueError('duplicate row keys')

    def describe(array):
        if array.dtype.kind != 'f' or array.dtype.itemsize not in (4, 8):
            raise ValueError('only float32/float64 arrays supported')
        if not np.isfinite(array).all():
            raise ValueError('nonfinite values rejected')
        dtype = array.dtype.newbyteorder('<')
        canonical = np.ascontiguousarray(array, dtype=dtype)
        return {'shape': list(array.shape), 'original_dtype': str(array.dtype),
                'canonical_dtype': dtype.str, 'layout': 'C',
                'sha256': hashlib.sha256(canonical.tobytes(order='C')).hexdigest()}

    meta = {'version': 1, 'feature_names': list(feature_names), 'ordered_rows': clean_rows}
    metadata_bytes = json.dumps(meta, ensure_ascii=True, separators=(',', ':')).encode('ascii')
    return {'X': describe(X), 'y': describe(y),
            'metadata_sha256': hashlib.sha256(metadata_bytes).hexdigest(),
            'n_rows': X.shape[0], 'n_features': X.shape[1],
            'limit': 'Fingerprint only; provenance and fold validity require separate checks.'}
