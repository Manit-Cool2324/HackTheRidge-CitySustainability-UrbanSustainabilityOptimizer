import unittest
import numpy as np
from optimizer import load_data,optimize
class OptimizerTests(unittest.TestCase):
    def test_scenarios(self):
        z,a=load_data()
        for budget,weights,floor in [(0,[30,25,15,15],.25),(5000000,[30,25,15,15],.25),(100000,[0,100,0,0],.5),(250000,[100,0,0,0],1)]:
            r=optimize(z,a,budget,weights,15,floor)
            self.assertLessEqual(r['spend'],budget)
            self.assertGreaterEqual(r['priority_spend']+1e-6,r['spend']*floor)
            self.assertTrue(np.all(r['counts']>=0))
            self.assertTrue(np.all(r['counts']<=a.capacity.to_numpy()))
            self.assertTrue(np.all(r['after']>=-1e-8))
            self.assertTrue(np.all(r['after']<=r['before']))
            roof=a.name.isin(['Green roof','Cool roof','Solar installation'])
            self.assertTrue(np.all(r['counts'][:,roof].sum(axis=1)<=24))
            self.assertEqual(r['spend'],r['plan']['Cost (CAD)'].sum())
            if budget==0: self.assertEqual(r['spend'],0)
if __name__=='__main__': unittest.main()
