import json
from concurrent.futures import ThreadPoolExecutor
import pytest
from etfmom.synthetic_holdout_rehearsal import reserve_synthetic_run, complete_synthetic_run


def test_reservation_survives_interruption_and_rejects_repeat(tmp_path):
    root = tmp_path / 'synthetic_run'; root.mkdir()
    marker = reserve_synthetic_run(root)
    payload = json.loads(marker.read_text())
    assert payload['starting_cash_usd'] == 100000
    assert payload['initial_risk_stage'] == 0 and payload['synthetic_only'] is True
    with pytest.raises(FileExistsError): reserve_synthetic_run(root)
    assert not (root / 'completion.json').exists()
    complete_synthetic_run(root)
    with pytest.raises(FileExistsError): complete_synthetic_run(root)
    with pytest.raises(FileExistsError): reserve_synthetic_run(root)


def test_only_one_local_concurrent_reservation_wins(tmp_path):
    root = tmp_path / 'synthetic_race'; root.mkdir()
    def attempt(_):
        try: reserve_synthetic_run(root); return True
        except FileExistsError: return False
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(attempt, range(8)))
    assert sum(outcomes) == 1


def test_rehearsal_rejects_non_synthetic_directory(tmp_path):
    root = tmp_path / 'real_data'; root.mkdir()
    with pytest.raises(ValueError): reserve_synthetic_run(root)
    with pytest.raises(ValueError): complete_synthetic_run(tmp_path / 'synthetic_missing')
