from pathlib import Path
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from etfmom.dataset import monthly_dataset
from etfmom.cv import split_fold,summarize_fold
if __name__=='__main__':
    _,m=monthly_dataset(pd.read_parquet(ROOT/'data/processed/panel.parquet'))
    rows=[summarize_fold(split_fold(m,y),y) for y in range(2013,2024)]
    pd.DataFrame(rows).to_csv(ROOT/'results/folds.csv',index=False)
    print('11folds constructed; monthly labels only')
