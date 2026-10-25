"""Clock-label regression checks; no CUDA, media or checkpoint downloads."""
import unittest

from ten_minute_upscale import clock_start


class ClockMappingTests(unittest.TestCase):
    def test_end_label_must_not_be_mistaken_for_start(self):
        rows = []
        for start, end in [('200500','201000'), ('201000','201500'),
                           ('201500','202000'), ('202000','202500')]:
            rows.append({'file': str(len(rows))+'.mp4',
                         'url': f'https://example.invalid/cam.35.20260914{start}.20260914{end}.mp4',
                         'media': {'format': {'duration': '300.160000'}}})
        offset, name, _ = clock_start(rows)
        self.assertEqual(offset, 900.48)
        self.assertEqual(name, '3.mp4')
        with self.assertRaisesRegex(ValueError, 'absent'):
            clock_start(rows[:-1])

    def test_unparseable_source_and_invalid_duration_fail(self):
        row = {'file':'0.mp4', 'url':'https://example.invalid/no-clock.mp4',
               'media':{'format':{'duration':'300'}}}
        with self.assertRaisesRegex(ValueError, 'unambiguous'):
            clock_start([row])
        row['url'] = 'https://example.invalid/cam.35.20260914200500.20260914201000.mp4'
        for duration in ('nan', '-1', '999'):
            row['media']['format']['duration'] = duration
            with self.assertRaisesRegex(ValueError, 'duration'):
                clock_start([row])


if __name__ == '__main__':
    unittest.main()
