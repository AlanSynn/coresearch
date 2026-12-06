"""Summarize sealed paired outcomes without treating tests or batches as task samples."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from core import engine
from evals.expansion_math.grade import grade_response
from evals.expansion.aggregate import pair_outcome

def read(path):return json.loads(path.read_text())
def digest(data):return hashlib.sha256(data).hexdigest()
ARM_ROLES = {'direct': ('direct',), 'core': ('owner', 'driver', 'revisit')}
CLOSED_STAGES = {'sealed', 'empty'}


def packet_stages(run, plan, snapshot=None):
    """Use the snapshot's packet states, not receipts added after its cutoff."""
    if snapshot is not None:
        summary = read(snapshot / 'summary.json')
        if summary['plan_sha256'] != digest((run / 'plan.json').read_bytes()):
            raise ValueError('snapshot belongs to another plan')
        return {p['id']: p['stage'] for p in summary['packets']}
    stages = {}
    for block in plan['blocks']:
        for role in ('direct',) if plan['direct_only'] else ('direct', 'owner', 'driver', 'revisit'):
            name = block['id'] + '-' + role
            base = run / 'records' / name
            stages[name] = ('sealed' if (base / 'seal.json').exists() else
                            'empty' if (base / 'empty.json').exists() else
                            'host_dispatch_marked' if (base / 'start.json').exists() else
                            'unreserved')
    return stages


def execution_phase(block, roles, stages):
    values = [stages[block + '-' + role] for role in roles]
    if all(v in CLOSED_STAGES for v in values):
        return 'closed'
    if any(v in {'sealed', 'host_dispatch_marked'} for v in values):
        return 'in_progress'
    return 'registered_unattempted'


def deferred_items(run, plan_sha256, snapshot=None):
    # Live campaigns store the amendment beside the runs; checkpoint archives
    # store it one level above their runs/ directory.
    path = run.parent / 'deferred-primary.json'
    if not path.exists() and run.parent.name == 'runs':
        path = run.parent.parent / 'deferred-primary.json'
    if not path.exists():
        return set()
    decision = read(path)
    if snapshot is not None:
        at = read(snapshot / 'archive.json')['archived_at']
        if datetime.fromisoformat(decision['decision']['at']) > datetime.fromisoformat(at):
            return set()
    rows = [r for r in decision['rows'] if r['protocol'] == run.name]
    if any(r['plan_sha256'] != plan_sha256 for r in rows):
        raise ValueError('deferral belongs to another plan')
    return {r['id'] for r in rows if r['status'] == 'registered_deferred_unattempted'}


def latest_owner(run,plan,item,arm,stages=None):
 block=next(b for b in plan['blocks'] if item in b['items'])
 roles=['direct'] if arm=='direct' else ['owner','revisit']
 observed=[]
 for role in roles:
  base=run/'records'/(block['id']+'-'+role)
  if stages is not None and stages[base.name] != 'sealed':continue
  if not (base/'seal.json').exists():
   if stages is not None:raise ValueError(f'missing sealed packet: {base}')
   continue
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
  return {**common,'accepted':None if status=='requires_comparator' else status in ['correct_integer','verified_certificate'],'status':status}
 files,reason=candidate_files(observation)
 if reason:return {**common,'accepted':False,'status':reason}
 if kind=='erdos':
  spec=files.get('Submission/Spec.lean')
  claims=[line[6:].strip().upper() for line in text.splitlines() if line.startswith('FINAL:')]
  claim=claims[-1] if claims else None
  status='requires_comparator' if claim in ['PROOF','DISPROOF'] and spec else 'no_complete_submission'
  return {**common,'accepted':None if status=='requires_comparator' else False,'status':status,'claim':claim,'submission_sha256':spec['sha256'] if spec else None,'candidate_archive':str(base/obs['artifacts'][0]['file'])}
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
 snapshot=None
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
 stages=packet_stages(run,plan,snapshot)
 deferred=deferred_items(run,result['plan_sha256'],snapshot)
 arms=['direct'] if plan['direct_only'] else ['direct','core']
 for block in plan['blocks']:
  if a.block and block['id']!=a.block:continue
  phases={arm:execution_phase(block['id'],ARM_ROLES[arm],stages) for arm in arms}
  phase=execution_phase(block['id'],tuple(role for arm in arms for role in ARM_ROLES[arm]),stages)
  for item in block['items']:
   item_phase=phase
   if item in deferred:
    if any(v!='registered_unattempted' for v in phases.values()):
     raise ValueError('deferred primary item was dispatched without a new status decision')
    item_phase='registered_deferred_unattempted'
   row={'id':item,'block':block['id'],'phase':item_phase,'arms':{}}
   for arm in arms:
    group='direct' if arm=='direct' else plan['items'][item]['review']
    obs=latest_owner(run,plan,item,arm,stages)
    arm_phase=item_phase if item in deferred else phases[arm]
    if arm_phase=='closed':
     outcome=grade_case(a.kind,item,obs)
    else:
     outcome={'accepted':None,'status':arm_phase}
     # Keep interim evidence available, but do not score an unfinished arm.
     if obs is not None:outcome['provisional']=grade_case(a.kind,item,obs)
    state=states[group][item]
    outcome.update(phase=arm_phase,engine_state=state['state'],engine_reason=state['reason'],
                   owner_submission_observed=obs is not None)
    row['arms'][arm]=outcome
   result['rows'].append(row)
 result['counts']={arm:dict(Counter(row['arms'][arm]['status'] for row in result['rows'])) for arm in arms}
 result['phases']=dict(Counter(row['phase'] for row in result['rows']))
 pairs=Counter(pair_outcome(row['arms']) for row in result['rows']
               if not plan['direct_only'] and row['phase']=='closed')
 result['verification_pending_pairs']=pairs.pop('verification_pending',0)
 result['paired']=dict(pairs)
 a.output.parent.mkdir(parents=True,exist_ok=True)
 with a.output.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps({'output':str(a.output),'rows':len(result['rows']),'counts':result['counts'],'paired':result['paired'],'phases':result['phases'],'verification_pending_pairs':result['verification_pending_pairs']}))
if __name__=='__main__':main()
