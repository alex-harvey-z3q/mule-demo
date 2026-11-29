"""Local source, package and simulated promotion checks; no external deployment."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('demo_platform', ROOT / 'scripts/platform.py')
platform = importlib.util.module_from_spec(spec)
spec.loader.exec_module(platform)


def source():
    paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], text=True).splitlines()
    for name in paths:
        path = ROOT / name
        if not path.is_file():
            continue
        text = path.read_text()
        if path.suffix == '.xml':
            ET.parse(path)
        if path.suffix == '.md':
            for link in re.findall(r'\]\(([^)]+)\)', text):
                if '://' not in link and not (path.parent / link.split('#')[0]).exists():
                    raise ValueError('Broken local documentation link: ' + link)
    print('XML and documentation-link checks passed')


def delivery(tests):
    ns = {'m': 'http://maven.apache.org/POM/4.0.0'}
    version = ET.parse('pom.xml').getroot().find('m:version', ns).text
    repo = Path('demo-exchange')
    with_env = {'GITHUB_RUN_ID': 'local-tests' if tests else 'local-skip', 'GITHUB_REPOSITORY': 'local', 'DEMO_TOKEN': 'inert-local-demo', 'GITHUB_STEP_SUMMARY': ''}
    os.environ.update(with_env)
    manifest = platform.manifest(repo, version, tests)
    _, jar = platform.select(repo, version, with_env['GITHUB_RUN_ID'])
    with zipfile.ZipFile(jar) as archive:
        resources = [n for n in archive.namelist() if n.endswith('/catalogue.json') or n == 'catalogue.json']
        assert len(resources) == 1, 'Expected catalogue data in built JAR'
        products = json.loads(archive.read(resources[0]))
        assert {p['category'] for p in products} == {'electronics', 'home'}
        embedded = [n for n in archive.namelist() if n.endswith('pom.xml') and platform.ARTIFACT in n]
        assert embedded, 'Expected embedded application POM'
        for name in embedded:
            assert b'Synthetic product catalogue' in archive.read(name)
    receipts = [platform.deploy(repo, version, env, with_env['GITHUB_RUN_ID'], True) for env in ['DEV', 'SIT', 'UAT', 'PROD']]
    assert all(r['jar_sha256'] == manifest['jar_sha256'] and r['pom_sha256'] == manifest['pom_sha256'] and not r['rebuilt'] and r['smoke_checks'] == 3 for r in receipts)
    replay = platform.deploy(repo, version, 'UAT', with_env['GITHUB_RUN_ID'], True)
    assert replay['jar_sha256'] == manifest['jar_sha256'] and not replay['rebuilt']
    print('Local publication, package content, MUnit evidence and promotion checks passed')


if __name__ == '__main__':
    os.chdir(ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('check', choices=['source', 'delivery'])
    parser.add_argument('--tests', choices=['true', 'false'], default='false')
    args = parser.parse_args()
    source() if args.check == 'source' else delivery(args.tests == 'true')
