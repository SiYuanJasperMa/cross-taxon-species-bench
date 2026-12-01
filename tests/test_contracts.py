import unittest
from src.score import normalize,score_choice,score_free,alias_index
from src.questions import balanced_positions,candidates,item
from src.common import GROUPS
from src.bioclip import species_name_pool
class ScientificContracts(unittest.TestCase):
 def test_species_baseline_does_not_search_coarser_rank_labels(self):
  source={'categories':[{'name':'Homo sapiens'},{'name':'Canis lupus familiaris'}]}
  public={'tasks':[{'rank':'species','options':[{'name':'Pan troglodytes'}]},{'rank':'order','options':[{'name':'Primates'}]}]}
  self.assertEqual(species_name_pool(source,public),['Canis lupus','Homo sapiens','Pan troglodytes'])
 def test_aliases_and_genus_only_are_distinct(self):
  t={'species':'Dryobates pubescens','genus':'Dryobates','family':'Picidae','order':'Piciformes','group':'Aves','status':'resolved','aliases':['Dryobates pubescens','Picoides pubescens'],'common_names':['Downy Woodpecker']}
  a,l,g,amb=alias_index({'records':[t]})
  self.assertTrue(score_free('  Picoides pubescens. ',t,a,l,g)['correct'])
  self.assertTrue(score_free('Downy Woodpecker',t,a,l,g)['correct'])
  result=score_free('Dryobates',t,a,l,g);self.assertFalse(result['correct']);self.assertTrue(result['derived_genus_correct'])
 def test_multiple_guesses_do_not_pass(self):
  t={'species':'Homo sapiens','genus':'Homo','family':'Hominidae','order':'Primates'}
  self.assertFalse(score_free('Homo sapiens or Pan troglodytes',t,{'homo sapiens':'Homo sapiens'},{'Homo sapiens':t},{'homo'})['correct'])
 def test_invalid_choice_is_wrong(self):
  q={'answer':'A','options':[{'letter':'A','name':'X'},{'letter':'B','name':'Y'}]}
  self.assertTrue(score_choice('a.',q)['correct']);self.assertFalse(score_choice('A or B',q)['correct']);self.assertFalse(score_choice('C',q)['format_valid'])
 def test_balanced_positions_for_all_clades(self):
  rows=[{'case_id':str(i),'group':g} for j,g in enumerate(GROUPS) for i in range(j*30,(j+1)*30)]
  for k in [2,4,8]:
   p=balanced_positions(rows,k,'contract');counts=[sum(v==i for v in p.values()) for i in range(k)];self.assertLessEqual(max(counts)-min(counts),1)
 def test_ambiguous_common_name_excluded(self):
  a,_,_,amb=alias_index({'records':[{'status':'resolved','species':s,'genus':'G','aliases':[s],'common_names':['Shared name']} for s in ['G a','G b']]})
  self.assertNotIn('shared name',a);self.assertIn('shared name',amb)
if __name__=='__main__':unittest.main()
