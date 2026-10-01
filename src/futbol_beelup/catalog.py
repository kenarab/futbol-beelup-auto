"""Local match inventory; dates and venues are supplied explicitly."""
import csv
import datetime
import hashlib
import json
import math
import os
import re
import tempfile
import urllib.parse
from pathlib import Path

from .storage import data_root, input_path

FIELDS = ['beelup_id', 'camera', 'date', 'venue', 'source_url', 'media_path', 'duration_seconds']


def normalize_url(value):
    value = str(value).strip()
    if re.fullmatch(r'[0-9]+', value):
        return 'https://beelup.com/player.php?id=' + str(int(value))
    return value


def source_details(value, camera=None):
    url = normalize_url(value)
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        raise ValueError('Use a Beelup numeric ID or an HTTP(S) video URL.')
    match_id = ''
    selected = camera or ''
    if parsed.hostname in ('beelup.com', 'www.beelup.com') and parsed.path == '/player.php':
        query = urllib.parse.parse_qs(parsed.query)
        match_id = query.get('id', [''])[0]
        if not re.fullmatch(r'[0-9]+', match_id):
            raise ValueError('Beelup URL must contain a numeric id.')
        match_id = str(int(match_id))
        selected = camera if camera is not None else query.get('c', [''])[0]
    return url, match_id, selected


def default_directory(value, camera=None):
    url, match_id, selected = source_details(value, camera)
    if match_id:
        suffix = '/camera-' + hashlib.sha256(selected.encode()).hexdigest()[:16] if selected else ''
        return 'matches/' + match_id + suffix
    return 'matches/' + hashlib.sha256((url + '\0' + selected).encode()).hexdigest()[:16]


def parse_page_metadata(page):
    """Only use Beelup's explicit date when the displayed day/month agrees."""
    from html.parser import HTMLParser

    class Page(HTMLParser):
        def __init__(self):
            super().__init__()
            self.in_title = False
            self.title = ''
            self.venue = ''

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == 'title':
                self.in_title = True
            if tag == 'meta' and attrs.get('property') == 'og:description':
                self.venue = attrs.get('content', '').strip()

        def handle_endtag(self, tag):
            if tag == 'title':
                self.in_title = False

        def handle_data(self, value):
            if self.in_title:
                self.title += value

    parsed = Page()
    parsed.feed(page)
    start = re.search(r"\bvar\s+inicio_video\s*=\s*['\"]([0-9]{4}-[0-9]{2}-[0-9]{2}) [0-9:.]+['\"]", page)
    displayed = re.search(r' / [^/]+ ([0-9]{1,2})/([0-9]{1,2}) a las [0-9]{1,2}:[0-9]{2}\s*$', parsed.title)
    metadata = {'title': parsed.title, 'og_description': parsed.venue,
                'inicio_video_date': start.group(1) if start else None}
    if start and displayed:
        try:
            date = datetime.date.fromisoformat(start.group(1))
        except ValueError:
            return metadata
        if (date.day, date.month) == tuple(map(int, displayed.groups())):
            metadata['date'] = date.isoformat()
            # Description must be the venue prefix displayed in the title.
            if parsed.venue and parsed.title.startswith(parsed.venue + ' / '):
                metadata['venue'] = parsed.venue
    return metadata


def validate_date(value):
    if value is not None:
        if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
            raise ValueError('Match date must use YYYY-MM-DD.')
        datetime.date.fromisoformat(value)
    return value


def read_rows():
    path = data_root() / 'matches.csv'
    if not path.exists():
        return []
    with path.open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


def register(value, camera, media, duration, date=None, venue=None):
    validate_date(date)
    url, match_id, selected = source_details(value, camera)
    duration = float(duration)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError('Invalid media duration.')
    media = Path(media).resolve()
    if not media.is_file():
        raise ValueError(f'Media file unavailable: {media}')
    # Serialize parallel downloads so independent matches cannot lose catalog rows.
    import fcntl
    root = data_root()
    with (root / '.matches.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rows = read_rows()
        key = (match_id or url, selected)
        row = next((item for item in rows
                    if (item['beelup_id'] or item['source_url'], item['camera']) == key), None)
        if row is None:
            row = dict.fromkeys(FIELDS, '')
            rows.append(row)
        row.update(beelup_id=match_id, camera=selected, source_url=url,
                   media_path=str(media), duration_seconds=str(duration))
        if date is not None:
            row['date'] = date
        if venue is not None:
            row['venue'] = venue
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', dir=root, prefix='.matches-',
                                             suffix='.csv', newline='', encoding='utf-8', delete=False) as handle:
                temporary = Path(handle.name)
                writer = csv.DictWriter(handle, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            os.replace(temporary, root / 'matches.csv')
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    return row


def catalog_register(args):
    from .cli import playlist_url, probe
    validate_date(args.date)
    directory = input_path(args.directory or default_directory(args.url, args.camera))
    identity_path = directory / 'source.json'
    identity = json.loads(identity_path.read_text())
    camera = args.camera
    if camera is None:
        camera = urllib.parse.parse_qs(urllib.parse.urlparse(identity['playlist']).query).get('camara', [''])[0]
    if playlist_url(args.url, camera) != identity['playlist']:
        raise ValueError('Archive source does not match the requested URL/camera.')
    media = directory / 'match.mp4'
    if not media.is_file():
        media = directory / 'full-match.mp4'
    duration = float(probe(media)['format']['duration'])
    register(args.url, camera, media, duration, args.date, args.venue)
    print(f'Registered {media} in {data_root() / "matches.csv"}')


def catalog_list(args):
    import sys
    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(read_rows())


def add_commands(commands):
    command = commands.add_parser('catalog', help='List matches or register/update an existing download without network access')
    subcommands = command.add_subparsers(dest='catalog_command', required=True)
    command = subcommands.add_parser('list')
    command.set_defaults(function=catalog_list)
    command = subcommands.add_parser('register')
    command.add_argument('url', help='Beelup numeric ID or source URL')
    command.add_argument('--directory', help='Existing archive directory, relative to FUTBOL_DATA_DIR or absolute')
    command.add_argument('--camera', default=None)
    command.add_argument('--date', help='Date played, YYYY-MM-DD; unknown by default')
    command.add_argument('--venue', help='Place where the match was played; unknown by default')
    command.set_defaults(function=catalog_register)
