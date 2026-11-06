"""Local one-shot rehearsal only. This module cannot evaluate real market data.

This is NOT the production holdout guard, a freeze certificate, or an access
control. A durable real evaluation needs reviewed permissions and audit storage.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path


def _synthetic_dir(directory):
    path = Path(directory).resolve()
    if not path.is_dir() or not path.name.startswith('synthetic_'):
        raise ValueError('A pre-existing synthetic_ directory is required')
    return path


def _create_once(path, payload):
    # A partially written marker still blocks a repeat; do not auto-remove it.
    fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())


def reserve_synthetic_run(directory):
    """Reserve one fake run on a local filesystem, with no market-data access."""
    path = _synthetic_dir(directory) / 'reservation.json'
    _create_once(path, {'synthetic_only': True, 'purpose': 'rehearsal_not_holdout',
                        'starting_cash_usd': 100000, 'initial_risk_stage': 0,
                        'reserved_utc': datetime.now(timezone.utc).isoformat()})
    return path


def complete_synthetic_run(directory):
    """Record completion once; an existing reservation is never reset."""
    base = _synthetic_dir(directory)
    with (base / 'reservation.json').open(encoding='utf-8') as f:
        data = json.load(f)
    if data.get('synthetic_only') is not True or data.get('purpose') != 'rehearsal_not_holdout':
        raise ValueError('Invalid synthetic reservation')
    path = base / 'completion.json'
    _create_once(path, {'synthetic_only': True, 'completed_utc': datetime.now(timezone.utc).isoformat()})
    return path
