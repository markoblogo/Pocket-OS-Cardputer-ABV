"""Reviewed additive book and music transfer. No SD mirror retirement or client-provided paths."""
import re
import io
import hashlib
import time

import abvx_companion as core
from wifi_sync import parse_fields, sha

INDEX = 'BOOKS.IDX'
MAX_INDEX = 1024 * 1024
MAX_TEXT = 32 * 1024 * 1024
CHUNK = 4096
BATCH = 8 * CHUNK


def verify_timeout(size):
    # Allow for the SD clock and a shared display bus on large readbacks.
    return 90 + size // 16384


def batch(link):
    return link.media_batch()


def prepare(path):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= core.MAX_BOOK_BYTES:
        raise ValueError('Invalid book source')
    text, title, author, fmt, _ = core.convert_book(path)
    data = text.encode('utf-8')
    if not text.strip() or '\0' in text or len(data) > MAX_TEXT:
        raise ValueError('Empty, binary or oversized book')
    return data, core.ascii_index_title(title), fmt, core.ascii_index_title(author) if author else ''


def inventory(link, section='books'):
    folder = '/' + section
    name_index, backup = ('INDEX.TXT','INDEX.BAK') if section != 'books' else (INDEX,'BOOKS.BAK')
    info = link.status(True)
    if info.get('upload') == 'OPEN':
        raise ValueError('Upload still open. After a disconnect, reopen Transfer or wait 45 seconds and preview again.')
    if info.get('upload') != 'IDLE' or int(info.get('free', -1)) < 0:
        raise ValueError('Insert SD and finish any active transfer.')
    if info.get(section) != '1' or info.get('sha256') != '1':
        raise ValueError(f'Update ADV firmware for wireless {section.title()}, then preview again.')
    if not re.fullmatch('[a-f0-9]{12}', info.get('device_id', '')):
        raise ValueError('Missing ADV identity')
    def listing(path):
        lines = link.call('list', path=path, limit=1024*1024, timeout=30).decode().splitlines()
        if lines[:1] != ['OK LIST '+path] or lines[-1:] != ['END']:
            raise ValueError('Incomplete SD inventory')
        return lines[1:-1]
    lines = listing(folder)
    sizes = {}
    for line in lines:
        kind, length, name = line.split(' ', 2)
        key = name.upper()
        if key in sizes or kind not in ('D','F') or not length.isdecimal():
            raise ValueError('Ambiguous media directory')
        sizes[key] = int(length) if kind == 'F' else -1
    if name_index not in sizes and backup in sizes:
        raise ValueError('Recover the SD catalog in the Mac card reader first.')
    index = b''
    if name_index in sizes:
        index = link.call('download', path=folder+'/'+name_index, limit=MAX_INDEX, timeout=100)
        if len(index) != sizes[name_index]:
            raise ValueError('Incomplete media catalog')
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


def checkpoint(link, section, sizes, chosen, source):
    """Reuse only bytes that match the current selection on the reviewed device."""
    length = sizes.get('ABVXUP.TMP', 0)
    candidates = [i for i in chosen if 0 < length <= i['size']]
    if not candidates:
        return None, 0
    digest = link.call('download', path=f'/{section}/ABVXUP.TMP', digest=1,
                       limit=64, timeout=verify_timeout(length)).decode()
    if not re.fullmatch('[a-f0-9]{64}', digest):
        raise ValueError('Invalid checkpoint digest. Preview again.')
    for item in candidates:
        data = source(item)
        with (data.open('rb') if section != 'books' else io.BytesIO(data)) as stream:
            prefix = hashlib.sha256()
            remaining = length
            while remaining:
                piece = stream.read(min(65536, remaining))
                if not piece:
                    raise ValueError('Source changed during resume.')
                prefix.update(piece)
                remaining -= len(piece)
            if prefix.hexdigest() == digest:
                return item, length
    return None, 0


def send(link, name, data, report, base=None, *, section='books', track=None, resume=False, start=0):
    path = '/' + section + '/' + name
    size = track['size'] if track else len(data)
    expected = track['id'] if track else sha(data)
    options = {'music':1} if track and section == 'music' else {}
    if resume:
        options.update(resume=1, offset=start)
    step = BATCH if resume else CHUNK
    started = time.monotonic()
    reply = link.call('upload-begin', b'', path=path, size=size, timeout=100, **options, **({'base':base} if base else {})).decode()
    if not reply.startswith('OK BEGIN\n') or parse_fields(reply).get('stored') != path:
        raise ValueError('Media upload rejected')
    if resume and parse_fields(reply).get('done') != str(start):
        raise ValueError('Checkpoint changed. Preview again.')
    try:
        with (data.open('rb') if track else io.BytesIO(data)) as stream:
            if start:
                report(f'{name} · Resuming at {start} of {size} bytes')
                stream.seek(start)
            for offset in range(start, size, step):
                chunk = stream.read(min(step, size-offset))
                if len(chunk) != min(step, size-offset):
                    raise ValueError('Source changed during transfer.')
                ack = link.call('upload-chunk', chunk, path=path, offset=offset, total=size, timeout=20).decode()
                if not ack.startswith('OK CHUNK\n') or parse_fields(ack).get('done') != str(offset+len(chunk)):
                    raise ValueError('Bad upload offset')
                if (offset-start) % (16*CHUNK) == 0 or offset+len(chunk) == size:
                    report(f'{name} · {100*(offset+len(chunk))//size}%')
            if stream.read(1):
                raise ValueError('Source grew during transfer.')
        sent = time.monotonic()
        if link.call('upload-verified', b'', path=path, size=size, sha256=expected, timeout=verify_timeout(size)).strip() != b'OK FINISH':
            raise ValueError('Upload not confirmed')
        if track or resume:
            report(f"{name} · {(size-start)/1024/max(sent-started,.001):.1f} KiB/s · verify {time.monotonic()-sent:.1f}s")
    except Exception:
        if resume:
            report('Transfer incomplete. Reopen Transfer or wait 45 seconds, then preview and sync again.')
            raise
        try:
            if link.status().get('path') == path:
                link.call('upload-abort', b'', path=path)
        except Exception:
            pass
        raise


MUSIC_INDEX = 'INDEX.TXT'
MIN_TRACK = 8192  # Firmware scanMusic ignores smaller files.
MAX_TRACK = 32 * 1024 * 1024


def tracks(root):
    folder = core.default_music_source(root)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Choose a local Music Source folder first.')
    # The browser can select opaque IDs only. Never accept a path over HTTP.
    return {sha(path.name.encode()): path for path in sorted(core.visible_files(folder, '.mp3'))
            if not path.is_symlink()}


def music_list(root):
    return [dict(id=key, title=core.ascii_index_title(path.stem), size=path.stat().st_size)
            for key, path in tracks(root).items()]


def preview_music(link, root, ids):
    files = tracks(root)
    if (not isinstance(ids, list) or not 1 <= len(ids) <= 48
            or any(not isinstance(key, str) or key not in files for key in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError('Select 1–48 tracks from Music Source.')
    local, skipped, duplicate = {}, [], 0
    for key in sorted(ids, key=lambda k: files[k].name):
        path = files[key]
        length = path.stat().st_size
        if not MIN_TRACK <= length <= MAX_TRACK or not core.has_mp3_sync(path):
            skipped.append(path.name)
            continue
        digest = core.file_sha256(path).hex()
        if digest in local:
            duplicate += 1
            continue
        local[digest] = (path, length)
    info, sizes, index = inventory(link, 'music')
    rows = {}
    for line in index.decode().splitlines():
        if not line:
            continue
        name, sep, title = line.partition('|')
        if not sep or not title or not name or name.upper() in rows or '|' in title:
            raise ValueError('Check conflicting entries in INDEX.TXT first.')
        rows[name.upper()] = line
    wanted = {length for _, length in local.values()}
    remote = {}
    for name, length in sorted(sizes.items(), key=lambda item: item[0] not in rows):
        if not name.endswith('.MP3') or length not in wanted:
            continue
        if not re.fullmatch(r'[A-Z0-9_-]{1,8}\.MP3', name):
            raise ValueError('Check non-8.3 track filenames with the SD reader.')
        digest = link.call('download', path='/music/'+name, digest=1, limit=64,
                           timeout=verify_timeout(length)).decode()
        if not re.fullmatch('[a-f0-9]{64}', digest):
            raise ValueError('Invalid track fingerprint')
        remote.setdefault(digest, name)
    reserved = set(sizes) | set(rows)
    numbers = (f'M{i:04}.MP3' for i in range(1,10000) if f'M{i:04}.MP3' not in reserved)
    items, same = [], 0
    for digest, (path, length) in local.items():
        name = remote.get(digest) or next(numbers, None)
        if not name:
            raise ValueError('No free track filenames')
        title = core.ascii_index_title(path.stem)
        line = name+'|'+title
        if rows.get(name) == line:
            same += 1
            continue
        items.append(dict(id=digest, title=title, name=name, size=0 if digest in remote else length,
                          line=line, source=path.name))
    return dict(device=info['device_id'], sd=True, free=int(info['free']), music=items, tracks=ids,
                same=same, duplicates=duplicate, skipped=skipped, base=sha(index), exists=MUSIC_INDEX in sizes)


def apply(link, root, plan, selected, report=print):
    music = 'music' in plan
    section = 'music' if music else 'books'
    index_name = MUSIC_INDEX if music else INDEX
    with batch(link):
        report(f'Checking {section}…')
        fresh = preview_music(link, root, plan['tracks']) if music else preview(link, root)
        if {**fresh, 'free':plan['free']} != plan:
            raise ValueError('Library changed. Preview again.')
        chosen = [item for item in plan[section] if item['id'] in selected]
        if not chosen or len(chosen) != len(selected):
            raise ValueError('Select items from the preview.')
        info, sizes, index = inventory(link, section)
        if (info['device_id'] != plan['device'] or sha(index) != plan['base']
                or (index_name in sizes) != plan['exists']):
            raise ValueError('ADV or catalog changed. Preview again.')
        replace = {item['name'] for item in chosen}
        lines = [line for line in index.decode().splitlines() if line.partition('|')[0].upper() not in replace]
        catalog = ('\n'.join(lines + [item['line'] for item in chosen])+'\n').encode()
        files = tracks(root) if music else {}
        def source_data(item):
            if music:
                path = files.get(sha(item['source'].encode()))
                if not path or path.is_symlink() or path.stat().st_size != item['size']:
                    raise ValueError('Track changed. Preview again.')
                return path
            source = core.default_books_source(root)
            if source.is_symlink():
                raise ValueError('Books Source changed.')
            data, *_ = prepare(source / item['source'])
            if sha(data) != item['id']:
                raise ValueError('Book changed. Preview again.')
            return data

        resume = info.get('resume') == '1'
        first, offset = checkpoint(link, section, sizes, chosen, source_data) if resume else (None, 0)
        required = sum(i['size']+4096 for i in chosen) + len(catalog) + 65536 - offset
        if len(catalog) > MAX_INDEX or required > int(info['free']):
            raise ValueError('Not enough SD space or catalog too large.')
        # Consume the single per-directory checkpoint before starting another item.
        for item in sorted(chosen, key=lambda item: item is not first):
            if not item['size']:
                continue
            report(item['title'])
            send(link, item['name'], source_data(item), report, section=section,
                 track=item if music else None, resume=resume, start=offset if item is first else 0)
        send(link, index_name, catalog, report, plan['base'] if plan['exists'] else None, section=section)
        if link.call('download', path=f'/{section}/'+index_name, limit=MAX_INDEX, timeout=100) != catalog:
            raise ValueError('Catalog read-back failed. Preview again.')
        if music:
            try:
                status = link.status(True)
            except (OSError, RuntimeError, ValueError):
                status = {}  # Telemetry is optional after successful catalog readback.
            report('SD kHz / free / largest / low-water (bytes) · ' +
                   ' / '.join(status.get(key,'?') for key in ('music_khz','heap','largest','minheap')))
        report(f"{section.title()} verified · {sum(bool(i['size']) for i in chosen)} added · {sum(not i['size'] for i in chosen)} titles updated")
