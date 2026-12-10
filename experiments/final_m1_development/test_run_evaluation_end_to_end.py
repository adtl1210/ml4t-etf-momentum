"""Full one-shot runner with invented data and mocked Git checks only."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from test_signal_pipeline_review import fixture
from evaluation_data_review import sha
from run_evaluation_review import main, CONFIRM

class EndToEndTests(unittest.TestCase):
 def test_three_accounts_and_one_shot_record(self):
  panel,names=fixture()
  panel['high']=panel[['open','close']].max(axis=1)*1.01
  panel['low']=panel[['open','close']].min(axis=1)*.99
  with TemporaryDirectory() as tmp:
   root=Path(tmp);dev=root/'panel.parquet';hold=root/'hold';hold.mkdir();raw=root/'raw';raw.mkdir()
   panel[panel.date.lt('2024-01-01')].to_parquet(dev,index=False)
   hashes={};records=[]
   for symbol in names:
    fake_raw=raw/(symbol+'_2006_2023.csv');fake_raw.write_text('synthetic')
    hashes[fake_raw.name]=sha(fake_raw)
    sub=panel[(panel.symbol==symbol)&(panel.date.ge('2024-01-01'))].copy()
    if symbol=='SPY':sub.loc[sub.date.eq('2024-06-14'),'split']=2.
    sub['High']=sub[['open','close']].max(axis=1)*1.01;sub['Low']=sub[['open','close']].min(axis=1)*.99
    sub=sub.rename(columns={'open':'Open','close':'Close','volume':'Volume','dividend':'Dividends','split':'Stock Splits','capital_gain':'Capital Gains'})
    path=hold/(symbol+'_2024_2025.csv')
    sub[['date','Open','High','Low','Close','Volume','Dividends','Stock Splits','Capital Gains']].to_csv(path,index=False)
    records.append({'symbol':symbol,'status':'SUCCESS','sha256':sha(path)})
   manifest={'universe':names,'vendor_csv_sha256':hashes,'data_file_sha256':{'panel_corrected.parquet':sha(dev)}}
   manifest_path=root/'manifest.json';manifest_path.write_text(json.dumps(manifest))
   amendment={'share_basis':'yahoo_post_split_equivalent_assumed','expected_split_events':[{'symbol':'SPY','date':'2024-06-14','factor':2.}], 'limitations':['synthetic only']}
   amendment_path=root/'amend.json';amendment_path.write_text(json.dumps(amendment))
   freeze={'freeze_tag':'invented','freeze_commit':'a'*40,'setup_version':'synthetic',
           'universe':names,'development_raw_sha256':hashes,'approved_by':['M1','M3'],
           'protocol_path':'docs/final_project/final_evaluation_protocol_20261210.json',
           'protocol_sha256':sha(Path(__file__).resolve().parents[2]/'docs/final_project/final_evaluation_protocol_20261210.json'),
           'selected_manifest_sha256':sha(manifest_path),'split_amendment_path':'amend.json','split_amendment_sha256':sha(amendment_path)}
   freeze_path=root/'freeze.json';freeze_path.write_text(json.dumps(freeze))
   download={'status':'COMPLETE','success_count':20,'records':records,'freeze_tag':'invented','freeze_commit':'a'*40}
   download_path=root/'download.json';download_path.write_text(json.dumps(download))
   access=root/'evaluation.json';out=root/'out'
   args=['--freeze-record',str(freeze_path),'--dev-raw-dir',str(raw),'--dev-panel',str(dev),
         '--selection-manifest',str(manifest_path),'--download-receipt',str(download_path),'--holdout-dir',str(hold),
         '--access-record',str(access),'--output-dir',str(out),'--confirm',CONFIRM]
   with patch('run_evaluation_review.check_frozen_code'),patch('run_evaluation_review.check_development_inputs'),patch('run_evaluation_review.ROOT',root):
    main(args)
    receipt=json.loads(access.read_text())
    self.assertEqual(receipt['status'],'COMPLETE')
    self.assertEqual(receipt['vendor_split_events'],amendment['expected_split_events'])
    self.assertEqual(set(receipt['metrics']),{'LightGBM_risk_C','SPY_buyhold','EqualWeight20_monthly'})
    self.assertTrue((out/'LightGBM_risk_C_nav.csv').exists())
    with self.assertRaises(FileExistsError):main(args)

if __name__=='__main__':unittest.main()
