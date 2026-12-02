import unittest
import pandas as pd
from rule20_diagnostic import choose_top_five

class Rule20Tests(unittest.TestCase):
 def test_rank_ties_liquidity_and_nonpositive(self):
  x=pd.DataFrame({'symbol':['F','E','D','C','B','A','X','Y'],
                  'mom_252_skip21':[.1,.1,.1,.1,.1,.1,0.,.9],
                  'liquidity63':[9e6]*7+[1e6]})
  self.assertEqual(choose_top_five(x),['A','B','C','D','E'])
if __name__=='__main__':unittest.main()
