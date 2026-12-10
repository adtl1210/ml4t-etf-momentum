"""Proposed one-shot evaluation runner; requires the existing team-freeze gate.

Do not execute on real evaluation data until the code and data contract are
reviewed and the freeze is recorded. This script writes an access record before
loading the holdout and never overwrites a prior access record or output.
"""
import argparse
import importlib.metadata
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments'/'final_20261202'))
from download_holdout_20 import load_freeze_record, check_frozen_code, check_protocol, check_development_inputs
from evaluation_data_review import load_verified_panel, sha
from signal_pipeline_review import prepare
from evaluation_account_review import simulate
from evaluation_metrics_review import summarize

CONFIRM='I authorize the single documented adaptive 2024-2025 evaluation'


def evaluate(panel, symbols):
    """Compute all precommitted accounts, without model/risk retuning."""
    inputs=prepare(panel,symbols=symbols)
    daily,decisions,market=inputs['daily'],inputs['decisions'],inputs['market']
    accounts={
      'LightGBM_risk_C':simulate(daily,decisions,market),
      'SPY_buyhold':simulate(daily,{d:{'SPY':1.} for d in decisions},market,benchmark='SPY_buyhold'),
      'EqualWeight20_monthly':simulate(daily,{d:{s:.05 for s in symbols} for d in decisions},market,benchmark='EqualWeight20_monthly')}
    dates=None;metrics={}
    for name,result in accounts.items():
        current=result['nav'].date.tolist()
        if dates is None:dates=current
        elif current!=dates:raise ValueError('account calendar mismatch')
        metrics[name]=summarize(result['nav'],result['trades'])
    return accounts,inputs['fits'],metrics


def main(argv=None):
    p=argparse.ArgumentParser()
    for arg in ('freeze-record','dev-raw-dir','dev-panel','selection-manifest','download-receipt','holdout-dir','access-record','output-dir'):
        p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--confirm',required=True)
    a=p.parse_args(argv)
    if a.confirm!=CONFIRM:raise ValueError('explicit one-shot authorization required')
    record=load_freeze_record(a.freeze_record)
    check_frozen_code(record)
    check_protocol(record)
    check_development_inputs(record,a.dev_raw_dir)
    download=json.loads(a.download_receipt.read_text())
    source_commit=record.get('source_download_freeze_commit',record['freeze_commit'])
    source_tag=record.get('source_download_freeze_tag',record['freeze_tag'])
    if download.get('freeze_commit')!=source_commit or download.get('freeze_tag')!=source_tag:
        raise ValueError('download receipt is for a different freeze')
    if record.get('source_download_receipt_sha256') and sha(a.download_receipt)!=record['source_download_receipt_sha256']:
        raise ValueError('download receipt hash differs from amendment freeze')
    amendment=None
    if record.get('split_amendment_path'):
        path=(ROOT/record['split_amendment_path']).resolve()
        if not path.is_relative_to(ROOT.resolve()) or not path.is_file() or sha(path)!=record.get('split_amendment_sha256'):
            raise ValueError('split amendment not bound to freeze')
        amendment=json.loads(path.read_text())
    if sha(a.selection_manifest)!=record['selected_manifest_sha256']:
        raise ValueError('selected manifest hash mismatch')
    manifest=json.loads(a.selection_manifest.read_text())
    if set(record['universe'])!=set(manifest['universe']):raise ValueError('freeze and snapshot universes differ')
    if record['development_raw_sha256']!=manifest['vendor_csv_sha256']:
        raise ValueError('freeze does not bind all selected development raw hashes')
    if a.access_record.exists() or a.output_dir.exists():raise FileExistsError('evaluation already reserved or output exists')
    a.access_record.parent.mkdir(parents=True,exist_ok=True)
    receipt={'status':'RESERVED_BEFORE_HOLDOUT_READ','created_utc':datetime.now(timezone.utc).isoformat(),
             'freeze_commit':record['freeze_commit'],'freeze_tag':record['freeze_tag'],
             'review_mode':record.get('review_mode','TEAM_M1_M3'),'approved_by':record['approved_by'],
             'independent_review_completed':record.get('independent_review_completed'),
             'freeze_record_sha256':sha(a.freeze_record),'manifest_sha256':sha(a.selection_manifest),
             'download_receipt_sha256':sha(a.download_receipt),'development_panel_sha256':sha(a.dev_panel),
             'classification':'ADAPTIVE_WALK_FORWARD_EXPLORATORY_AFTER_DATA_REVIEW_NOT_PRISTINE',
             'limits':['Yahoo historical values and universe not certified PIT',
                       'Uncertainty remains about other participants historical raw-data exposure',
                       'Single Mac run; earlier Windows LightGBM discrepancy unresolved',
                       'All distributions restricted from buying power',
                       'Share/price basis and dividend completeness not independently certified',
                       '2024 labels are used for the precommitted 2025 annual refit']}
    if record.get('review_mode')=='USER_AUTHORIZED_SOLE_OPERATOR':
        receipt['limits'].append('No independent M3 review; sole-user authorization recorded')
    with a.access_record.open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    try:
        panel=load_verified_panel(dev_panel=a.dev_panel,selection_manifest=a.selection_manifest,
                                  access_receipt=a.download_receipt,holdout_dir=a.holdout_dir,split_amendment=amendment)
        if amendment is not None:
            receipt['split_amendment_sha256']=record['split_amendment_sha256']
            receipt['share_basis']=panel.attrs['share_basis']
            receipt['vendor_split_events']=panel.attrs['observed_vendor_splits']
            receipt['limits'].extend(amendment['limitations'])
        accounts,fits,metrics=evaluate(panel,record['universe'])
        a.output_dir.mkdir(parents=True)
        for name,result in accounts.items():
            result['nav'].to_csv(a.output_dir/(name+'_nav.csv'),index=False,float_format='%.17g')
            result['trades'].to_csv(a.output_dir/(name+'_trades.csv'),index=False,float_format='%.17g')
            (a.output_dir/(name+'_events.json')).write_text(json.dumps(result['events'],default=str,indent=2)+'\n')
        files=sorted(a.output_dir.iterdir())
        receipt.update(status='COMPLETE',completed_utc=datetime.now(timezone.utc).isoformat(),
                       model_fits=fits,metrics=metrics,output_sha256={f.name:sha(f) for f in files},
                       environment={'python':sys.version.split()[0],'platform':platform.platform(),
                                    'lightgbm':importlib.metadata.version('lightgbm'),
                                    'pandas':importlib.metadata.version('pandas'),
                                    'numpy':importlib.metadata.version('numpy')})
    except Exception as exc:
        receipt.update(status='FAILED_DO_NOT_REPEAT_WITHOUT_REVIEW',error_type=type(exc).__name__,error=str(exc)[:500])
        a.access_record.write_text(json.dumps(receipt,indent=2)+'\n')
        raise
    a.access_record.write_text(json.dumps(receipt,indent=2)+'\n')
    (a.output_dir/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'status':receipt['status'],'metrics':metrics},indent=2))


if __name__=='__main__':main()
