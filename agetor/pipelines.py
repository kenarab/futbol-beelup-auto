#!/usr/bin/env python3
"""Install and verify immutable named pipeline versions through Agetor CLI."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from setup import ROOT, cli, desired_profiles, differences, git, inspect


def definitions(profiles):
    result = {}
    for path in sorted((ROOT / 'agetor/pipelines').glob('*.json')):
        pipeline = json.loads(path.read_text())
        for step in pipeline['graph']['steps']:
            name = step.pop('profileName')
            profile = profiles.get(name.casefold())
            if not profile:
                raise ValueError('Missing profile: ' + name)
            step['agentProfileId'] = profile['id']
        result[path.stem] = pipeline
    return result


def changed(actual, expected):
    return [k for k in ('name', 'description', 'maxSteps', 'graph') if actual.get(k) != expected[k]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['plan', 'apply', 'verify', 'task'])
    parser.add_argument('--workflow', choices=['routine', 'design'])
    parser.add_argument('--title')
    parser.add_argument('--prompt-file')
    args = parser.parse_args()
    try:
        config, desired = desired_profiles()
        profiles = inspect(config, desired)
        for p in desired.values():
            actual = profiles.get(p['name'].casefold())
            if actual is None or differences(actual, p):
                raise ValueError('Profiles missing or drifted; use setup.py plan/apply first.')
        expected = definitions(profiles)
        existing = {p['name']: p for p in cli('pipeline', 'list')}
        plan = [{'workflow': key, 'name': p['name'], 'action': 'create' if p['name'] not in existing else
                 'drift' if changed(existing[p['name']], p) else 'unchanged'} for key, p in expected.items()]
        if args.command in ('apply', 'task') and any(row['action'] == 'drift' for row in plan):
            raise ValueError('Existing pipeline differs. Preserve it; review changes and give the tracked definition a new versioned name.')
        if args.command == 'apply':
            for row in plan:
                if row['action'] != 'create':
                    continue
                p = expected[row['workflow']]
                with tempfile.TemporaryDirectory(prefix='futbol-beelup-pipeline-') as directory:
                    file = Path(directory) / 'pipeline.json'
                    file.write_text(json.dumps(p))
                    stored = cli('pipeline', 'import', str(file))
                    if stored.get('warnings') or changed(stored, p):
                        raise ValueError('Imported pipeline differs or has warnings: ' + p['name'])
        elif args.command == 'task':
            if not args.workflow or not args.title or not args.prompt_file:
                parser.error('task requires --workflow, --title, and --prompt-file')
            if any(row['action'] != 'unchanged' for row in plan):
                raise ValueError('Install and verify pipelines first.')
            if git('status', '--porcelain'):
                raise ValueError('A reproducible task requires a clean committed tree.')
            prompt = Path(args.prompt_file).resolve().read_text().strip()
            if not prompt:
                raise ValueError('Task contract is empty.')
            sha = git('rev-parse', 'HEAD')
            with tempfile.TemporaryDirectory(prefix='futbol-beelup-goal-') as directory:
                file = Path(directory) / 'goal.md'
                file.write_text('Base commit: ' + sha + '\n\n' + prompt)
                result = cli('add', '--pipeline', expected[args.workflow]['name'], '--title', args.title,
                             '--workdir', str(ROOT), '--isolation', 'worktree', '--base-ref', sha,
                             '--prompt-file', str(file))
            print(json.dumps(result, indent=2))
            return 0
        print(json.dumps(plan, indent=2))
        return int(args.command == 'verify' and any(row['action'] != 'unchanged' for row in plan))
    except (ValueError, OSError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
