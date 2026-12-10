"""Read only pre-2024 candidate metadata; never accepts evaluation price files.

This deliberately cannot authorize, unlock or run the holdout. A valid candidate
is necessary but not sufficient. Manual review must independently substantiate
the unresolved items listed in the report.
"""
import argparse
import hashlib
import json
from pathlib import Path
import yaml


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inspect(setup_path, lock_path, source_path, candidate_dir):
    setup_path,lock_path,source_path,candidate_dir=map(Path,(setup_path,lock_path,source_path,candidate_dir))
    setup=yaml.safe_load(setup_path.read_text())
    lock=json.loads(lock_path.read_text())
    plan=json.loads((candidate_dir/'plan.json').read_text())
    receipt=json.loads((candidate_dir/'receipt.json').read_text())
    if setup['selection']['final_primary_strategy']!='LightGBM' or setup['holdout']['state']!='SEALED_NOT_APPROVED':
        raise ValueError('expected selected LightGBM and sealed holdout')
    if sha(setup_path)!=lock['setup_sha256'] or sha(setup_path)!=plan['setup_sha256'] or sha(lock_path)!=plan['lock_sha256']:
        raise ValueError('setup or development lock changed')
    if sha(source_path)!=plan['script_sha256']:
        raise ValueError('candidate source changed')
    if plan['holdout_used'] is not False or receipt['holdout_used'] is not False:
        raise ValueError('candidate is not development-only')
    if receipt['decision_date']!='2023-12-29' or receipt['training_last_label_end']>=receipt['decision_date'] or receipt['risk_return_months']!=24:
        raise ValueError('candidate timing mismatch')
    expected={'plan.json','candidate_signal_20231229.csv','lightgbm_candidate.txt'}
    if set(receipt['outputs'])!=expected:
        raise ValueError('candidate output set mismatch')
    for name, h in receipt['outputs'].items():
        if sha(candidate_dir/name)!=h:
            raise ValueError('candidate artifact hash mismatch: '+name)
    return {'classification':'METADATA_REVIEW_ONLY','candidate_checks':'PASS',
            'candidate_receipt_sha256':sha(candidate_dir/'receipt.json'),
            'selected_model':'LightGBM','holdout_status':'SEALED_NOT_READY',
            'open_authorized':False,'market_data_read':False,
            'unresolved':['no reviewed holdout-capable account runner',
                          '2024–2025 source and corporate actions not verified',
                          'settlement and exchange calendars not verified on actual evaluation inputs',
                          'full point-in-time data vintage and historical universe not certified',
                          'exposure status for others and raw data not fully reconstructed',
                          'final protocol and artifacts not frozen',
                          'LightGBM cross-platform discrepancy unresolved'],
            'warning':'Candidate hashes and this metadata check do not certify source truth or authorize a holdout run.'}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--setup',required=True,type=Path)
    p.add_argument('--lock',required=True,type=Path)
    p.add_argument('--source',required=True,type=Path)
    p.add_argument('--candidate-dir',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError('preserve prior evidence')
    result=inspect(a.setup,a.lock,a.source,a.candidate_dir)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
