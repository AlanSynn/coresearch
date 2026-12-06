import argparse,hashlib,json,os,pathlib,subprocess,sys,time
REPO=pathlib.Path('/workspace/scratch/36a70ac50998/core-repo')
SESSION=pathlib.Path(os.environ.get('CORE_SESSION_RUNNER',str(REPO/'evals/expansion/session.py')))
def call(*args):
 p=subprocess.run([sys.executable,'-B',str(SESSION),*map(str,args)],cwd=REPO,capture_output=True,text=True)
 if p.returncode:raise RuntimeError(p.stderr)
 return json.loads(p.stdout)
p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True)
a=s.add_parser('launch');a.add_argument('run',type=pathlib.Path);a.add_argument('batch');a.add_argument('source')
a=s.add_parser('seal');a.add_argument('run',type=pathlib.Path);a.add_argument('batch');a.add_argument('--outcome',default='returned');a.add_argument('--missing-reason');a.add_argument('--finished-at')
a=s.add_parser('status');a.add_argument('run',type=pathlib.Path)
a=s.add_parser('stage');a.add_argument('run',type=pathlib.Path);a.add_argument('batch')
a=p.parse_args();run=a.run.resolve()
if 'CORE_SESSION_RUNNER' not in os.environ and (run/'plan.json').exists():
 frozen=json.loads((run/'plan.json').read_text())['implementation_sha256']
 if 'evals/expansion/calibration_session.py' in frozen:SESSION=REPO/'evals/expansion/calibration_session.py'
if a.cmd=='stage':
 r=call('stage',run,a.batch)
 print(json.dumps({k:r[k] for k in ['batch','request_count','model','effort','reason','remaining_seconds','already_sealed'] if k in r}))
elif a.cmd=='launch':
 r=call('stage',run,a.batch)
 if not r['request_count']:print(json.dumps(r));sys.exit(0)
 record=run/'records'/a.batch
 message='Follow the complete assignment in '+str(record/'assignment.txt')+'. Read no other files except those it authorizes. Do not delegate.'
 launch=record/'short-launch.txt'
 if launch.exists():assert launch.read_text()==message
 else:launch.write_text(message)
 m=call('start',run,a.batch,'--source',a.source,'--model',r['model'],'--effort',r['effort'],'--assignment-file',launch)
 print(json.dumps({'batch':a.batch,'source':a.source,'model':r['model'],'effort':r['effort'],'deadline':m['deadline_at'],'message':message,'items':r['request_count']}))
elif a.cmd=='seal':
 plan=json.loads((run/'plan.json').read_text());record=run/'records'/a.batch
 packet=json.loads((record/'packet.json').read_text())
 extra=[]
 for req in packet['requests']:
  item=req['item_id'];meta=plan['items'][item]
  arm='direct' if packet['role']=='direct' else 'core'
  workspace=meta.get('workspaces',{}).get(arm,meta.get('workspace'))
  if workspace:
   work=pathlib.Path(workspace);out=record/'candidate-source'/item
   out.mkdir(parents=True,exist_ok=True)
   data={}
   for file in sorted(work.rglob('*')):
    rel=file.relative_to(work)
    if file.is_file() and not file.is_symlink() and file.name not in {'ISSUE.md','problem.html','INSTRUCTIONS.txt'} and not (file.name.startswith('sample-') and file.suffix in {'.in','.ans'}) and all(not v.startswith('.') and v!='__pycache__' for v in rel.parts):
     raw=file.read_bytes()
     try:text=raw.decode('utf-8')
     except UnicodeDecodeError:continue
     data[str(rel)]={'text':text,'sha256':hashlib.sha256(raw).hexdigest(),'mtime_ns':file.stat().st_mtime_ns}
   source=out/'candidate.json'
   if not source.exists():source.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
   extra+=['--artifact',item+'='+str(source)]
 if a.missing_reason:extra+=['--missing-reason',a.missing_reason]
 if a.finished_at:extra+=['--finished-at',a.finished_at]
 print(json.dumps(call('seal',run,a.batch,'--outcome',a.outcome,*extra)))
else:
 x=call('summarize',run)
 print(json.dumps({k:x[k] for k in ['planned_items','planned_initial_arms','host_invocations_started','core_logical_reservations','source_hashes_match_current_checkout','statuses']}))
 print(json.dumps([v for v in x['packets'] if v['stage'] not in ['unreserved','empty']]))
