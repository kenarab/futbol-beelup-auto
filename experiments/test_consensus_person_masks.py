"""Accepted replay framing guards without importing a model or initializing CUDA."""
import io
import struct
import unittest
from gpu_consensus_person_masks import cached_header


def block(n=100, cloud=4):
    return b'FSRPLY01'+struct.pack('<5Id6dI',n,512,256,720,540,25.,514.,508.,421.,-.07,0.,504.,cloud)+b'CLD0'


class HeaderTests(unittest.TestCase):
    def test_header_keeps_source_frame_start(self):
        stream=io.BytesIO(block()+b'FRAME')
        cached_header(stream)
        self.assertEqual(stream.read(),b'FRAME')

    def test_different_source_scope_is_rejected(self):
        with self.assertRaises(ValueError):cached_header(io.BytesIO(block(n=99)))

    def test_bad_or_excessive_cloud_is_rejected(self):
        for data in (b'bad',block(cloud=17<<20)):
            with self.assertRaises(ValueError):cached_header(io.BytesIO(data))


if __name__=='__main__':unittest.main()
