"""Exécute les scripts inline des templates Azure contre un dépôt git local jetable."""
import os
import pathlib
import re
import subprocess
import tempfile
import unittest

from ruamel.yaml import YAML

AZURE = pathlib.Path(__file__).resolve().parents[2] / 'azure-pipelines'
JOBS = AZURE / 'jobs'


def step(template, display_name):
    doc = YAML(typ='safe').load((JOBS / template).read_text(encoding='utf-8'))

    def find(node):
        if isinstance(node, dict):
            if node.get('displayName') == display_name:
                return node
            node = list(node.values())
        if isinstance(node, list):
            for item in node:
                found = find(item)
                if found:
                    return found

    return find(doc)


def script(template, display_name, values):
    body = step(template, display_name)['bash']
    for macro, value in values.items():
        body = body.replace(macro, value)
    return body


class VersionCollision(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.env = dict(os.environ, HOME=tmp.name, GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='ci', GIT_AUTHOR_EMAIL='ci@example.com',
                        GIT_COMMITTER_NAME='ci', GIT_COMMITTER_EMAIL='ci@example.com')
        self.git(self.root, 'init', '-q', '--bare', '-b', 'master', 'origin.git')
        self.origin = self.root / 'origin.git'
        dev = self.clone('dev')
        self.commit(dev, 'init', {'cicd.json': '{"version": "1.0.0"}\n', 'app.csproj': '<V>1.0.0</V>\n'})

    def git(self, cwd, *args):
        return subprocess.run(['git', *args], cwd=cwd, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def clone(self, name, *args):
        self.git(self.root, 'clone', '-q', *args, self.origin.as_uri(), name)
        return self.root / name

    def commit(self, repo, message, files, push=True):
        for name, content in files.items():
            (repo / name).write_text(content)
        self.git(repo, 'add', '-A')
        self.git(repo, 'commit', '-qm', message)
        if push:
            self.git(repo, 'push', '-q', 'origin', 'HEAD:master')

    def merge(self, files, message='merge'):
        dev = self.root / 'dev'
        self.git(dev, 'pull', '-q', '--rebase', 'origin', 'master')
        self.commit(dev, message, files)

    def bash(self, repo, body):
        return subprocess.run(['bash', '-c', body], cwd=repo, env=self.env, capture_output=True, text=True)

    def reserve(self, repo, version):
        run = self.bash(repo, script('json_semantic_version.yml', 'Reserve version tag', {
            '$(releaseVersion)': version, '$(Build.SourceBranchName)': 'master', '$(gitflow.versionSuffix)': ''}))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        return run.stdout.split('variable=releaseVersion;]')[1].split()[0]

    def finalize(self, repo, version, files=None):
        files = files or {'cicd.json': f'{{"version": "{version}"}}\n', 'app.csproj': f'<V>{version}</V>\n'}
        self.commit(repo, f'***NO_CI*** Set release version to {version}', files, push=False)
        return self.bash(repo, script('finalisation.yml', 'Push version commit', {
            '$(Build.SourceBranch)': 'refs/heads/master', '${{ parameters.jsonFile }}': 'cicd.json'}))

    def show(self, ref):
        return self.git(self.origin, 'show', ref)

    def test_tag_of_another_commit_gives_next_version(self):
        first = self.clone('a')
        self.assertEqual(self.reserve(first, '1.0.1'), '1.0.1')
        self.merge({'x': '1'})
        second = self.clone('b')
        self.assertEqual(self.reserve(second, '1.0.1'), '1.0.2')
        self.assertEqual(self.git(self.origin, 'rev-parse', 'master-1.0.1'), self.git(first, 'rev-parse', 'HEAD'))
        self.assertEqual(self.git(self.origin, 'rev-parse', 'master-1.0.2'), self.git(second, 'rev-parse', 'HEAD'))

    def test_rerun_of_same_commit_keeps_version(self):
        repo = self.clone('a')
        self.reserve(repo, '1.0.1')
        self.assertEqual(self.reserve(repo, '1.0.1'), '1.0.1')

    def test_annotated_tag_on_same_commit_keeps_version(self):
        repo = self.clone('a')
        self.git(repo, 'tag', '-a', 'master-1.0.1', '-m', 'x')
        self.git(repo, 'push', '-q', 'origin', 'master-1.0.1')
        self.assertEqual(self.reserve(repo, '1.0.1'), '1.0.1')
        self.assertEqual(self.git(self.origin, 'tag'), 'master-1.0.1')

    def test_annotated_tag_on_same_commit_after_a_skip_publishes_the_new_version(self):
        self.reserve(self.clone('a'), '1.0.1')
        self.merge({'x': '1'})
        repo = self.clone('b')
        self.git(repo, 'tag', '-a', 'master-1.0.2', '-m', 'x')
        self.git(repo, 'push', '-q', 'origin', 'master-1.0.2')
        self.assertEqual(self.reserve(repo, '1.0.1'), '1.0.2')

    def test_rerun_of_failed_build_takes_the_same_version_again(self):
        self.reserve(self.clone('a'), '1.0.1')
        self.merge({'x': '1'})
        failed = self.clone('b')
        self.assertEqual(self.reserve(failed, '1.0.1'), '1.0.2')
        self.merge({'x': '2'})
        self.assertEqual(self.reserve(self.clone('c'), '1.0.1'), '1.0.3')
        rerun = self.clone('rerun')
        self.git(rerun, 'checkout', '-q', self.git(failed, 'rev-parse', 'HEAD'))
        self.assertEqual(self.reserve(rerun, '1.0.1'), '1.0.2')

    def test_refused_tag_push_fails(self):
        repo = self.clone('a')
        hook = self.origin / 'hooks' / 'pre-receive'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        run = self.bash(repo, script('json_semantic_version.yml', 'Reserve version tag', {
            '$(releaseVersion)': '1.0.1', '$(Build.SourceBranchName)': 'master', '$(gitflow.versionSuffix)': ''}))
        self.assertEqual(run.returncode, 1)
        self.assertIn('Create tag', run.stdout)

    def test_master_moved_during_build(self):
        build = self.clone('a', '--depth', '1')
        self.merge({'x': '1'})
        run = self.finalize(build, '1.0.1')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(self.show('master:x'), '1')
        self.assertIn('1.0.1', self.show('master:cicd.json'))
        self.assertEqual(self.git(self.origin, 'log', '--format=%s', '-2', 'master').splitlines(),
                         ['***NO_CI*** Set release version to 1.0.1', 'merge'])

    def test_older_version_commit_on_head_is_replaced(self):
        build = self.clone('a')
        self.merge({'cicd.json': '{"version": "1.0.1"}\n', 'app.csproj': '<V>1.0.1</V>\n'}, '***NO_CI*** 1.0.1')
        run = self.finalize(build, '1.0.2')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('1.0.2', self.show('master:cicd.json'))
        self.assertIn('1.0.2', self.show('master:app.csproj'))

    def test_newer_version_on_head_is_not_downgraded(self):
        build = self.clone('a')
        self.merge({'cicd.json': '{"version": "1.0.10"}\n'}, '***NO_CI*** 1.0.10')
        head = self.git(self.origin, 'rev-parse', 'master')
        run = self.finalize(build, '1.0.9')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'master'), head)

    def test_human_change_in_conflict_is_not_overwritten(self):
        build = self.clone('a')
        self.merge({'app.csproj': '<V>human</V>\n'})
        head = self.git(self.origin, 'rev-parse', 'master')
        run = self.finalize(build, '1.0.1')
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertEqual(self.git(self.origin, 'rev-parse', 'master'), head)

    def test_gives_up_after_five_rejections(self):
        build = self.clone('a')
        hook = self.root / 'a' / '.git' / 'hooks' / 'pre-push'
        # La branche avance juste avant chaque push.
        hook.write_text('#!/bin/sh\ncd ../dev && unset GIT_DIR && git commit -q --allow-empty -m race && git push -q origin HEAD:master\n')
        hook.chmod(0o755)
        run = self.finalize(build, '1.0.1')
        self.assertEqual(run.returncode, 1)
        self.assertEqual(run.stdout.count('Push rejeté'), 5)


class NoTagOutsideMainBranch(unittest.TestCase):
    def should_tag(self, flow, ref, reason):
        doc = YAML(typ='safe').load((AZURE / 'steps' / 'resolve_gitflow_context.yml').read_text(encoding='utf-8'))
        body = doc['steps'][0]['bash']
        for macro, value in {'$(Build.SourceBranchName)': ref.rsplit('/', 1)[-1], '$(Build.SourceBranch)': ref, '$(Build.Reason)': reason,
                             '${{ parameters.gitFlowType }}': flow, '${{ parameters.versioningStrategy }}': 'semver'}.items():
            body = body.replace(macro, value)
        body = re.sub(r'\$\{\{ parameters\.\w+ \}\}', 'patch', body)
        out = subprocess.run(['bash', '-c', body], check=True, capture_output=True, text=True).stdout
        return out.split('variable=shouldTag;isOutput=true]')[1].split()[0]

    def test_pull_requests_and_tmp_branches_never_tag(self):
        cases = [('refs/pull/12/merge', 'PullRequest'), ('refs/pull/12/merge', 'Manual'), ('refs/heads/tmp/st-87', 'Manual'),
                 ('refs/heads/tmp/master', 'Manual'), ('refs/heads/tmp/x/main', 'IndividualCI')]
        for flow in ('trunk-based', 'github-flow', 'gitflow', 'gitlab-flow'):
            for ref, reason in cases:
                with self.subTest(flow=flow, ref=ref, reason=reason):
                    self.assertEqual(self.should_tag(flow, ref, reason), 'false')

    def test_master_tags(self):
        self.assertEqual(self.should_tag('trunk-based', 'refs/heads/master', 'IndividualCI'), 'true')

    def test_reservation_only_runs_when_should_tag(self):
        self.assertIn("eq(variables['gitflow.shouldTag'], 'true')", step('json_semantic_version.yml', 'Reserve version tag')['condition'])


if __name__ == '__main__':
    unittest.main()
