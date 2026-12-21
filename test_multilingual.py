import unittest
from unittest.mock import patch,MagicMock
from lyrics import lookup,caption
from telugu import roman,display_row
from cinema import glyphs
from constellation import pattern
from PIL import Image
import json
class Multilingual(unittest.TestCase):
    def test_spelling(self):
        for text,expected in [('నా ప్రేమ','naa prema'),('मेरा दिल','mera dil'),('வணக்கம் தமிழ்','vanakkam thamizh'),('എന്റെ പ്രണയം','ente pranayam'),('ನನ್ನ ಪ್ರೀತಿ','nanna preeti')]:
            self.assertEqual(roman(text),expected)
            self.assertTrue(glyphs(text,34).getbbox())
            self.assertTrue(caption([(0,text,())],0,0,900,100,'#ffddee').getbbox())
        self.assertEqual(roman('love ప్రేమ प्यार காதல் സ്നേഹം ಪ್ರೀತಿ'),'love prema pyaar kaathal sneham preeti')
    def test_native_retry(self):
        data=MagicMock()
        data.__enter__.return_value.read.side_effect=['[]',json.dumps([dict(trackName='Tum Hi Ho',artistName='Artist',syncedLyrics='[00:01.5]hello')])]
        with patch('urllib.request.urlopen',return_value=data) as url:
            self.assertEqual(lookup('तुम ही हो','Artist',0,False)[0][0][0],1.5)
            self.assertIn('tum+hi+ho',url.call_args_list[1].args[0].full_url)
    def test_words(self):
        row=(0,'ప్రేమ प्यार',((0,'ప్రేమ '),(1.57,'प्यार')))
        self.assertEqual(display_row(row),(0,'prema pyaar',((0,'prema '),(1.57,'pyaar'))))
        self.assertEqual(display_row(row,False),row)
    def test_patterns(self):
        paths=[pattern('seed',group) for group in range(100)]
        self.assertEqual(len(set(paths)),100)
        self.assertEqual(paths[10],pattern('seed',10))
        self.assertNotEqual(paths[10],pattern('seed',10,1))
        for pts in paths:
            self.assertEqual(len(pts),10)
            for x,y in pts:self.assertTrue(.15<x<.85 and .2<y<.8)
    def test_movie_restarts(self):
        from wallpaper import Loop
        from pathlib import Path
        loop=Loop(Path(__file__).with_name('Aurora-Loop.mp4'),(320,180))
        try:
            first=loop.frame(0).tobytes()
            for j in range(1,8):other=loop.frame(j).tobytes()
            self.assertNotEqual(first,other)
            self.assertEqual(first,loop.frame(8).tobytes())
        finally:loop.close()
