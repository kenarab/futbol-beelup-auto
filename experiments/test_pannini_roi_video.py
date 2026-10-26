import copy
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from pannini_roi_video import VideoSink, validate_inputs
from prepare_pannini_video_inputs import digest, parse_pts

TMP = Path.home()/'home.codex/tmp'


class VideoTests(unittest.TestCase):
    def test_source_pts_and_manifest_reject_missing_reordered_changed_frames(self):
        log = '\n'.join(f'[Parsed_showinfo_0 @ 0] n: {i} pts: 1 pts_time:{900+i*.04:.3f}' for i in range(51))
        pts = parse_pts(log, 50)
        self.assertEqual((len(pts), pts[-1]), (50, 901.96))
        with self.assertRaises(ValueError):
            parse_pts(log, 52)
        with tempfile.TemporaryDirectory(dir=TMP, prefix='pannini-input-test-') as folder:
            path = Path(folder)/'input.png'
            path.write_bytes(b'fixture')
            record = dict(export_fps=25, clips=[dict(name='clip-%02d' % c,
                frames=[dict(index=i, source_pts=p+c*100, path=str(path), sha256=digest(path))
                        for i, p in enumerate(pts)]) for c in range(3)])
            validate_inputs(record, lambda: None)
            for mutation in ('order', 'missing', 'timestamp', 'hash'):
                broken = copy.deepcopy(record)
                frames = broken['clips'][0]['frames']
                if mutation == 'order': frames[0]['index'] = 2
                elif mutation == 'missing': frames.pop()
                elif mutation == 'timestamp': frames[1]['source_pts'] = frames[0]['source_pts']
                else: frames[0]['sha256'] = '0'*64
                with self.assertRaises(ValueError):
                    validate_inputs(broken, lambda: None)

    def test_cpu_export_preserves_count_rate_shape_and_color_order(self):
        with tempfile.TemporaryDirectory(dir=TMP, prefix='pannini-encode-test-') as folder:
            path = Path(folder)/'video.mp4'
            sink = VideoSink(path, lambda: None, width=64, height=48, fps=25)
            try:
                for color in ((200, 20, 20), (20, 200, 20), (20, 20, 200), (180, 180, 180), (10, 10, 10)):
                    sink.write(np.full((48, 64, 3), color, dtype=np.uint8))
                sink.finish(5)
            finally:
                sink.abort()
            probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                '-show_entries', 'stream=nb_frames,width,height,r_frame_rate,duration', '-of', 'json', str(path)], text=True))['streams'][0]
            self.assertEqual((probe['nb_frames'], probe['width'], probe['height'], probe['r_frame_rate']), ('5', 64, 48, '25/1'))
            self.assertAlmostEqual(float(probe['duration']), .2)
            raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-threads', '2', '-filter_threads', '2',
                '-i', str(path), '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-threads', '2', 'pipe:1'])
            decoded = np.frombuffer(raw, dtype=np.uint8).reshape(5, 48, 64, 3)
            self.assertGreater(decoded[0, :, :, 0].mean(), decoded[0, :, :, 2].mean()+150)
            self.assertGreater(decoded[2, :, :, 2].mean(), decoded[2, :, :, 0].mean()+150)

    def test_sigterm_stops_encoder_and_retains_cancelled_checkpoint(self):
        with tempfile.TemporaryDirectory(dir=TMP, prefix='pannini-video-cancel-') as folder:
            program = '''import signal,sys,time,numpy as np
from pathlib import Path
from pannini_roi_video import VideoSink
import pannini_roi_order as base
signal.signal(signal.SIGTERM,base.stop_handler)
root=Path(sys.argv[1]); guard=lambda:base.check(time.monotonic()+10)
sink=VideoSink(root/'partial.mp4',guard,width=64,height=48)
try:
 sink.write(np.zeros((48,64,3),dtype=np.uint8))
 print('ready',flush=True);time.sleep(.5)
 guard();sink.finish(50)
except base.Cancelled:
 base.atomic_json(root/'run.json',dict(status='cancelled',processed_frames=sink.frames,outputs=[]))
finally:
 sink.abort()
assert sink.process.poll() is not None
'''
            import os
            env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent))
            child = subprocess.Popen([sys.executable, '-B', '-c', program, folder],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            try:
                self.assertEqual(child.stdout.readline().strip(), 'ready')
                child.send_signal(signal.SIGTERM)
                _, error = child.communicate(timeout=8)
                self.assertEqual(child.returncode, 0, error)
                self.assertEqual(json.loads((Path(folder)/'run.json').read_text()),
                    dict(status='cancelled', processed_frames=1, outputs=[]))
            finally:
                if child.poll() is None:
                    child.kill()
                    child.communicate()

    def test_sigterm_interrupts_full_pipe_when_encoder_stops_reading(self):
        with tempfile.TemporaryDirectory(dir=TMP, prefix='pannini-pipe-cancel-') as folder:
            program = '''import signal,sys,numpy as np
from pathlib import Path
import pannini_roi_video as video
import pannini_roi_order as base
signal.signal(signal.SIGTERM,base.stop_handler)
real=video.subprocess.Popen
video.subprocess.Popen=lambda argv,**kw:real([sys.executable,'-c','import time;time.sleep(60)'],**kw)
root=Path(sys.argv[1]);guard=lambda:base.check(base.time.monotonic()+10)
sink=video.VideoSink(root/'blocked.mp4',guard)
try:
 print('ready',flush=True)
 sink.write(np.zeros((720,1280,3),dtype=np.uint8))
 raise AssertionError('Nonreading encoder unexpectedly consumed whole frame')
except base.Cancelled:
 base.atomic_json(root/'run.json',dict(status='cancelled',processed_frames=sink.frames,outputs=[]))
finally:
 sink.abort()
assert sink.process.poll() is not None
'''
            import os
            import time
            env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent))
            child = subprocess.Popen([sys.executable, '-B', '-c', program, folder],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            try:
                self.assertEqual(child.stdout.readline().strip(), 'ready')
                time.sleep(.2)
                child.send_signal(signal.SIGTERM)
                _, error = child.communicate(timeout=5)
                self.assertEqual(child.returncode, 0, error)
                self.assertEqual(json.loads((Path(folder)/'run.json').read_text()),
                    dict(status='cancelled', processed_frames=0, outputs=[]))
            finally:
                if child.poll() is None:
                    child.kill()
                    child.communicate()
