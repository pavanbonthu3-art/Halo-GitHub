from unittest import TestCase
from unittest.mock import patch,MagicMock
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
import json
import lyrics
from wallpaper import Loop
from constellation import schedule
from cinema import frame
from art import palettes,modes

class TestStudio(TestCase):
    def test_timed(self):
        rows=[(0,'Hello you',((0,'Hello '),(.73,'you'))),(1.6,'',()),(2,'next line',())]
        self.assertEqual(schedule(rows,4),[(0,'Hello'),(.73,'you'),(1.6,''),(2,'next'),(3,'line')])
    def test_looks(self):
        self.assertEqual(len(set((a,b) for _,a,b in palettes)),18)
        rows=[(0,'Ee roju chala bagundi',())]
        for i in range(len(modes)):
            pic=frame((480,270),.68,rows,1.45,None,palettes[i][1:],scene=3,style=i%3,mode=i)
            self.assertTrue(pic.getbbox())
    def test_online_only(self):
        response=MagicMock()
        response.__enter__.return_value.read.return_value=json.dumps([dict(trackName='Day',artistName='May',syncedLyrics='[00:02]Hello')])
        with patch('urllib.request.urlopen',return_value=response),patch('catalog.connect',side_effect=AssertionError('Unexpected disk cache')):
            self.assertEqual(lyrics.lookup('Day','May',0,offline=False)[0][0][1],'Hello')
    def test_loop(self):
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/'stars.gif'
            a=Image.new('RGB',(96,54),'red')
            b=Image.new('RGB',a.size,'blue')
            a.save(f,save_all=True,append_images=[b],duration=250,loop=0)
            movie=Loop(f,a.size)
            try:
                self.assertEqual([movie.frame(t).getpixel((0,0))[0]>0 for t in (0,.28,.55,.80,1.08)],[True,False,True,False,True])
            finally:movie.close()
            f=Path(tmp)/'photo.png'
            Image.linear_gradient('L').save(f)
            movie=Loop(f,(200,180))
            self.assertEqual(movie.frame(0).tobytes(),movie.frame(18).tobytes())
