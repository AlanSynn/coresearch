"""Summarize sealed paired outcomes without treating tests or batches as task samples."""
import argparse
from collections import Counter
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from core import engine
from evals.expansion_math.grade import grade_response

def read(path):return json.loads(path.read_text())
def digest(data):return hashlib.sha256(data).hexdigest()
def latest_owner(run,plan,item,arm):
 block=next(b for b in plan['blocks'] if item in b['items'])
 roles=['direct'] if arm=='direct' else ['owner','revisit']
 observed=[]
 for role in roles:
  base=run/'records'/(block['id']+'-'+role)
  if not (base/'seal.json').exists():continue
  seal=read(base/'seal.json')
  if item not in seal['items']:continue
  item_record=seal['items'][item]
  if item_record['reason'] is not None:continue
  path=base/'observations'/item_record['response_file']
  assert digest(path.read_bytes())==item_record['response_sha256']
  observed.append((role,seal,item_record,base/'observations',path.read_text()))
 return observed[-1] if observed else None

def candidate_files(observation):
 _,seal,item,base,_=observation
 sources=[a for a in item['artifacts'] if Path(a['file']).name=='candidate.json']
 if not sources:return None,'missing_artifact'
 artifact=sources[-1];path=base/artifact['file']
 if digest(path.read_bytes())!=artifact['sha256']:raise ValueError('candidate archive changed')
 files=read(path)
 from datetime import datetime
 deadline=int(datetime.fromisoformat(seal['deadline_at']).timestamp()*1e9)
 if any(v['mtime_ns']>deadline for v in files.values()):return files,'artifact_after_deadline'
 for name,v in files.items():
  rel=Path(name)
  if rel.is_absolute() or '..' in rel.parts:raise ValueError('unsafe candidate path')
  if digest(v['text'].encode())!=v['sha256']:raise ValueError('candidate source changed')
 return files,None

def grade_case(kind,item,observation):
 if observation is None:return {'accepted':False,'status':'no_in_budget_owner_submission'}
 role,seal,obs,base,text=observation
 common={'owner_stage':role,'response_sha256':obs['response_sha256'],'source_ref':seal['source_ref']}
 if kind=='math':
  status=grade_response(item,text)
  return {**common,'accepted':status in ['correct_integer','verified_certificate'],'status':status}
 files,reason=candidate_files(observation)
 if reason:return {**common,'accepted':False,'status':reason}
 if kind=='erdos':
  spec=files.get('Submission/Spec.lean')
  claims=[line[6:].strip().upper() for line in text.splitlines() if line.startswith('FINAL:')]
  claim=claims[-1] if claims else None
  status='requires_comparator' if claim in ['PROOF','DISPROOF'] and spec else 'no_complete_submission'
  return {**common,'accepted':False,'status':status,'claim':claim,'submission_sha256':spec['sha256'] if spec else None,'candidate_archive':str(base/obs['artifacts'][0]['file'])}
 if kind not in ['engineering','codejam']:raise ValueError('unknown endpoint')
 if kind=='engineering':from evals.expansion_engineering import bench
 else:from evals.expansion_codejam import bench
 manifest=bench.verify()
 with tempfile.TemporaryDirectory() as tmp:
  work=Path(tmp)
  for name,v in files.items():
   target=work/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(v['text'])
  result=bench.grade(item,work,manifest)
 return {**common,'accepted':result['accepted'],'status':'accepted' if result['accepted'] else 'rejected','details':result}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--kind',choices=['math','engineering','codejam','erdos'],required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--block');p.add_argument('--snapshot',help='read engine states from an archived snapshot instead of live SQLite ledgers')
 a=p.parse_args();run=a.run.resolve();plan=read(run/'plan.json')
 result={'plan_sha256':digest((run/'plan.json').read_bytes()),'kind':a.kind,'endpoint':'last in-budget owner submission; engine completion reported separately','planned_items':len(plan['items']),'rows':[]}
 states={}
 if a.snapshot:
  snapshot=run/'snapshots'/a.snapshot
  if snapshot.parent!=run/'snapshots':raise ValueError('snapshot must be a single directory name')
  states={group:{} for group in plan['configs']}
  for arm in ['direct','core']:
   path=snapshot/(arm+'.json')
   if path.exists():
    for row in read(path):
     group='direct' if arm=='direct' else row['review_stratum']
     states[group][row['id']]=row
 else:
  for group in plan['configs']:
   with closing(engine.connect(run/'ledgers'/group)) as db:
    states[group]={r['id']:r for r in engine.results(db)}
 for block in plan['blocks']:
  if a.block and block['id']!=a.block:continue
  for item in block['items']:
   row={'id':item,'block':block['id'],'arms':{}}
   for arm in ['direct'] if plan['direct_only'] else ['direct','core']:
    group='direct' if arm=='direct' else plan['items'][item]['review']
    obs=latest_owner(run,plan,item,arm)
    outcome=grade_case(a.kind,item,obs)
    outcome.update(engine_state=states[group][item]['state'],owner_submission_observed=obs is not None)
    row['arms'][arm]=outcome
   result['rows'].append(row)
 result['counts']={arm:dict(Counter(row['arms'][arm]['status'] for row in result['rows'])) for arm in (['direct'] if plan['direct_only'] else ['direct','core'])}
 result['paired']=dict(Counter(('both' if d and c else 'direct_only' if d else 'core_only' if c else 'neither') for row in result['rows'] if not plan['direct_only'] for d,c in [(row['arms']['direct']['accepted'],row['arms']['core']['accepted'])]))
 a.output.parent.mkdir(parents=True,exist_ok=True)
 with a.output.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps({'output':str(a.output),'rows':len(result['rows']),'counts':result['counts'],'paired':result['paired']}))
if __name__=='__main__':main()
