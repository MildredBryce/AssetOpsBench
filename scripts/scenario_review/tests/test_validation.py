"""Synthetic controls; no industrial task bank or model calls."""
import json
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import make_smoke_task
import public_source
import validate


class PackageChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = make_smoke_task.make_task(Path(self.temp.name) / 'task')

    def mutate(self, old, new):
        p = self.root / 'task.toml'
        self.assertIn(old, p.read_text())
        p.write_text(p.read_text().replace(old, new))

    def test_native_valid_fixture(self):
        self.assertEqual(validate.inspect_task(self.root, 1)['static'], 'passed')

    def test_shared_verifier_rejected(self):
        self.mutate('environment_mode = "separate"', 'environment_mode = "shared"')
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_reference_in_agent_context_rejected(self):
        (self.root / 'environment/answer_key.txt').write_text('synthetic')
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_mismatched_proposal_rejected(self):
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 2)

    def test_unbounded_resources_rejected(self):
        self.mutate('cpus = 1', 'cpus = 99')
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_broad_artifact_scope_rejected(self):
        self.mutate('artifacts = ["/app/output"]', 'artifacts = ["/app"]')
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_symlink_rejected(self):
        (self.root / 'environment/alias').symlink_to(self.root / 'tests')
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_compose_host_socket_rejected(self):
        (self.root / 'environment/docker-compose.yaml').write_text('services:\n  main:\n    volumes:\n      - /var/run/docker.sock:/var/run/docker.sock\n')
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_ancestor_symlink_cannot_escape_source_checkout(self):
        source = Path(self.temp.name) / 'source'
        source.mkdir()
        (source / 'alias').symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            validate.inspect_task(source / 'alias', 1, source_root=source)

    def test_compose_build_cannot_read_host_checkout(self):
        (self.root / 'environment/docker-compose.yaml').write_text('services:\n  main:\n    build:\n      context: ../..\n')
        with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_compose_import_and_external_network_rejected(self):
        for text in ['include: ../../other.yaml\n', 'networks:\n  backend:\n    external: true\n']:
            (self.root / 'environment/docker-compose.yaml').write_text(text)
            with self.assertRaises(ValueError): validate.inspect_task(self.root, 1)

    def test_task_owned_volume_accepted(self):
        (self.root / 'environment/docker-compose.yaml').write_text('services:\n  main:\n    volumes:\n      - exchange:/workspace-share\nvolumes:\n  exchange: {}\n')
        self.assertEqual(validate.inspect_task(self.root, 1)['static'], 'passed')


class ResultChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.result = {'trial_name': 'synthetic', 'finished_at': '2026-01-01', 'exception_info': None,
                       'verifier_result': {'rewards': {'reward': 1}}}

    def write(self): (self.path / 'result.json').write_text(json.dumps(self.result))

    def test_valid_reward(self):
        self.write(); self.assertTrue(validate.summarize_trials(self.path, 1, 1)['passed'])

    def test_empty_job_not_a_pass(self):
        with self.assertRaises(ValueError): validate.summarize_trials(self.path, 1, 1)

    def test_missing_reward_is_not_a_failure_score(self):
        self.result['verifier_result'] = None; self.write()
        with self.assertRaises(ValueError): validate.summarize_trials(self.path, 1, 0)

    def test_infrastructure_exception_rejected(self):
        self.result['exception_info'] = {'exception_type': 'TimeoutError'}; self.write()
        with self.assertRaises(ValueError): validate.summarize_trials(self.path, 1, 1)

    def test_boolean_and_nonfinite_rewards_rejected(self):
        for value in [True, float('nan'), float('inf')]:
            self.result['verifier_result']['rewards']['reward'] = value; self.write()
            with self.assertRaises(ValueError): validate.summarize_trials(self.path, 1, 1)

    def test_malformed_reward_containers_rejected(self):
        for value in [None, [], 'reward']:
            self.result['verifier_result'] = {'rewards': value}; self.write()
            with self.assertRaises(ValueError): validate.summarize_trials(self.path, 1, 1)

    def test_noop_success_rejected(self):
        self.write()
        with self.assertRaises(ValueError): validate.summarize_trials(self.path, 1, 0)

    def test_stale_extra_trial_rejected(self):
        self.write()
        with self.assertRaises(ValueError): validate.summarize_trials(self.path, 2, 1)


class PublicGateChecks(unittest.TestCase):
    sha = 'a' * 40
    def getter(self, path):
        if '/commits/' in path: return {'sha': self.sha}
        if '/issues/' in path: return {'state': 'open', 'labels': [{'name': 'proposal-approved'}]}
        return {'private': False, 'visibility': 'public'}

    def call(self, getter=None):
        return public_source.check_source('owner/source', self.sha, 'tasks/family/task-name',
                                          'owner/runtime', 1, get=getter or self.getter)

    def test_public_approved_source(self): self.assertEqual(self.call()['sha'], self.sha)

    def test_private_source_rejected(self):
        def get(path): return {'private': True, 'visibility': 'private'}
        with self.assertRaises(ValueError): self.call(get)

    def test_unapproved_proposal_rejected(self):
        def get(path):
            return {'state': 'open', 'labels': []} if '/issues/' in path else self.getter(path)
        with self.assertRaises(ValueError): self.call(get)

    def test_ref_and_path_injection_rejected_before_network(self):
        for sha, path in [('main', 'tasks/family/task'), (self.sha, '../tasks/family/task'),
                          (self.sha, 'tasks/family/task;echo'), (self.sha, '/tasks/family/task')]:
            with self.assertRaises(ValueError):
                public_source.validate_identity('owner/source', sha, path, 'owner/runtime', 1)


class ReviewFiles(unittest.TestCase):
    def test_workflows_keep_execution_manual_and_read_only(self):
        import yaml
        root = SCRIPTS.parents[1]
        workflow = yaml.load((root / '.github/workflows/scenario-validation.yml').read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(set(workflow['on']), {'workflow_dispatch'})
        self.assertEqual(workflow['permissions'], {'contents': 'read'})
        self.assertEqual(workflow['jobs']['validate']['runs-on'], 'ubuntu-latest')
        steps = workflow['jobs']['validate']['steps']
        checkouts = [step for step in steps if step.get('uses', '').startswith('actions/checkout@')]
        self.assertEqual(len(checkouts), 2)
        self.assertTrue(all(step['with']['persist-credentials'] == 'false' for step in checkouts))
        self.assertEqual(checkouts[0]['with']['ref'], '${{ github.event.repository.default_branch }}')
        self.assertLess(next(i for i,x in enumerate(steps) if 'public_source.py' in x.get('run','')), steps.index(checkouts[1]))
        self.assertNotIn('secrets.', (root / '.github/workflows/scenario-validation.yml').read_text())
        self.assertNotIn('pull_request_target', (root / '.github/workflows/scenario-contribution-checks.yml').read_text())

    def test_rubric_is_parseable_and_has_unique_criteria(self):
        p = SCRIPTS.parents[1] / 'docs/scenario-contributions/implementation-rubric.toml'
        d = tomllib.loads(p.read_text())['criteria']
        self.assertEqual(len(d), len({c['name'] for c in d}))
        self.assertTrue(all(c['guidance'].strip() and c['description'].strip() for c in d))


if __name__ == '__main__': unittest.main()
