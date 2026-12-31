"""Reviewed additive book transfer. No SD mirror retirement or client-provided paths."""
from contextlib import nullcontext
import re

import abvx_companion as core
from wifi_sync import parse_fields, sha

INDEX = 'BOOKS.IDX'
MAX_INDEX = 1024 * 1024
MAX_TEXT = 32 * 1024 * 1024
CHUNK = 4096


def verify_timeout(size):
    # Allow for the SD clock and a shared display bus on large readbacks.
    return 90 + size // 16384


def batch(link):
    return link.home.batch() if link.home else nullcontext()


def prepare(path):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= core.MAX_BOOK_BYTES:
        raise ValueError('Invalid book source')
    text, title, author, fmt, _ = core.convert_book(path)
    data = text.encode('utf-8')
    if not text.strip() or '\0' in text or len(data) > MAX_TEXT:
        raise ValueError('Empty, binary or oversized book')
    return data, core.ascii_index_title(title), fmt, core.ascii_index_title(author) if author else ''


def inventory(link):
    info = link.status(True)
    if info.get('upload') != 'IDLE' or int(info.get('free', -1)) < 0:
        raise ValueError('Insert SD and finish any active transfer.')
    if info.get('books') != '1' or info.get('sha256') != '1':
        raise ValueError('Update ADV firmware for wireless Books, then preview again.')
    if not re.fullmatch('[a-f0-9]{12}', info.get('device_id', '')):
        raise ValueError('Missing ADV identity')
    def listing(path):
        lines = link.call('list', path=path, limit=1024*1024, timeout=30).decode().splitlines()
        if lines[:1] != ['OK LIST '+path] or lines[-1:] != ['END']:
            raise ValueError('Incomplete SD inventory')
        return lines[1:-1]
    lines = listing('/books')
    sizes = {}
    for line in lines:
        kind, length, name = line.split(' ', 2)
        key = name.upper()
        if key in sizes or kind not in ('D','F') or not length.isdecimal():
            raise ValueError('Ambiguous book directory')
        sizes[key] = int(length) if kind == 'F' else -1
    if INDEX not in sizes and 'BOOKS.BAK' in sizes:
        raise ValueError('Recover the SD catalog in the Mac card reader first.')
    index = b''
    if INDEX in sizes:
        index = link.call('download', path='/books/'+INDEX, limit=MAX_INDEX, timeout=100)
        if len(index) != sizes[INDEX]:
            raise ValueError('Incomplete book catalog')
    return info, sizes, index


def preview(link, root):
    source = core.default_books_source(root)
    if source.is_symlink() or not source.is_dir():
        raise ValueError('Choose a local Books Source folder first.')
    info, sizes, index = inventory(link)
    rows = {}
    for line in index.decode('utf-8').splitlines():
        if not line:
            continue
        key = line.partition('|')[0].upper()
        if key in rows or line.count('|') < 3:
            raise ValueError('Check conflicting entries in BOOKS.IDX first.')
        rows[key] = line
    items, seen, local = [], set(), {}
    skipped, duplicate, same = [], 0, 0
    reserved = set(sizes) | set(rows)
    numbers = (f'B{i:04}.TXT' for i in range(1,10000) if f'B{i:04}.TXT' not in reserved)
    for path in sorted(core.visible_files(source)):
        if path.name == 'README.txt' or path.suffix.lower() not in ('.epub','.fb2','.txt','.html','.htm'):
            continue
        try:
            data, title, fmt, author = prepare(path)
        except Exception:
            skipped.append(path.name)
            continue
        digest = sha(data)
        if digest in seen:
            duplicate += 1
            continue
        seen.add(digest)
        local[digest] = (path, title, fmt, author, len(data))
    wanted = {v[-1] for v in local.values()}
    remote = {}
    for name, length in sorted(sizes.items(), key=lambda item: item[0] not in rows):
        if not name.endswith('.TXT') or length not in wanted:
            continue
        if not re.fullmatch(r'[A-Z0-9_-]{1,8}\.TXT', name):
            raise ValueError('Check non-8.3 book filenames with the SD reader.')
        digest = link.call('download', path='/books/'+name, digest=1, limit=64, timeout=verify_timeout(length)).decode()
        if not re.fullmatch('[a-f0-9]{64}', digest):
            raise ValueError('Invalid book fingerprint')
        remote.setdefault(digest, name)
    for digest, (path, title, fmt, author, length) in local.items():
        name = remote.get(digest) or next(numbers, None)
        if not name:
            raise ValueError('No free book filenames')
        line = '|'.join((name, title, fmt, author, digest))
        if rows.get(name) == line:
            same += 1
            continue
        items.append(dict(id=digest, title=title, author=author, name=name,
                          size=0 if digest in remote else length, line=line, source=path.name))
    return dict(device=info['device_id'], sd=True, free=int(info['free']), books=items,
                same=same, duplicates=duplicate, skipped=skipped, base=sha(index), exists=INDEX in sizes)


def send(link, name, data, report, base=None):
    path = '/books/'+name
    size = len(data)
    reply = link.call('upload-begin', b'', path=path, size=size, timeout=100, **({'base':base} if base else {})).decode()
    if not reply.startswith('OK BEGIN\n') or parse_fields(reply).get('stored') != path:
        raise ValueError('Book upload rejected')
    try:
        for offset in range(0, size, CHUNK):
            chunk = data[offset:offset+CHUNK]
            ack = link.call('upload-chunk', chunk, path=path, offset=offset, total=size, timeout=20).decode()
            if not ack.startswith('OK CHUNK\n') or parse_fields(ack).get('done') != str(offset+len(chunk)):
                raise ValueError('Bad book offset')
            if offset % (16*CHUNK) == 0:
                report(f'{name} · {100*(offset+len(chunk))//size}%')
        if link.call('upload-verified', b'', path=path, size=size, sha256=sha(data), timeout=verify_timeout(size)).strip() != b'OK FINISH':
            raise ValueError('Upload not confirmed')
    except Exception:
        try:
            if link.status().get('path') == path:
                link.call('upload-abort', b'', path=path)
        except Exception:
            pass
        raise


def apply(link, root, plan, selected, report=print):
    with batch(link):
        report('Checking books…')
        fresh = preview(link, root)
        if {**fresh, 'free':plan['free']} != plan:
            raise ValueError('Library changed. Preview again.')
        chosen = [item for item in plan['books'] if item['id'] in selected]
        if not chosen or len(chosen) != len(selected):
            raise ValueError('Select books from the preview.')
        info, sizes, index = inventory(link)
        if info['device_id'] != plan['device'] or sha(index) != plan['base'] or (INDEX in sizes) != plan['exists']:
            raise ValueError('ADV or catalog changed. Preview again.')
        replace = {item['name'] for item in chosen}
        lines = [line for line in index.decode().splitlines() if line.partition('|')[0].upper() not in replace]
        catalog = ('\n'.join(lines + [item['line'] for item in chosen])+'\n').encode()
        if len(catalog) > MAX_INDEX or sum(i['size']+4096 for i in chosen)+len(catalog)+65536 > int(info['free']):
            raise ValueError('Not enough SD space or catalog too large.')
        for item in chosen:
            if not item['size']:
                continue
            source = core.default_books_source(root)
            if source.is_symlink():
                raise ValueError('Books Source changed.')
            data, *_ = prepare(source / item['source'])
            if sha(data) != item['id']:
                raise ValueError('Book changed. Preview again.')
            report(item['title'])
            send(link, item['name'], data, report)
        send(link, INDEX, catalog, report, plan['base'] if plan['exists'] else None)
        if link.call('download', path='/books/'+INDEX, limit=MAX_INDEX, timeout=100) != catalog:
            raise ValueError('Catalog read-back failed. Preview again.')
        report(f"Books verified · {sum(bool(i['size']) for i in chosen)} added · {sum(not i['size'] for i in chosen)} titles updated")
