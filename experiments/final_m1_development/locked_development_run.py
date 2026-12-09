"""Fail-closed wrapper around the fixed v2 development-only account experiment.

This verifies a review lock; YAML is a contract, not a general-purpose parameter
engine. The wrapped simulator has its own 2024+ input guards. Not a holdout runner.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
INPUTS = ('panel', 'features', 'targets', 'summary', 'decision_receipt', 'model_receipt')
CODE = (
    'experiments/final_m1_development/locked_development_run.py',
    'experiments/final_m1_development/run_nested_development_v2.py',
    'experiments/final_m1_development/nested_account.py',
    'experiments/final_m1_development/cv_time_v2.py',
    'experiments/final_m1_development/time_metrics_v2.py',
    'experiments/final_m1_development/fit_development_models_v2.py',
    'experiments/final_risk_prototype/recovery_ramp.py',
    'experiments/final_risk_prototype/risk_calibration.py',
    'src/etfmom/labels.py',
)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(setup, lock, inputs, root=ROOT):
    config = yaml.safe_load(Path(setup).read_text())
    if config['holdout']['state'] != 'SEALED_NOT_APPROVED':
        raise ValueError('holdout state must remain sealed')
    if config['selection']['final_primary_strategy'] != 'LightGBM':
        raise ValueError('primary strategy must be selected LightGBM')
    if digest(setup) != lock['setup_sha256']:
        raise ValueError('setup does not match reviewed lock')
    if set(inputs) != set(INPUTS) or set(lock['inputs']) != set(INPUTS):
        raise ValueError('input roles do not match lock')
    for role, path in inputs.items():
        if digest(path) != lock['inputs'][role]:
            raise ValueError(f'input hash mismatch: {role}')
    if set(lock['code']) != set(CODE):
        raise ValueError('code roles do not match lock')
    for name, expected in lock['code'].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or digest(path) != expected:
            raise ValueError(f'code hash mismatch: {name}')
    return config


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--setup', required=True, type=Path)
    p.add_argument('--lock', required=True, type=Path)
    for name in INPUTS:
        p.add_argument('--' + name.replace('_', '-'), required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    if args.output.exists():
        raise FileExistsError('preserve prior results')
    lock = json.loads(args.lock.read_text())
    inputs = {name:getattr(args, name) for name in INPUTS}
    config = validate(args.setup, lock, inputs)
    args.output.mkdir(parents=True)
    (args.output / 'execution_plan.json').write_text(json.dumps({
        'classification':'EXPLORATORY_DEVELOPMENT_ONLY', 'holdout_used':False,
        'setup_sha256':digest(args.setup), 'lock_sha256':digest(args.lock),
        'selected_strategy':config['selection']['final_primary_strategy'],
        'warning':'lock verifies known files; it does not certify PIT or independent reproduction'
    }, indent=2)+'\n')
    result_dir = args.output / 'result'
    command = [sys.executable, str(ROOT/'experiments/final_m1_development/run_nested_development_v2.py')]
    for role, path in inputs.items():
        command += ['--'+role.replace('_','-'), str(path)]
    command += ['--strategy', config['selection']['final_primary_strategy'], '--output', str(result_dir)]
    run = subprocess.run(command, check=False, capture_output=True, text=True)
    (args.output/'stdout.log').write_text(run.stdout)
    (args.output/'stderr.log').write_text(run.stderr)
    (args.output/'exit_code.txt').write_text(str(run.returncode)+'\n')
    print(f'Development run exit code: {run.returncode}')
    if run.returncode:
        raise SystemExit(run.returncode)


if __name__ == '__main__':
    main()
