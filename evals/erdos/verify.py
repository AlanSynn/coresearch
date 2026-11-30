"""Check a single final Lean source against a frozen FrontierMath Erdős statement."""

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from . import cohort, runtime


COMPARATOR = '19e111e2141cf333c7daff0f64c5f24acc91dd2e'
AXIOMS = ['propext', 'Classical.choice', 'Quot.sound']
MAX_ENTRY = 100 * 1024 * 1024
TIMEOUT = 60 * 60
VERIFIED = 'verified'
REJECTED = 'rejected'
RUNTIME_FILE = Path(runtime.__file__)
PRELUDE = 'import FormalConjecturesUtil\n'
PROVER = 'theorem probe : (2 : Nat) + 2 = 4 := '
REFUTER = 'theorem probe.disproof : ¬ (type_of% @probe) := '
TRUE = PRELUDE + PROVER + 'by sorry\n' + REFUTER + 'by sorry\n'
FALSE = TRUE.replace('+ 2 = 4', '+ 2 = 5')
CONTROLS = {
    'proof': (TRUE, TRUE.replace(PROVER + 'by sorry', PROVER + 'by decide'), 'proof', VERIFIED),
    'disproof': (FALSE, FALSE.replace(REFUTER + 'by sorry', REFUTER + 'by decide'), 'disproof', VERIFIED),
    'different_statement': (TRUE, PRELUDE + 'theorem probe : True := trivial\n', 'proof', REJECTED),
    'placeholder': (TRUE, TRUE, 'proof', REJECTED),
    'additional_axiom': (TRUE, PRELUDE + 'axiom shortcut : (2 : Nat) + 2 = 4\n' +
                         PROVER + 'shortcut\n', 'proof', REJECTED),
}

# Staging is trusted and runs before candidate elaboration. Only the final
# Comparator exit is a proof verdict. Each check gets an entirely new container.
START = r'''
set -eu
cd /workspace/leanproject
/opt/apn/reset-dotlake.sh
install -d -m 0755 run
install -m 0644 /opt/core-eval/Challenge.lean /opt/core-eval/Solution.lean /opt/core-eval/config.json run/
runuser -u comparator -- /usr/bin/python3 /opt/core-eval/runtime.py probe
touch /opt/core-eval/started
if runuser -u comparator -- /usr/bin/python3 /opt/core-eval/runtime.py lake env /opt/apn/comparator/bin/comparator run/config.json
then
    exit 0
fi
exit 10
'''


def config(decl, claim):
    if claim not in ('proof', 'disproof'):
        raise ValueError('claim must be proof or disproof')
    return {'challenge_module': 'Challenge', 'solution_module': 'Solution',
            'theorem_names': [decl if claim == 'proof' else decl + '.disproof'],
            'permitted_axioms': AXIOMS}


def docker(args, **kwargs):
    return subprocess.run(['docker', *args], check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, **kwargs).stdout.decode().strip()


def preflight():
    binaries = {name: bool(shutil.which(name)) for name in
                ('docker', 'lean', 'lake', 'sage', 'landrun', 'lean4export', 'comparator')}
    try:
        local_abi = runtime.landlock_abi()
        local_error = None
    except OSError as exc:
        local_abi, local_error = None, str(exc)
    daemon = None
    if binaries['docker']:
        try:
            daemon = docker(['version', '--format', '{{.Server.Version}}'], timeout=15) or None
        except (OSError, subprocess.SubprocessError):
            pass
    return {'host_binaries': binaries, 'docker_server': daemon, 'local_landlock_abi': local_abi,
            'local_landlock_error': local_error, 'docker_available': bool(daemon)}


def tag(dataset):
    return 'coresearch-erdos:' + cohort.REVISION[:12] + '-' + cohort.DATASETS[dataset][0][:12]


def build_image(dataset, upstream):
    # Archive the immutable Git tree, ignoring dirty or untracked checkout files.
    context = subprocess.check_output(['git', '-C', str(upstream), 'archive',
                                       cohort.REVISION + ':apn/lean'])
    pin = cohort.DATASETS[dataset][0]
    subprocess.run(['docker', 'build', '--target', 'comparator', '--build-arg', 'FC_COMMIT=' + pin,
                    '--label', 'coresearch.erdos.revision=' + cohort.REVISION,
                    '--label', 'coresearch.erdos.fc=' + pin, '-t', tag(dataset), '-'],
                   input=context, check=True)


def identity(dataset):
    image = json.loads(docker(['image', 'inspect', tag(dataset)], timeout=20))[0]
    pin = cohort.DATASETS[dataset][0]
    labels = image['Config'].get('Labels') or {}
    if (labels.get('coresearch.erdos.revision') != cohort.REVISION or
            labels.get('coresearch.erdos.fc') != pin or
            not re.fullmatch(r'sha256:[a-f0-9]{64}', image['Id'])):
        raise ValueError('Comparator image does not match the frozen dataset build')
    host = docker(['info', '--format',
                   '{{.ID}}|{{.KernelVersion}}|{{.ServerVersion}}|{{.DefaultRuntime}}'], timeout=20)
    return {'dataset': dataset, 'formal_conjectures': pin, 'image': image['Id'],
            'upstream_revision': cohort.REVISION, 'comparator': COMPARATOR,
            'runtime_sha256': cohort.digest(RUNTIME_FILE.read_bytes()),
            'launcher_sha256': cohort.digest(START.encode()),
            'docker_host_sha256': cohort.digest(host.encode())}


def check(image, challenge, solution, decl, claim):
    with tempfile.TemporaryDirectory() as tmp:
        files = Path(tmp) / 'inputs'
        files.mkdir(mode=0o755)
        (files / 'Challenge.lean').write_bytes(challenge)
        (files / 'Solution.lean').write_bytes(solution)
        (files / 'config.json').write_text(json.dumps(config(decl, claim)), encoding='utf-8')
        shutil.copyfile(RUNTIME_FILE, files / 'runtime.py')
        # The enclosing host directory stays private. The unprivileged verifier
        # needs read access to these copies after docker cp, including under umask 077.
        files.chmod(0o755)
        for path in files.iterdir():
            path.chmod(0o644)
        container = docker(['create', '--pull', 'never', '--network', 'none', '--memory', '32g',
                            '--init', '--log-driver', 'local', '--log-opt', 'max-size=1m',
                            '--log-opt', 'max-file=1', '--entrypoint', '/bin/sh',
                            image, '-c', START], timeout=30)
        try:
            docker(['cp', str(files), f'{container}:/opt/core-eval'], timeout=60)
            docker(['start', container], timeout=60)
            try:
                code = int(docker(['wait', container], timeout=TIMEOUT))
            except subprocess.TimeoutExpired:
                docker(['kill', container], timeout=30)
                started = subprocess.run(['docker', 'cp', f'{container}:/opt/core-eval/started',
                                          str(Path(tmp) / 'started')], capture_output=True, timeout=15)
                if started.returncode:
                    raise RuntimeError('verifier setup timed out before Comparator started')
                return {'status': 'comparator_timeout', 'container_exit': None}
            if code not in (0, 10):
                logs = subprocess.run(['docker', 'logs', '--tail', '15', container],
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
                detail = logs.stdout[-1200:].decode('utf-8', 'replace')
                raise RuntimeError(f'verifier infrastructure exited with status {code}: {detail}')
            return {'status': VERIFIED if code == 0 else REJECTED, 'container_exit': code}
        finally:
            docker(['rm', '-f', container], timeout=30)


def calibrate(env):
    outcomes = {}
    receipt = {'kind': 'comparator_controls', 'environment': env, 'outcomes': outcomes, 'checks': {}}
    for name, (spec, sol, claim, _) in CONTROLS.items():
        started = time.monotonic()
        try:
            result = check(env['image'], spec.encode(), sol.encode(), 'probe', claim)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            result = {'status': 'unverified', 'reason': str(exc)}
        outcomes[name] = result['status']
        receipt['checks'][name] = {**result, 'sketch_sha256': cohort.digest(spec.encode()),
                                   'submission_sha256': cohort.digest(sol.encode()), 'claim': claim,
                                   'elapsed_seconds': round(time.monotonic() - started, 3)}
        if result['status'] == 'unverified':
            break
    return receipt


def require_controls(receipt, env):
    expected = {name: values[-1] for name, values in CONTROLS.items()}
    if (receipt.get('kind') != 'comparator_controls' or receipt.get('environment') != env or
            receipt.get('outcomes') != expected):
        raise ValueError('verifier calibration did not match every control and runtime identifier')


def read_entry(path):
    # The host reads source only. Reject symlinks, special files and oversized inputs.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_ENTRY:
            raise ValueError('expected a regular Spec.lean no larger than 100 MiB')
        data = stream.read(MAX_ENTRY + 1)
    if len(data) > MAX_ENTRY:
        raise ValueError('submission exceeds 100 MiB')
    data.decode('utf-8')
    return data


def verify(args):
    row = cohort.items()[args.item]
    target = config(row['declaration'], args.claim)['theorem_names'][0]
    record = {'kind': 'erdos_submission', 'item': row['id'], 'claim': args.claim, 'target': target,
              'sketch_sha256': row['sketch_sha256'], 'permitted_axioms': AXIOMS}
    challenge = cohort.trusted_sketch(row, args.upstream)
    solution = read_entry(args.submission)
    env = identity(row['dataset'])
    controls = json.loads(args.calibration.read_bytes()) if args.calibration else calibrate(env)
    require_controls(controls, env)
    start = time.monotonic()
    result = check(env['image'], challenge, solution, row['declaration'], args.claim)
    return {**record, **result, 'environment': env, 'submission_sha256': cohort.digest(solution),
            'verifier_elapsed_seconds': round(time.monotonic() - start, 3)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(required=True, dest='command')
    command.add_parser('preflight', help='report local prerequisites and Docker daemon availability')
    build = command.add_parser('build', help='build a pinned evaluator image')
    build.add_argument('--upstream', type=Path, required=True)
    controls = command.add_parser('controls', help='run real non-benchmark controls')
    for sub in (build, controls):
        sub.add_argument('--dataset', choices=cohort.DATASETS, required=True)
    candidate = command.add_parser('verify', help='check a proof or disproof, without a model call')
    candidate.add_argument('--item', required=True, choices=cohort.items())
    candidate.add_argument('--claim', required=True, choices=['proof', 'disproof'])
    candidate.add_argument('--submission', type=Path, required=True)
    candidate.add_argument('--upstream', type=Path)
    candidate.add_argument('--calibration', type=Path, help='trusted evaluator receipt for this runtime')
    args = parser.parse_args(argv)
    try:
        if args.command == 'preflight':
            report = preflight()
            print(json.dumps(report, indent=2))
            return 0 if report['docker_available'] else 2
        if args.command == 'build':
            build_image(args.dataset, args.upstream)
            result = identity(args.dataset)
        elif args.command == 'controls':
            result = calibrate(identity(args.dataset))
            try:
                require_controls(result, result['environment'])
            except ValueError as exc:
                result.update(status='unverified', reason=str(exc))
        else:
            result = verify(args)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        result = {'status': 'unverified', 'stage': args.command, 'reason': str(exc)}
        if args.command == 'verify':
            result.update(item=args.item, claim=args.claim)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    result['timestamp_utc'] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get('status') == 'unverified':
        return 2
    return 0 if result.get('status', VERIFIED) == VERIFIED else 1


if __name__ == '__main__':
    sys.exit(main())
