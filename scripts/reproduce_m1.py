"""Capture a development rerun; human independence is self-reported, not certified."""
from pathlib import Path
import argparse,subprocess,sys,json,hashlib,platform,importlib.metadata as meta
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,default=ROOT/'results/m1_v3');p.add_argument('--output',type=Path,required=True);p.add_argument('--operator',required=True);a=p.parse_args()
    if a.output.exists():raise SystemExit('Choose a new output folder')
    a.output.mkdir(parents=True);command=[sys.executable,str(ROOT/'scripts/run_m1.py'),'--output',str((a.output/'run').resolve())]
    proc=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    (a.output/'stdout.txt').write_text(proc.stdout);(a.output/'stderr.txt').write_text(proc.stderr)
    packages={d.metadata['Name']:d.version for d in meta.distributions() if d.metadata.get('Name')}
    (a.output/'environment.json').write_text(json.dumps({'python':sys.version,'platform':platform.platform(),'packages':packages},indent=2))
    comparisons=[]
    # Supplementary audit-only CSVs are not produced by base model runner.
    skip={'manual_fill_checks.csv','lag1_signal_diagnostic.csv','ridge_break_even_replays.csv'}
    for f in sorted(a.reference.rglob('*.csv')):
        if f.name in skip:continue
        relative=f.relative_to(a.reference);g=a.output/'run'/relative
        comparisons.append({'file':str(relative),'reference_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'actual_sha256':hashlib.sha256(g.read_bytes()).hexdigest() if g.exists() else None,'exact_match':g.exists() and f.read_bytes()==g.read_bytes()})
    code=0 if proc.returncode==0 and comparisons and all(x['exact_match'] for x in comparisons) else 1
    (a.output/'comparison.json').write_text(json.dumps({'recorded_utc':datetime.now(timezone.utc).isoformat(),'operator':a.operator,'independence':'Must be confirmed by human; same-agent repeats are not independent','command':command,'process_exit_code':proc.returncode,'comparison_exit_code':code,'files':comparisons},indent=2))
    print('Process exit',proc.returncode,'comparison exit',code,'files',len(comparisons));raise SystemExit(code)
if __name__=='__main__':main()
