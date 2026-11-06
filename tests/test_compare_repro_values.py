import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location('compare_repro_values', Path(__file__).resolve().parents[1] / 'scripts' / 'compare_repro_values.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_discrete_decisions_never_use_float_tolerance():
    assert module.equal_cell('shares', '100', '100.0')
    assert not module.equal_cell('shares', '100', '101')
    assert not module.equal_cell('risk_stage', '2', '3')
    assert not module.equal_cell('ticker', 'QQQ', 'TLT')


def test_tolerances_and_weights():
    assert module.equal_cell('prediction', '0.1', '0.100000001')
    assert not module.equal_cell('prediction', '0.1', '0.1001')
    assert module.equal_cell('nav', '100000.00', '100000.009')
    assert not module.equal_cell('nav', '100000.00', '100000.02')
    assert module.equal_cell('weights', '{"GLD":0.5,"QQQ":0.5}', '{"QQQ":0.5,"GLD":0.5}')
    assert not module.equal_cell('weights', '{"GLD":0.5,"QQQ":0.5}', '{"GLD":0.5,"TLT":0.5}')


def test_file_schema_rows_and_empty(tmp_path):
    ref, run = tmp_path / 'ref.csv', tmp_path / 'run.csv'
    ref.write_text('\n'); run.write_text('\n')
    assert module.compare_file(ref, run)['value_match']
    ref.write_text('date,shares\n2020-01-02,1\n')
    run.write_text('date,shares\n2020-01-02,2\n')
    assert module.compare_file(ref, run)['first_difference']['column'] == 'shares'
    run.write_text('date,shares\n2020-01-02,1\n2020-01-03,1\n')
    assert module.compare_file(ref, run)['first_difference']['kind'] == 'row_count'
    run.unlink()
    assert module.compare_file(ref, run)['first_difference']['kind'] == 'missing_actual'
