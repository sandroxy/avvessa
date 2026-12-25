"""Resolve repository links for standalone packages and check newly built Javadoc."""
from pathlib import Path
import posixpath
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NOTICES = 'THIRD_PARTY_NOTICES.md'


def markdown(source, metadata, locations=None):
    """Use an archive-relative path if the target ships alongside the guide."""
    locations = locations or {}
    folder = posixpath.dirname(locations.get(source, source))
    base = metadata['repository'].removesuffix('.git') + '/blob/' + metadata['version'] + '/'
    file = ROOT / source

    def link(match):
        path, fragment = match.groups()
        target = (file.parent / path).resolve()
        relative = target.relative_to(ROOT).as_posix()
        if not target.is_file():
            raise ValueError(f'Missing link in {source}: {path}')
        url = posixpath.relpath(locations[relative], folder) if relative in locations else base + relative
        return '](' + url + (fragment or '') + ')'

    return re.sub(r'\]\((?!#|\w+:)([^)#]+)(#[^)]*)?\)', link, file.read_text(encoding='utf-8'))


def check_javadoc(path, module, metadata):
    """Check only new publications. Older signed JARs have a different layout."""
    locations = {name: 'META-INF/' + name for name in ('LICENSE', NOTICES, 'plugin.json')}
    with zipfile.ZipFile(path) as archive:
        if module != 'avvessa':
            locations.update({'native/android/README.md': 'README.md', 'doc/contract.md': 'contract.md'})
            index = archive.read('index.html').decode()
            coordinate = f"{metadata['native']['android']['group']}:{module}:{metadata['version']}"
            required = ('README.md', 'contract.md', 'META-INF/plugin.json', 'META-INF/' + NOTICES)
            if coordinate not in index or any(f'href="{entry}"' not in index for entry in required):
                raise ValueError(f'Missing transport instructions for {module}')
        for source, entry in locations.items():
            if source.endswith('.md'):
                expected = markdown(source, metadata, locations).encode()
            else:
                expected = (ROOT / source).read_bytes()
            if archive.read(entry) != expected:
                raise ValueError(f'Incorrect packaged documentation in {module}: {entry}')
