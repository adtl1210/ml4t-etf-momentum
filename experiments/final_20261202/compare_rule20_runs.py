"""Development-only diagnostic comparison of the 13 Rule20 account CSVs.

Byte and value matches are reported separately; value tolerances come from the
existing comparator and are NOT independent approval. Never overwrites outputs.
"""
import argparse,csv,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from compare_repro_values import compare_file

EXPECTED={'decisions.csv'} | {f'{scenario}_{kind}.csv' for scenario in
 ['Rule20_fixed_latched','Rule20_no_drawdown','SPY_buyhold','EqualWeight20_monthly']
 for kind in ['nav','trades','events']}
DATE_COLUMNS={'date','decision','entry','entry_date','label_end'}

def guard(path):
 with path.open(newline='',encoding='utf-8-sig') as f:
  reader=csv.DictReader(f)
  for row in reader:
   for col in DATE_COLUMNS & row.keys():
    v=row[col]
    if v and v[:10]>='2024-01-01':raise ValueError(f'Non-development date in {path.name}')

def compare(ref,actual):
 if not ref.is_dir() or not actual.is_dir():raise ValueError('Both run directories must exist')
 found={p.name for p in ref.glob('*.csv')}
 if found!=EXPECTED:raise ValueError(f'Expected 13 reference files; missing={sorted(EXPECTED-found)} extras={sorted(found-EXPECTED)}')
 files={}
 for name in sorted(EXPECTED):
  a,b=ref/name,actual/name
  guard(a)
  if b.is_file():guard(b)
  files[name]=compare_file(a,b)
 return {'classification':'DIAGNOSTIC_ONLY_NOT_INDEPENDENT_SIGNOFF','file_count':len(files),
         'byte_matches':sum(x['byte_match'] for x in files.values()),
         'value_matches':sum(x['value_match'] for x in files.values()),'files':files,
         'limits':['Strict row order; criteria inherited from scripts/compare_repro_values.py',
                   'Same-machine repeat is not independent; numeric tolerances are not team-ratified',
                   'Comparison cannot certify input provenance, PIT, or full strategy validity']}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('reference',type=Path);p.add_argument('actual',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
 if args.output.exists():p.error('Output already exists; choose a new path')
 result=compare(args.reference,args.actual);args.output.parent.mkdir(parents=True,exist_ok=True)
 args.output.write_text(json.dumps(result,indent=2)+'\n');print(f"{result['byte_matches']}/13 byte; {result['value_matches']}/13 value (diagnostic only)")
 return 0 if result['value_matches']==13 else 1
if __name__=='__main__':raise SystemExit(main())
