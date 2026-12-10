"""Verify the selected 2006–2023 M1 snapshot and rebuild it without network.

This checks integrity against a recorded manifest, not vendor truth, a PIT
universe, independent reproduction, or approval to open the holdout.
"""
import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import build_diagnostic as diag

ROOT=Path(__file__).resolve().parents[2]


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_inputs(snapshot, manifest, builder, qqq_source):
    snapshot=Path(snapshot)
    if manifest['classification']!='USER_SELECTED_M1_DEVELOPMENT_SNAPSHOT_NOT_FROZEN' or manifest['holdout_used'] is not False:
        raise ValueError('unexpected snapshot classification')
    universe=manifest['universe']
    if len(universe)!=20 or len(set(universe))!=20:
        raise ValueError('expected 20 unique symbols')
    if sha(builder)!=manifest['builder_sha256'] or sha(qqq_source)!=manifest['qqq_source_sha256']:
        raise ValueError('builder or QQQ evidence hash mismatch')
    expected_names={f'{s}_2006_2023.csv' for s in universe}
    if set(manifest['vendor_csv_sha256'])!=expected_names:
        raise ValueError('manifest does not have exact 20 source files')
    if set(manifest['data_file_sha256'])!={'panel_corrected.parquet','features_monthly_corrected.parquet'}:
        raise ValueError('manifest lacks required derived files')
    if set(manifest['metadata_sha256'])!={'access_audit.json','correction_receipt.json'}:
        raise ValueError('manifest lacks required source receipts')
    checks=[]
    groups=[('source',snapshot/'raw_development',manifest['vendor_csv_sha256']),
            ('derived',snapshot,manifest['data_file_sha256']),('metadata',snapshot,manifest['metadata_sha256'])]
    for category, directory, entries in groups:
        for name,expected in sorted(entries.items()):
            if Path(name).name!=name or sha(directory/name)!=expected:
                raise ValueError(f'{category} hash mismatch: {name}')
            checks.append({'category':category,'file':name,'sha256':expected})
    return checks


def verify_rebuild(snapshot, manifest):
    snapshot=Path(snapshot)
    diag.BASE=snapshot;diag.RAW=snapshot/'raw_development';diag.SYMBOLS=manifest['universe']
    panel=diag.make_panel()
    features=diag.compute(panel)
    month_end=features.groupby(features.date.dt.to_period('M'))['date'].transform('max').eq(features.date)
    monthly=features.loc[month_end].copy()
    old_panel=pd.read_parquet(snapshot/'panel_corrected.parquet')
    old_features=pd.read_parquet(snapshot/'features_monthly_corrected.parquet')
    for frame in (panel,monthly,old_panel,old_features):
        if frame.empty or frame.date.isna().any() or frame.date.max()>=pd.Timestamp('2024-01-01'):
            raise ValueError('holdout or invalid dates refused')
    pd.testing.assert_frame_equal(panel.reset_index(drop=True),old_panel.reset_index(drop=True),check_exact=True)
    pd.testing.assert_frame_equal(monthly.reset_index(drop=True),old_features.reset_index(drop=True),check_exact=True)
    return {'panel_rows':len(panel),'monthly_feature_rows':len(monthly),'panel_values_exact':True,'feature_values_exact':True}


def main():
    p=argparse.ArgumentParser();p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    if a.report.exists():raise FileExistsError('preserve earlier verification')
    manifest=json.loads(a.manifest.read_text())
    checks=verify_inputs(a.snapshot,manifest,ROOT/'experiments/final_20261202/build_diagnostic.py',ROOT/'results/data_quality/distributions/source_QQQ.csv')
    rebuild=verify_rebuild(a.snapshot,manifest)
    result={'classification':'SAME_OPERATOR_DEVELOPMENT_VERIFICATION_NOT_PIT','holdout_used':False,
            'manifest_sha256':sha(a.manifest),'verification_script_sha256':sha(__file__),
            'source_files_verified':sum(x['category']=='source' for x in checks),
            'derived_files_verified':sum(x['category']=='derived' for x in checks),'rebuild':rebuild,
            'environment':{'python':sys.version.split()[0],'platform':platform.platform(),'pandas':pd.__version__,'numpy':np.__version__},
            'limitations':manifest['limitations']}
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
