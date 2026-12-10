"""Use only temporary, invented panel and vendor files."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import pandas as pd
from evaluation_data_review import load_verified_panel, sha

class DataAdapterTests(unittest.TestCase):
 def setUp(self):
  self.tmp=TemporaryDirectory();self.root=Path(self.tmp.name);self.names=[f'S{i:02}' for i in range(20)]
  self.panel=self.root/'panel.parquet';self.hold=self.root/'data';self.hold.mkdir()
  p=pd.DataFrame([{'date':pd.Timestamp('2023-12-29'),'symbol':s,'open':100.,'high':101.,'low':99.,'close':100.,'volume':10000.,'dividend':0.,'capital_gain':0.,'split':0.,'cash_rate':0.} for s in self.names])
  p.to_parquet(self.panel,index=False)
  self.manifest=self.root/'manifest.json';self.manifest.write_text(json.dumps({'universe':self.names,'data_file_sha256':{'panel_corrected.parquet':sha(self.panel)}}))
  rec=[]
  for s in self.names:
   path=self.hold/f'{s}_2024_2025.csv'
   pd.DataFrame([{'date':'2024-01-02','Open':100.,'High':101.,'Low':99.,'Close':100.,'Volume':10000.,'Dividends':0.,'Stock Splits':0.}]).to_csv(path,index=False)
   rec.append({'symbol':s,'status':'SUCCESS','sha256':sha(path)})
  self.access=self.root/'access.json';self.receipt={'status':'COMPLETE','success_count':20,'records':rec};self.access.write_text(json.dumps(self.receipt))
 def tearDown(self):self.tmp.cleanup()
 def load(self):return load_verified_panel(dev_panel=self.panel,selection_manifest=self.manifest,access_receipt=self.access,holdout_dir=self.hold)
 def test_loads_hash_checked_data(self):
  data=self.load();self.assertEqual(len(data),40);self.assertTrue(data.cash_rate.eq(0).all())
 def test_modified_file_or_incomplete_receipt_rejected(self):
  p=self.hold/'S00_2024_2025.csv';p.write_text(p.read_text()+'\n')
  with self.assertRaisesRegex(ValueError,'hash mismatch'):self.load()
  self.receipt['status']='INCOMPLETE';self.access.write_text(json.dumps(self.receipt))
  with self.assertRaisesRegex(ValueError,'incomplete'):self.load()
 def test_split_fails_even_with_matching_hash(self):
  p=self.hold/'S00_2024_2025.csv';x=pd.read_csv(p);x.loc[0,'Stock Splits']=2.;x.to_csv(p,index=False)
  self.receipt['records'][0]['sha256']=sha(p);self.access.write_text(json.dumps(self.receipt))
  with self.assertRaisesRegex(ValueError,'split-event'):self.load()

 def test_reviewed_equivalent_split_preserves_event_and_does_not_change_price(self):
  p=self.hold/'S00_2024_2025.csv';x=pd.read_csv(p);x.loc[0,'Stock Splits']=2.;x.to_csv(p,index=False)
  self.receipt['records'][0]['sha256']=sha(p);self.access.write_text(json.dumps(self.receipt))
  amendment={'share_basis':'yahoo_post_split_equivalent_assumed',
             'expected_split_events':[{'symbol':'S00','date':'2024-01-02','factor':2.}]}
  data=load_verified_panel(dev_panel=self.panel,selection_manifest=self.manifest,access_receipt=self.access,holdout_dir=self.hold,split_amendment=amendment)
  row=data[(data.symbol=='S00')&(data.date=='2024-01-02')].iloc[0]
  self.assertEqual(row.vendor_split,2.);self.assertEqual(row['split'],0.);self.assertEqual(row.open,100.)
  amendment['expected_split_events'][0]['factor']=5.
  with self.assertRaisesRegex(ValueError,'differ from'):load_verified_panel(dev_panel=self.panel,selection_manifest=self.manifest,access_receipt=self.access,holdout_dir=self.hold,split_amendment=amendment)

if __name__=='__main__':unittest.main()
