import copy
import unittest
from build_pannini_video_report import validate_output_contract


class ReportContractTests(unittest.TestCase):
    def fixture(self):
        return dict(status='completed', clips=[dict(name='clip-%02d' % i,
            status='completed', frames=[{}]*50, outputs=[dict(file='clip-%02d-%s%s' %
                (i, label, suffix)) for label in ('reference', 'x2plus')
                for suffix in ('.mp4', '-0.png', '-49.png')]) for i in range(3)])

    def test_missing_videos_cannot_pass_using_same_number_of_files(self):
        result = self.fixture()
        validate_output_contract(result)
        for clip in result['clips']:
            for output in clip['outputs']:
                if output['file'].endswith('.mp4'):
                    output['file'] = output['file'].replace('.mp4', '-other.png')
        with self.assertRaises(ValueError):
            validate_output_contract(result)

    def test_duplicate_or_incomplete_clip_is_rejected(self):
        result = self.fixture()
        for problem in ('duplicate', 'partial', 'missing_frame'):
            changed = copy.deepcopy(result)
            if problem == 'duplicate': changed['clips'][1]['name'] = 'clip-00'
            elif problem == 'partial': changed['clips'][1]['status'] = 'running'
            else: changed['clips'][1]['frames'].pop()
            with self.assertRaises(ValueError):
                validate_output_contract(changed)
