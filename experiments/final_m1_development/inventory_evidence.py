"""Index retained experiment evidence and expand specific search records.

This is not an independent-trial estimator. Replays, folds and candidate fits
share observations, and missing logs cannot be reconstructed by a scanner.
"""
import argparse,csv,hashlib,json
from collections import Counter
from pathlib import Path

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save_csv(path,rows,fields):
 with path.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 root=a.workspace.resolve();repo=a.repo.resolve();out=a.output.resolve()
 if out.exists():raise FileExistsError(out)
 out.mkdir(parents=True)
 # Only stored receipts/plans/searches/ledgers are indexed. A hash of a file is
 # evidence of the retained file, not proof of a complete research history.
 paths=[]
 for base in [root/'outputs',repo/'results',repo/'docs/final_project']:
  for f in base.rglob('*'):
   if not f.is_file() or f.suffix.lower() not in {'.json','.csv','.md'}:continue
   n=f.name.lower()
   if n in {'receipt.json','plan.json','calibration.json','inner_search.csv','run_log.csv','research_ledger.md'} or ('receipt' in n and n.endswith('.json')) or ('trial' in n and n.endswith(('.json','.csv','.md'))):paths.append(f)
 paths=sorted(set(paths));index=[];hash_counter=Counter()
 for f in paths:
  h=digest(f);hash_counter[h]+=1
  try:loc=str(f.relative_to(root))
  except ValueError:loc='repository/'+str(f.relative_to(repo))
  index.append({'path':loc,'sha256':h,'bytes':f.stat().st_size,'type':f.suffix.lower(),'file_name':f.name})
 for r in index:r['identical_file_count']=hash_counter[r['sha256']]
 save_csv(out/'retained_evidence_index.csv',index,['path','sha256','bytes','type','file_name','identical_file_count'])
 five=repo/'results/m1_v3/tables/inner_search.csv'
 with five.open(newline='',encoding='utf-8') as f:items=list(csv.DictReader(f))
 rows=[]
 for x in items:rows.append({'year':x['year'],'model':x['model'],'trial':x['trial'],'parameter_alpha':x['alpha'],'inner_mae':x['inner_mae'],'max_depth':x['max_depth'],'num_leaves':x['num_leaves'],'min_child_samples':x['min_child_samples'],'reg_lambda':x['reg_lambda'],'best_iteration':x['best_iteration']})
 save_csv(out/'five_etf_2013_2023_inner_search.csv',rows,list(rows[0]))
 source=root/'outputs/holdout_readiness_20261208/model_timing_v2_20261209/receipt.json';r=json.loads(source.read_text());v2=[]
 for run in r['trials']:
  for c in run['candidate_scores']:v2.append({'year':run['year'],'model':run['model'],'parameter':c['parameter'],'inner_rmse':c['rmse'],'selected':c['parameter']==run['selected'],'training_end':run['training_end'],'validation_start':run['validation_start']})
 save_csv(out/'final20_v2_model_candidates.csv',v2,list(v2[0]))
 risk=[]
 for model in ['Rule_skip21','TSMOM_full252','Ridge','LightGBM']:
  f=root/f'outputs/holdout_readiness_20261208/nested_timing_v2_20261209_{model}/calibration.json';folds=json.loads(f.read_text())
  for fold in folds:
   for k,v in fold['candidate_results'].items():risk.append({'model':model,'year':fold['outer_year'],'candidate':k,'inner_sharpe':v.get('sharpe'),'inner_turnover':v.get('turnover'),'chosen':k==fold['chosen'],'source_sha256':digest(f)})
 save_csv(out/'final20_v2_risk_candidates.csv',risk,list(risk[0]))
 # Expand every retained JSON search/calibration array detected by schema,
 # deduplicating exact bytes only. Unknown schemas remain in the evidence index.
 seen=set();expanded=[]
 for f in paths:
  if f.suffix.lower()!='.json':continue
  h=digest(f)
  if h in seen:continue
  seen.add(h)
  try:obj=json.loads(f.read_text(encoding='utf-8'))
  except (ValueError,UnicodeError):continue
  try:loc=str(f.relative_to(root))
  except ValueError:loc='repository/'+str(f.relative_to(repo))
  trials=obj.get('trials',[]) if isinstance(obj,dict) else []
  if isinstance(trials,list):
   for t in trials:
    if not isinstance(t,dict) or not isinstance(t.get('candidate_scores'),list):continue
    for c in t['candidate_scores']:
     expanded.append({'source_path':loc,'source_sha256':h,'family':'model_candidate','year':t.get('year'),'model':t.get('model'),'candidate':json.dumps(c,sort_keys=True),'selected':t.get('selected')})
  if isinstance(obj,list):
   for t in obj:
    if not isinstance(t,dict) or not isinstance(t.get('candidate_results'),dict):continue
    for candidate,val in t['candidate_results'].items():
     expanded.append({'source_path':loc,'source_sha256':h,'family':'risk_candidate','year':t.get('outer_year'),'model':f.parent.name,'candidate':json.dumps({'name':candidate,'result':val},sort_keys=True),'selected':t.get('chosen')})
 if expanded:save_csv(out/'retained_json_search_records.csv',expanded,list(expanded[0]))
 bymodel=Counter(x['model'] for x in rows);byv2=Counter(x['model'] for x in v2);byrisk=Counter(x['model'] for x in risk)
 receipt={'classification':'RETAINED_EVIDENCE_INVENTORY_NOT_FULL_SEARCH_OR_INDEPENDENT_TRIALS','scope':['Workspace outputs plus repository results and final-project documents','Indexed matching file names and contents; hidden decisions and missing/unlogged/deleted artifacts cannot be discovered'], 'indexed_files':len(index),'expanded_distinct_hash_json_search_rows':len(expanded),'unique_file_hashes':len(hash_counter),'duplicate_file_occurrences':len(index)-len(hash_counter), 'five_etf_inner_model_evaluations':dict(bymodel),'final20_v2_model_candidate_evaluations':dict(byv2),'final20_v2_risk_candidate_evaluations':dict(byrisk),'counts_are_independent_trials':False,'limitations':['Folds, configurations, snapshots, cost variants and replays are dependent and overlap.','File hashes do not identify every semantically identical run; updated logs, manual observations and removed experiments may be missing.','Results are not a defensible estimate of the full or effective number of trials and cannot by themselves establish an official DSR.'],'source_hashes':{'five_etf_inner_search':digest(five),'final20_v2_model_receipt':digest(source)},'outputs':{f.name:digest(f) for f in sorted(out.iterdir())}}
 (out/'inventory_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
