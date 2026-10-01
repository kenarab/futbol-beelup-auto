import argparse
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from futbol_beelup.catalog import (
    catalog_register, default_directory, normalize_url, parse_page_metadata, read_rows, register, validate_date,
)
from futbol_beelup.cli import download, main, playlist_url


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir='/tmp')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.environment = patch.dict(os.environ, FUTBOL_DATA_DIR=str(self.root))
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.media = self.root / 'match.mp4'
        self.media.write_bytes(b'fixture')

    def test_id_url_and_camera_destinations(self):
        url = 'https://beelup.com/player.php?id=36058628'
        self.assertEqual(normalize_url('36058628'), url)
        self.assertEqual(playlist_url('36058628'), playlist_url(url))
        self.assertEqual(default_directory('36058628'), 'matches/36058628')
        self.assertEqual(default_directory(url), 'matches/36058628')
        variant = default_directory(url + '&c=central')
        self.assertEqual(variant, default_directory('36058628', 'central'))
        self.assertNotEqual(variant, default_directory('36058628', 'der'))
        self.assertNotIn('..', default_directory('36058628', '../../escape'))
        self.assertNotEqual(default_directory('https://example.com/a.mp4'),
                            default_directory('https://example.com/b.mp4'))

    def test_preserve_explicit_metadata_on_repeat_and_update(self):
        register('36058628', None, self.media, 300, '2026-09-28', 'Cancha, Norte')
        register('https://beelup.com/player.php?id=36058628', None, self.media, 301)
        rows = read_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['date'], '2026-09-28')
        self.assertEqual(rows[0]['venue'], 'Cancha, Norte')
        register('36058628', None, self.media, 301, venue='Sur')
        register('36058628', 'central', self.media, 300)
        rows = read_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['venue'], 'Sur')
        self.assertEqual(rows[1]['date'], '')
        self.assertEqual(rows[1]['venue'], '')

    def test_explicit_page_metadata_and_disagreement(self):
        page = '<title>DISTRITO / Cancha 3 / Lunes 28/9 a las 20:00</title>'
        page += '<meta property="og:description" content="DISTRITO / Cancha 3" />'
        page += "<script>var inicio_video = '2026-09-28 20:00:00.000000';</script>"
        metadata = parse_page_metadata(page)
        self.assertEqual(metadata['date'], '2026-09-28')
        self.assertEqual(metadata['venue'], 'DISTRITO / Cancha 3')
        self.assertNotIn('date', parse_page_metadata(page.replace('28/9', '27/9')))
        self.assertNotIn('date', parse_page_metadata('<title>Login</title>'))

    def test_dates_are_calendar_dates(self):
        for invalid in ('2026-02-30', '20260928', '2026-9-28', ''):
            with self.assertRaises(ValueError):
                validate_date(invalid)
        self.assertEqual(validate_date('2026-09-28'), '2026-09-28')

    def test_successful_download_registers_and_failed_validation_does_not(self):
        directory = self.root / 'matches' / '36058628'
        directory.mkdir(parents=True)
        (directory / 'match.mp4').write_bytes(b'fixture')
        args = argparse.Namespace(url='36058628', camera=None, output=str(directory),
                                  date=None, venue=None)
        manifest = '#EXTM3U\n#EXTINF:60,\nhttps://cdn.example.com/hls/a.mp4/seg.ts\n'
        with patch('futbol_beelup.cli.urllib.request.urlopen') as response, \
             patch('futbol_beelup.cli.archive_originals'), \
             patch('futbol_beelup.cli.probe', return_value={'format': {'duration': '61'}}):
            response.return_value.__enter__.return_value.read.return_value = manifest.encode()
            (directory / 'originals').mkdir()
            download(args)
        self.assertEqual(read_rows()[0]['beelup_id'], '36058628')
        self.assertEqual(read_rows()[0]['date'], '')
        (self.root / 'matches.csv').unlink()
        with patch('futbol_beelup.cli.urllib.request.urlopen') as response, \
             patch('futbol_beelup.cli.archive_originals'), \
             patch('futbol_beelup.cli.probe', return_value={'format': {'duration': '100'}}):
            response.return_value.__enter__.return_value.read.return_value = manifest.encode()
            with self.assertRaisesRegex(ValueError, 'Duration mismatch'):
                download(args)
        self.assertEqual(read_rows(), [])

    def test_register_archive_without_network_and_refuse_wrong_identity(self):
        (self.root / 'source.json').write_text(json.dumps({
            'url': 'https://beelup.com/player.php?id=36058628',
            'playlist': playlist_url('36058628', 'central'),
        }))
        args = argparse.Namespace(url='36058628', camera=None, directory=str(self.root),
                                  date='2026-09-28', venue='Norte')
        with patch('futbol_beelup.cli.urllib.request.urlopen', side_effect=AssertionError('network')), \
             patch('futbol_beelup.cli.probe', return_value={'format': {'duration': '60'}}):
            catalog_register(args)
            args.url = '999'
            with self.assertRaisesRegex(ValueError, 'Archive source'):
                catalog_register(args)
        self.assertEqual(read_rows()[0]['camera'], 'central')
        self.assertEqual(read_rows()[0]['date'], '2026-09-28')

    def test_cli_download_resolves_id_destination(self):
        with patch('sys.argv', ['futbol', 'download', '36058628', '--venue', 'Norte']), \
             patch('futbol_beelup.cli.prepare_storage'), \
             patch('futbol_beelup.cli.download') as mocked:
            main()
        args = mocked.call_args.args[0]
        self.assertEqual(args.output, str(self.root / 'matches' / '36058628'))
        self.assertEqual(args.venue, 'Norte')

    def test_cli_catalog_list_has_no_output_argument(self):
        with patch('sys.argv', ['futbol', 'catalog', 'list']), \
             patch('futbol_beelup.cli.prepare_storage'), contextlib.redirect_stdout(io.StringIO()) as output:
            main()
        self.assertIn('beelup_id,camera,date,venue', output.getvalue())


if __name__ == '__main__':
    unittest.main()
