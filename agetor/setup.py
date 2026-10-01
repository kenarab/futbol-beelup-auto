#!/usr/bin/env python3
"""Compile portable roles into Agetor profiles and create pinned, unstarted tasks."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ('name', 'harness', 'model', 'effort', 'mode', 'fast', 'maxMode', 'instructions', 'skills')


def desired_profiles(root=ROOT):
    manifest = json.loads((root / '.agents/manifest.json').read_text())
    config = json.loads((root / 'agetor/profiles.json').read_text())
    if config['schema_version'] != 1:
        raise ValueError('Unsupported setup schema.')
    ai_roles = {r for r, v in manifest['agents'].items() if v['execution'] == 'ai'}
    if set(config['profiles']) != ai_roles:
        raise ValueError('Configure exactly the AI roles; executor remains script-only.')
    profiles = {}
    for role, settings in config['profiles'].items():
        spec = manifest['agents'][role]
        mode = 'ask' if spec['access'] == 'read-only' else 'auto'
        if settings['harness'] != 'codex' or settings['mode'] != mode:
            raise ValueError('This adapter requires Codex with role-appropriate ask/auto modes.')
        sections = ['Futbol Beelup role snapshot. Source labels are repository-relative; embedded document links resolve from their labeled source files.\n'
                    'Operate in the task worktree and apply only this role. Read the task contract first.\n'
                    'Do not publish or push unless explicitly authorized by the task.']
        paths = manifest['shared_instructions'] + [spec['instructions']] + spec['skills']
        for name in paths:
            path = (root / name).resolve()
            if root.resolve() not in path.parents or not path.is_file():
                raise ValueError('Source must be a repository file: ' + name)
            content = path.read_text()
            digest = hashlib.sha256(content.encode()).hexdigest()
            sections.append('\nSource: ' + name + '\nSHA-256: ' + digest + '\n\n' + content)
        instructions = '\n'.join(sections).strip()
        if len(instructions) > 20000:
            raise ValueError('Instructions exceed Agetor limit: ' + role)
        profiles[role] = dict(settings, fast=False, maxMode=False, instructions=instructions,
                              skills=[Path(p).parent.name for p in spec['skills']])
    names = [p['name'].casefold() for p in profiles.values()]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate profile names.')
    return config, profiles


def cli(*args):
    result = subprocess.run([sys.executable, str(ROOT / 'agetor/cli.py'), *args, '--json'],
                            cwd=ROOT, capture_output=True, text=True)
    if result.returncode:
        raise ValueError('Agetor failed: ' + ' '.join(args[:2]) + '\n' + result.stderr.strip())
    return json.loads(result.stdout)


def differences(actual, expected):
    return [key for key in FIELDS if actual.get(key) != expected[key]]


def inspect(config, desired):
    if cli('info').get('version') != config['expected_core_version']:
        raise ValueError('Core version differs; review and update profiles.json before proceeding.')
    harnesses = cli('harness', 'list')
    for profile in desired.values():
        h = next((x for x in harnesses['harnesses'] if x['id'] == profile['harness']), None)
        s = next((x for x in harnesses['statuses'] if x['harnessId'] == profile['harness']), None)
        if not h or not h['enabled'] or h['kind'] != 'codex' or not s or not s['available']:
            raise ValueError('Required Codex harness is not enabled and available.')
        if s.get('loggedIn') is False:
            raise ValueError('Required harness reports logged out.')
    return {p['name'].casefold(): p for p in cli('profile', 'list')}


def synchronize(desired, existing, apply=False, update=False):
    plan = []
    for role, profile in desired.items():
        old = existing.get(profile['name'].casefold())
        changed = differences(old, profile) if old else []
        action = 'create' if old is None else 'update' if changed else 'unchanged'
        plan.append({'role': role, 'name': profile['name'], 'action': action, 'changed_fields': changed})
    # Check all conflicts before any mutations; rerun safely after a partial failure.
    if apply and not update and any(p['action'] == 'update' for p in plan):
        raise ValueError('Existing profiles differ; inspect plan, then use apply --update explicitly.')
    if not apply:
        return plan
    for item in plan:
        if item['action'] == 'unchanged':
            continue
        profile = desired[item['role']]
        old = existing.get(profile['name'].casefold())
        with tempfile.TemporaryDirectory(prefix='futbol-beelup-profile-') as directory:
            path = Path(directory) / 'instructions.md'
            path.write_text(profile['instructions'])
            args = ['profile', 'add' if old is None else 'edit', profile['name'] if old is None else old['id'],
                    '--harness', profile['harness'], '--model', profile['model'], '--effort', profile['effort'],
                    '--mode', profile['mode'], '--instructions-file', str(path)]
            if old is not None:
                args += ['--name', profile['name'], '--clear-skills', '--no-fast', '--no-max-mode']
            for skill in profile['skills']:
                args += ['--skill', skill]
            result = cli(*args)
            if differences(result, profile):
                raise ValueError('Stored profile differs: ' + profile['name'])
    return plan


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def create_task(args, desired, existing):
    profile = desired[args.role]
    live = existing.get(profile['name'].casefold())
    if not live or differences(live, profile):
        raise ValueError('Profile missing or stale; run plan/apply before creating a task.')
    if git('status', '--porcelain'):
        raise ValueError('Commit or set aside changes before creating a reproducible task.')
    sha = git('rev-parse', 'HEAD')
    contract = Path(args.prompt_file).resolve().read_text().strip()
    if not contract:
        raise ValueError('Task contract is empty.')
    digest = hashlib.sha256(profile['instructions'].encode()).hexdigest()
    prompt = 'Base commit: ' + sha + '\nProfile instructions SHA-256: ' + digest + '\n\n' + contract
    with tempfile.TemporaryDirectory(prefix='futbol-beelup-task-') as directory:
        path = Path(directory) / 'task.md'
        path.write_text(prompt)
        return cli('add', '--title', args.title, '--profile', profile['name'], '--workdir', str(ROOT),
                   '--isolation', 'worktree', '--base-ref', sha, '--prompt-file', str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('plan', help='Show changes without writing to Agetor.')
    apply = sub.add_parser('apply', help='Create missing profiles; reject drift by default.')
    apply.add_argument('--update', action='store_true', help='Update differing project profiles explicitly.')
    sub.add_parser('verify', help='Fail on missing profiles or drift.')
    task = sub.add_parser('task', help='Create an unstarted task pinned to clean HEAD.')
    task.add_argument('--role', choices=['planner', 'video', 'implementer', 'reviewer'], required=True)
    task.add_argument('--title', required=True)
    task.add_argument('--prompt-file', required=True)
    args = parser.parse_args()
    try:
        config, desired = desired_profiles()
        existing = inspect(config, desired)
        if args.command == 'task':
            result = create_task(args, desired, existing)
        else:
            result = synchronize(desired, existing, args.command == 'apply', getattr(args, 'update', False))
            if args.command == 'verify' and any(x['action'] != 'unchanged' for x in result):
                print(json.dumps(result, indent=2))
                return 1
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
