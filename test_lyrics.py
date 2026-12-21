from lyrics import *
import unittest
from unittest.mock import MagicMock,patch
import sys
class LyricsTests(unittest.TestCase):
    def test_repeat_and_offset(self):
        self.assertEqual(parse({'syncedLyrics':'[offset:+100]\n[00:02.10][01:05.100]Now\n[00:07.1]'}),[(2,'Now',()),(7,'',()),(65,'Now',())])
    def test_selection(self):
        sample=dict(trackName='Day',artistName='Bird',duration=180,syncedLyrics='[00:04.00]fly')
        self.assertFalse(select([sample],'Night','Bird',180))
        self.assertFalse(select([sample],'Day','Bird',320))
        self.assertFalse(select([dict(sample,syncedLyrics=None)],'Day','Bird',180))
        self.assertEqual(select([sample],'Day','Bird',181)[0][0],4)
    def test_words(self):
        rows=parse(dict(hasWordSync=True,lyricsfile=json.dumps({'lines':[dict(start_ms=1200,text='One two',words=[
            dict(start_ms=1200,text='One '),dict(start_ms=2200,text='two')])]})))
        self.assertEqual(rows[0][2][1][0],2.2)
        self.assertNotEqual(caption(rows,0,0,960,90,'#feaace').tobytes(),caption(rows,0,1,960,90,'#feaace').tobytes())
    def test_clock(self):
        self.assertEqual(position(12,3,0,15),12)
        self.assertEqual(position(12,3,2,15),15)
        self.assertEqual(position(12,3,.5,15),13.5)
    def test_playback(self):
        app=MagicMock()
        app.cinema=None
        app.s={'display':0,'colors':['#ffaa33','#abcdee']}
        app.screens=[(0,0,1366,768)]
        l=Lyrics(app)
        l.on=True
        l.track=('Sun','Sky',120)
        l.out.put(('lyrics',(0,[(1,'one',()),(8,'two',())],'Line sync')))
        with patch.dict(sys.modules,{'native':MagicMock()}):
            for pos,rate,expected in [(0,1,None),(9,1,1),(2,1,0),(2,0,None),(3,1,0)]:
                l.out.put(('media',(l.track,pos,rate,time.monotonic())))
                l.update()
                self.assertEqual(l.last[0] if l.last else None,expected)
            l.out.put(('media',None))
            l.update()
            self.assertIsNone(l.overlay)
