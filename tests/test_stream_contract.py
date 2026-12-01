import unittest,importlib.util
from pathlib import Path
from src.run_stream import sse_messages
class StreamContract(unittest.TestCase):
 def test_queue_heartbeats_do_not_make_fake_answers(self):
  lines=[': waiting for upstream capacity','','data: {"type":"response.created"}','','data: {"type":"response.completed","response":{"status":"completed","output":[]}}','']
  events=list(sse_messages(lines));self.assertEqual([e['type'] for e in events],['response.created','response.completed'])
 def test_stream_flag_does_not_change_native_generation_payload(self):
  path=Path(__file__).resolve().parents[2]/'traex_api_proxy/responses_proxy.py'
  if not path.exists():self.skipTest('Owner TRAEX bridge source not part of public client repository')
  spec=importlib.util.spec_from_file_location('contract_proxy',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  a={'model':'traex/GPT-5.6-Sol','input':'Return only a species name.','max_output_tokens':2048,'reasoning':{'effort':'low'}}
  b=dict(a,stream=True);left=module.native_request(a);right=module.native_request(b)
  for k in ['session_id','conversation_id']:left.pop(k);right.pop(k)
  self.assertEqual(left,right)
if __name__=='__main__':unittest.main()
