import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

PROJECTS = ('pochitushki', 'krill', 'guild', 'devdeck', 'revust', 'pacer')
START = '<!-- releases:start -->'
END = '<!-- releases:end -->'


def latest(project):
    endpoint = f'repos/proshik/{project}/releases/latest'
    release = json.loads(subprocess.check_output(['gh', 'api', endpoint], timeout=30))
    tag = release['tag_name']
    if release['draft'] is not False or release['prerelease'] is not False or not tag:
        raise ValueError(f'Expected a stable release for {project}')

    published = datetime.strptime(release['published_at'], '%Y-%m-%dT%H:%M:%S%z')
    utc = published.astimezone(timezone.utc)
    label = re.sub(r'([\\`*_\[\]<>])', r'\\\1', tag)
    url = f'https://github.com/proshik/{project}/releases/tag/{quote(tag, safe="")}'
    return utc, f'- {utc:%b} {utc.day}, {utc.year}　[{project} {label}]({url})\n'


def update(readme):
    original = readme.read_bytes().decode('utf-8')
    lines = original.splitlines(keepends=True)
    markers = [line.rstrip('\r\n') for line in lines]
    if markers.count(START) != 1 or markers.count(END) != 1:
        raise ValueError('Expected exactly one pair of release markers')
    start, end = markers.index(START), markers.index(END)
    if start >= end:
        raise ValueError('Release markers out of order')

    releases = sorted(map(latest, PROJECTS), reverse=True)
    lines[start + 1:end] = [line for _, line in releases]
    updated = ''.join(lines)
    if updated != original:
        readme.write_bytes(updated.encode('utf-8'))


if __name__ == '__main__':
    update(Path('README.md'))
