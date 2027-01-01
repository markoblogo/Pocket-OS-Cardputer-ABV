"""Publish selected prepared media from one reviewed Virtual SD generation."""
import json
import re

import abvx_companion as core
import virtual_library
import wifi_books as media
from wifi_sync import sha

INDEX = 'INDEX.TXT'
EXT = {'video': '.PAV', 'gallery': '.JPG'}


def parse(section, data):
    video = section == 'video'
    groups = {'': []}
    group = ''
    count = boots = 0
    lines = data.decode('ascii').splitlines()
    for line in lines:
        if not re.fullmatch(r'[ -~]{10,79}', line):
            raise ValueError('Invalid media catalog row')
        if video:
            kind, key, title = line.split('|', 2)
            if kind not in ('F','B','V') or not re.fullmatch('[A-F0-9]{8}', key):
                raise ValueError('Invalid video row')
        else:
            key, title = line.split('|', 1)
            kind = 'F' if key == '@ALBUM@@' else 'J'
            if kind == 'J':
                dimensions, title = title.split('|', 1)
                if not re.fullmatch('[A-F0-9]{8}', key) or not re.fullmatch('[0-9]{1,3}x[0-9]{1,3}', dimensions):
                    raise ValueError('Invalid photo row')
                w, h = map(int, dimensions.split('x'))
                if not (0 < w <= 960 and 0 < h <= 540):
                    raise ValueError('Invalid photo dimensions')
        if not title.strip():
            raise ValueError('Missing media title')
        if kind == 'F':
            if title in groups:
                raise ValueError('Ambiguous folder name')
            group = title
            groups[group] = []
        else:
            if kind == 'B':
                boots += 1
                if group or boots > 1:
                    raise ValueError('Invalid startup video')
                key = None  # never select or replace the boot entry
            else:
                count += 1
            if any(row[0] == key for row in groups[group]):
                raise ValueError('Duplicate media row')
            groups[group].append((key, line, title))
    if len(groups)>33 or count>(64 if video else 128) or len(lines)>(96 if video else 160):
        raise ValueError('Catalog full. Organize the library with the card reader.')
    return groups


def merge(section, remote, local, keys):
    # Fill existing selected slots in source order. A title-only edit
    # must not move a single selection past unrelated tracks.
    result = {}
    for group in dict.fromkeys([*remote, *local]):
        incoming = iter(r for r in local.get(group, ()) if r[0] in keys)
        rows = []
        for old in remote.get(group, ()):
            row = next(incoming, None) if old[0] in keys else old
            if row:
                rows.append(row)
        rows.extend(incoming)
        if rows or group == '' or remote.get(group) == []:
            result[group] = rows
    lines = []
    number = 0
    for group, rows in result.items():
        if group:
            number += 1
            lines.append((f'F|{number:08X}|' if section=='video' else '@ALBUM@@|') + group)
        lines.extend(row[1] for row in rows)
    data = ('\n'.join(lines)+'\n').encode('ascii')
    parse(section, data)
    return data


def inspect(link, section):
    if section not in EXT:
        raise ValueError('Unknown media section')
    folder = virtual_library.current(virtual_library.HOME)
    if not folder:
        raise ValueError('Update Virtual SD first.')
    root = folder/'sd'/section
    manifest = {f['path']:f['sha256'] for f in json.loads((folder/'media.json').read_text())['files']}
    def expected(name):
        path = root/name
        digest = manifest.get(section+'/'+name, '')
        if root.is_symlink() or path.is_symlink() or not path.is_file() or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('Missing prepared media. Update Virtual SD first.')
        return digest
    base = expected(INDEX)
    raw = (root/INDEX).read_bytes()
    if sha(raw) != base:
        raise ValueError('Virtual SD changed. Refresh first.')
    local = parse(section, raw)
    info, sizes, old = media.inventory(link, section)
    if info.get('resume') != '1':
        raise ValueError('Update ADV firmware first.')
    remote = parse(section, old)
    labels = {}
    for group, rows in local.items():
        for key, _, title in rows:
            if key:
                labels.setdefault(key, []).append((group or 'Root')+' / '+title)
    items, skipped = [], []
    for key, titles in labels.items():
        name = key+EXT[section]
        digest = expected(name)
        size = (root/name).stat().st_size
        if not digest.startswith(key.lower()) or size <= 0:
            raise ValueError('Invalid prepared file')
        if size > media.MAX_TRACK:
            skipped.append(titles[0])
            continue
        if name in sizes and sizes[name] != size:
            raise ValueError('File conflict on SD. Original retained.')
        previous = [g or 'Root' for g,rows in remote.items() if any(r[0]==key for r in rows)]
        items.append(dict(id=digest, name=name, size=0 if name in sizes else size,
                          title=' + '.join(titles), previous=previous))
    plan = dict(section=section, generation=folder.name, local=base, device=info['device_id'],
                base=sha(old), exists=INDEX in sizes, free=int(info['free']), sd=True,
                visual=items, skipped=skipped)
    return plan, root, sizes, remote, local


def preview(link, section):
    return inspect(link, section)[0]


def apply(link, plan, selected, report=print):
    section = plan['section']
    with media.batch(link):
        fresh, root, sizes, remote, local = inspect(link, section)
        if fresh != dict(plan, free=fresh['free']):
            raise ValueError('Device or library changed. Preview again.')
        chosen = [i for i in fresh['visual'] if i['id'] in selected]
        if not chosen or len(chosen) != len(selected):
            raise ValueError('Select items from preview')
        catalog = merge(section, remote, local, {i['name'][:8] for i in chosen})
        def source(item):
            return root/item['name']
        for item in chosen:
            if core.file_sha256(source(item)).hex() != item['id']:
                raise ValueError('Prepared file changed. Refresh Virtual SD.')
            if not item['size']:
                digest = link.call('download', path='/'+section+'/'+item['name'], digest=1,
                                   limit=64, timeout=media.verify_timeout(sizes[item['name']]))
                if digest.decode() != item['id']:
                    raise ValueError('File conflict on SD. Original retained.')
        pending = [i for i in chosen if i['size']]
        first, offset = media.checkpoint(link, section, sizes, pending, source)
        if first:
            pending.remove(first)
            pending.insert(0, first)
        if sum(i['size']+4096 for i in pending)-offset+len(catalog)+65536 > fresh['free']:
            raise ValueError('Not enough SD space')
        for item in pending:
            media.send(link, item['name'], source(item), report, section=section,
                       track=item, resume=True, start=offset if item is first else 0)
        if sha(catalog) != plan['base']:
            media.send(link, INDEX, catalog, report, plan['base'] if plan['exists'] else None, section=section)
            if link.call('download', path='/'+section+'/'+INDEX, limit=media.MAX_INDEX, timeout=100) != catalog:
                raise ValueError('Catalog readback failed. Preview again.')
        report(f'{section.title()} · {len(chosen)} verified')
