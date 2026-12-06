import hashlib,json,os,pathlib,subprocess,tarfile,time,urllib.request
root=pathlib.Path(__file__).resolve().parent/'lean-runtime'
root.mkdir(exist_ok=True)
receipts=[]
def download(url,path):
 if not path.exists():
  partial=path.with_suffix(path.suffix+'.partial')
  with urllib.request.urlopen(url,timeout=90) as r,partial.open('wb') as f:
   while data:=r.read(1024*1024):f.write(data)
  partial.rename(path)
 digest=hashlib.sha256(path.read_bytes()).hexdigest()
 receipts.append({'url':url,'file':path.name,'bytes':path.stat().st_size,'sha256':digest})
 (root/'downloads.json').write_text(json.dumps(receipts,indent=2)+'\n')
 print('downloaded',path.name,path.stat().st_size,flush=True)
archive=root/'lean-4.27.0-linux.tar.zst'
download('https://github.com/leanprover/lean4/releases/download/v4.27.0/lean-4.27.0-linux.tar.zst',archive)
toolchain=root/'lean-4.27.0-linux'
if not toolchain.exists():subprocess.run(['tar','--zstd','-xf',str(archive),'-C',str(root)],check=True)
env=os.environ.copy()
env.update(PATH=str(toolchain/'bin')+os.pathsep+env['PATH'],ELAN_HOME=str(root/'elan'),XDG_CACHE_HOME=str(root/'cache'))
subprocess.run([str(toolchain/'bin/lean'),'--version'],check=True,env=env)
profiles={'erdos':'488aade228ec37880b8fec178c173c07d279bb53','erdos_autoformalized':'9cbe1d3c12998c786b7c2cd99ce28a21b6631f66'}
for dataset,pin in profiles.items():
 project=root/dataset
 project.mkdir(exist_ok=True)
 source=root/(dataset+'.tar.gz')
 download('https://api.github.com/repos/google-deepmind/formal-conjectures/tarball/'+pin,source)
 with tarfile.open(source,'r:gz') as tar:
  for member in tar:
   rel=pathlib.PurePosixPath(*pathlib.PurePosixPath(member.name).parts[1:])
   if not rel.parts:continue
   allowed=rel.parts[0] in {'lakefile.toml','lake-manifest.json','lean-toolchain','FormalConjecturesUtil.lean','FormalConjecturesUtil','FormalConjecturesForMathlib.lean','FormalConjecturesForMathlib','LICENSE'}
   if not allowed:continue
   if '..' in rel.parts or member.issym() or member.islnk():raise ValueError('unsafe archive member')
   target=project/rel
   if member.isdir():target.mkdir(parents=True,exist_ok=True)
   elif member.isfile():
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(tar.extractfile(member).read())
 assert (project/'lean-toolchain').read_text().strip()=='leanprover/lean4:v4.27.0'
 print('cache',dataset,flush=True)
 if dataset=='erdos_autoformalized' and not (project/'.lake/packages').exists():
  (project/'.lake').mkdir(exist_ok=True)
  (project/'.lake/packages').symlink_to(root/'erdos/.lake/packages',target_is_directory=True)
 subprocess.run([str(toolchain/'bin/lake'),'exe','cache','get'],cwd=project,env=env,check=True,timeout=1200)
 subprocess.run([str(toolchain/'bin/lake'),'build','FormalConjecturesUtil'],cwd=project,env=env,check=True,timeout=1200)
 (project/'CoreSmoke.lean').write_text('import FormalConjecturesUtil\ntheorem core_smoke : (2 : Nat) + 2 = 4 := by decide\n')
 subprocess.run([str(toolchain/'bin/lake'),'env','lean','CoreSmoke.lean'],cwd=project,env=env,check=True,timeout=60)
 print('ready',dataset,flush=True)
(root/'ready.json').write_text(json.dumps({'toolchain':str(toolchain),'profiles':profiles,'scope':'solver_side_local_compile_not_independent_verification','finished_at':time.time()},indent=2)+'\n')
