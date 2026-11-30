import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from evals.erdos import cohort, runtime, verify


def sample(identifier, raw):
    return {'id': identifier, 'source_path': identifier, 'source_sha256': cohort.digest(raw),
            'sketch_sha256': cohort.digest(cohort.sketch(raw))}


class ErdosCases(unittest.TestCase):
    def test_frozen_membership_and_correlated_variants(self):
        rows = list(cohort.items().values())
        self.assertEqual(len(rows), 68)
        self.assertEqual(len({r['number'] for r in rows}), 65)
        self.assertEqual([r['id'].split('.')[-1] for r in rows if r['number'] == 508],
                         ['eq5', 'eq6', 'eq7'])
        self.assertEqual([r['id'].split('.')[-1] for r in rows if r['number'] == 713], ['i', 'ii'])
        self.assertEqual({r['dataset'] for r in rows}, set(cohort.DATASETS))
        with self.assertRaises(ValueError):
            cohort.validate(rows[:-1])
        with self.assertRaises(ValueError):
            cohort.validate([*rows[:-1], rows[0]])

    def test_exposure_and_failed_preparation_leave_no_partial_cohort(self):
        raw = b'/-\nCopyright Example\n-/\n\nimport Toy\ntheorem x : True := sorry\n'
        row = sample('case1', raw)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / 'cohort'
            with patch.object(cohort, 'source', return_value=raw):
                cohort.prepare(dest, [row], None)
                self.assertEqual([p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()],
                                 ['case1/Submission/Spec.lean'])
                self.assertEqual((dest / 'case1/Submission/Spec.lean').read_bytes(),
                                 b'import Toy\ntheorem x : True := sorry\n')
                with self.assertRaises(FileExistsError):
                    cohort.prepare(dest, [row], None)
            partial = Path(tmp) / 'partial'
            with patch.object(cohort, 'source', side_effect=[raw, b'changed']):
                with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                    cohort.prepare(partial, [row, sample('case2', raw)], None)
            self.assertFalse(partial.exists())

    def test_target_and_permitted_axioms_come_from_evaluator(self):
        decl = 'Erdos713.erdos_713.parts.ii'
        self.assertEqual(verify.config(decl, 'proof')['theorem_names'], [decl])
        config = verify.config(decl, 'disproof')
        self.assertEqual(config['theorem_names'], [decl + '.disproof'])
        self.assertEqual(config['permitted_axioms'], ['propext', 'Classical.choice', 'Quot.sound'])
        self.assertEqual((config['challenge_module'], config['solution_module']), ('Challenge', 'Solution'))
        with self.assertRaises(ValueError):
            verify.config(decl, 'both')

    def test_only_real_final_exit_can_resolve_and_staging_is_isolated(self):
        solution = b'theorem claimed : True := trivial\n'
        challenge = b'theorem target : True := sorry\n'
        for exit_code, expected in [(0, 'verified'), (17, 'rejected')]:
            calls = []

            def fake_docker(args, **kwargs):
                calls.append(args)
                if args[0] == 'create':
                    self.assertIn('--network', args)
                    self.assertEqual(args[args.index('--network') + 1], 'none')
                    self.assertEqual(args[args.index('--log-driver') + 1], 'local')
                    log_options = [args[i + 1] for i, arg in enumerate(args) if arg == '--log-opt']
                    self.assertCountEqual(log_options, ['max-size=1m', 'max-file=1', 'compress=false'])
                    return 'container-id'
                if args[0] == 'inspect':
                    return json.dumps({'ExitCode': exit_code, 'OOMKilled': False, 'Running': False})
                if args[0] == 'cp' and args[1].startswith('container-id:'):
                    Path(args[2]).write_text(f'exit {exit_code}\n')
                elif args[0] == 'cp':
                    staged = Path(args[1])
                    self.assertEqual({p.name for p in staged.iterdir()},
                                     {'Challenge.lean', 'Solution.lean', 'config.json', 'runtime.py', 'state'})
                    self.assertEqual((staged / 'state' / 'progress').read_text(), 'pending\n')
                    self.assertEqual((staged / 'Challenge.lean').read_bytes(), challenge)
                    self.assertEqual((staged / 'Solution.lean').read_bytes(), solution)
                    self.assertEqual(json.loads((staged / 'config.json').read_bytes()),
                                     verify.config('target', 'disproof'))
                return str(exit_code) if args[0] == 'wait' else ''

            with patch.object(verify, 'docker', side_effect=fake_docker):
                actual = verify.check('sha256:' + 'a' * 64, challenge, solution, 'target', 'disproof')
            self.assertEqual(actual['status'], expected)
            self.assertEqual(actual['comparator_exit'], exit_code)
            self.assertEqual(calls[-1], ['rm', '-f', 'container-id'])

    def test_exec_failure_does_not_publish_start_and_actual_child_exit_survives(self):
        with tempfile.TemporaryDirectory() as tmp:
            progress = Path(tmp) / 'progress'
            progress.write_text('pending\n', encoding='ascii')
            with self.assertRaises(FileNotFoundError):
                runtime.run_comparator([str(Path(tmp) / 'missing')], progress)
            self.assertEqual(progress.read_text(), 'pending\n')
            for code in (0, 17):
                self.assertEqual(runtime.run_comparator([sys.executable, '-c', f'raise SystemExit({code})'],
                                                        progress), code)
                self.assertEqual(progress.read_text(), f'exit {code}\n')
            signal_child = 'import os, signal; os.kill(os.getpid(), signal.SIGTERM)'
            self.assertEqual(runtime.run_comparator([sys.executable, '-c', signal_child], progress), 143)
            self.assertEqual(progress.read_text(), 'exit -15\n')

    def test_docker_start_failure_preserves_bounded_stderr_and_daemon_state_before_cleanup(self):
        operations = []
        state = {'Status': 'created', 'Error': 'y' * 2500 + ' daemon detail',
                 'ExitCode': 128, 'OOMKilled': False, 'Running': False}

        def client(args, **kwargs):
            op = args[1]
            operations.append(op)
            if op == 'start':
                return subprocess.CompletedProcess(args, 1, b'', b'x' * 2500 + b' startup detail')
            if op == 'inspect':
                return subprocess.CompletedProcess(args, 0, json.dumps(state).encode(), b'')
            if op == 'rm':
                return subprocess.CompletedProcess(args, 1, b'', b'cleanup detail')
            return subprocess.CompletedProcess(args, 0, b'id' if op == 'create' else b'', b'')

        with patch.object(verify.subprocess, 'run', side_effect=client):
            result = verify.check('image', b'challenge', b'solution', 'probe', 'proof')
        self.assertEqual(operations, ['create', 'cp', 'start', 'inspect', 'rm'])
        self.assertEqual(result['status'], 'unverified')
        self.assertEqual(result['docker_start_exit'], 1)
        self.assertTrue(result['docker_start_stderr'].endswith('startup detail'))
        self.assertLessEqual(len(result['docker_start_stderr']), 2000)
        self.assertTrue(result['docker_state']['error'].endswith('daemon detail'))
        self.assertLessEqual(len(result['docker_state']['error']), 2000)
        self.assertEqual(result['docker_state']['status'], 'created')
        self.assertIn('cleanup detail', result['docker_cleanup_error'])

    def test_launcher_failure_and_comparator_resource_failure_have_distinct_receipts(self):
        normal = {'ExitCode': 0, 'OOMKilled': False, 'Running': False}
        oom = {'ExitCode': 137, 'OOMKilled': True, 'Running': False}
        for state, daemon, deadline, expected in [
            ('pending', dict(normal, ExitCode=17), False, 'unverified'),
            ('pending', oom, True, 'unverified'),
            ('started', oom, False, 'rejected'),
            ('started', oom, True, 'comparator_timeout'),
            ('started', normal, False, 'unverified'),
            ('exit -9', oom, False, 'rejected'),
            ('exit 0', dict(normal, ExitCode=1), False, 'unverified'),
        ]:
            with self.subTest(state=state, daemon=daemon, deadline=deadline):
                result = verify.outcome(state, daemon, deadline)
                self.assertEqual(result['status'], expected)
                self.assertEqual(result['container_exit'], daemon['ExitCode'])
                self.assertEqual(result['docker_oom_killed'], daemon['OOMKilled'])
                recorded = int(state[5:]) if state.startswith('exit ') else None
                self.assertEqual(result['comparator_exit'], recorded)

    def test_calibration_rejects_missing_controls_different_host_or_failed_setup(self):
        env = {'dataset': 'erdos', 'image': 'image-A', 'docker_host_sha256': 'host-A'}
        with patch.object(verify, 'check', side_effect=[
                {'status': values[-1]} for values in verify.CONTROLS.values()]):
            receipt = verify.calibrate(env)
        verify.require_controls(receipt, env)
        self.assertEqual(set(receipt['checks']), set(verify.CONTROLS))
        with self.assertRaises(ValueError):
            verify.require_controls(receipt, dict(env, docker_host_sha256='host-B'))
        with self.assertRaises(ValueError):
            verify.require_controls(dict(receipt, outcomes={'proof': 'verified'}), env)
        with patch.object(verify, 'check', side_effect=RuntimeError('Landlock unavailable')):
            failed = verify.calibrate(env)
        self.assertEqual(failed['outcomes'], {'proof': 'unverified'})
        with self.assertRaises(ValueError):
            verify.require_controls(failed, env)

    def test_binary_symlinks_and_fifo_are_never_passed_to_lean(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'Spec.lean'
            source.write_bytes(b'\xff')
            with self.assertRaises(UnicodeDecodeError):
                verify.read_entry(source)
            source.write_bytes(b'valid UTF-8')
            self.assertEqual(verify.read_entry(source), b'valid UTF-8')
            link = Path(tmp) / 'link'
            link.symlink_to(source)
            with self.assertRaises(OSError):
                verify.read_entry(link)
            fifo = Path(tmp) / 'fifo'
            os.mkfifo(fifo)
            with self.assertRaises(ValueError):
                verify.read_entry(fifo)

    def test_docker_absence_is_unverified_and_does_not_create_a_score(self):
        with patch.object(verify.shutil, 'which', return_value=None):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(verify.main(['preflight']), 2)
        self.assertFalse(json.loads(out.getvalue())['docker_available'])
        with patch.object(verify, 'docker', side_effect=FileNotFoundError('docker')):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(verify.main(['controls', '--dataset', 'erdos']), 2)
        self.assertEqual(json.loads(out.getvalue())['status'], 'unverified')

    def test_malformed_delivered_source_and_missing_file_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'Spec.lean'
            args = SimpleNamespace(item='Erdos1.erdos_1', claim='proof', submission=source, upstream=None)
            with patch.object(cohort, 'trusted_sketch', return_value=b'trusted'), patch.object(verify, 'identity') as env:
                with self.assertRaises(FileNotFoundError):
                    verify.verify(args)
                source.write_bytes(b'\xff')
                self.assertEqual(verify.verify(args)['status'], 'invalid_submission')
                env.assert_not_called()


if __name__ == '__main__':
    unittest.main()
