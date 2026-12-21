import unittest
from unittest.mock import patch
from PIL import Image
from constellation import draw
from lyrics import parse
class DuplicateTests(unittest.TestCase):
    def test_one_label_per_word(self):
        events=[(i*48/120,f'word{i}') for i in range(12)]
        im=Image.new('RGB',(960,540))
        with patch('constellation.label') as label, patch('constellation.sparkle'):
            for frame in range(576):
                label.reset_mock()
                draw(im,0,events,frame/120,('#fffddd','#ffddaa'),.4,0)
                labels=[c.args[1] for c in label.call_args_list]
                self.assertEqual(len(labels),len(set(labels)),(frame,labels))
                self.assertIn(events[frame//48][1],labels)
    def test_refrain(self):
        row=parse({'syncedLyrics':'[00:01]hello\n[00:01]hello\n[00:02]hello'})
        self.assertEqual(len(row),2)
        self.assertEqual(row[-1][0],2)
    def test_word_sync(self):
        from lyrics import unique_rows
        self.assertEqual(unique_rows([(1,'Hi',()),(1,'Hi',((1,'Hi'),(1,'Hi'))),(2,'Hi',())]),
                         [(1,'Hi',((1,'Hi'),)),(2,'Hi',())])
    def test_cinema_hides_desktop_overlay(self):
        import sys
        from unittest.mock import MagicMock
        from lyrics import Lyrics
        app=MagicMock()
        app.cinema=object()
        l=Lyrics(app)
        l.on=True
        l.rows=[(0,'Hi',())]
        l.times=[0]
        l.rate=1
        l.clock=lambda:0.3
        overlay=l.overlay=MagicMock()
        with patch.dict(sys.modules,{'native':MagicMock()}):l.update()
        overlay.close.assert_called_once()
        self.assertIsNone(l.overlay)
