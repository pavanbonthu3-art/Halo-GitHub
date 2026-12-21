import unittest,tempfile,sqlite3,json
from unittest.mock import patch,MagicMock
from pathlib import Path
import catalog,lyrics
class TestOffline(unittest.TestCase):
    def setUp(self):
        self.old=catalog.DB
        self.tmp=tempfile.TemporaryDirectory()
        catalog.DB=Path(self.tmp.name)/'test.db'
    def tearDown(self):
        catalog.DB=self.old
        self.tmp.cleanup()
    def test_online_then_offline(self):
        fake=MagicMock()
        fake.__enter__.return_value.read.return_value=json.dumps([dict(trackName='Song',artistName='A',duration=200,syncedLyrics='[00:11]నా పాట')])
        with patch('urllib.request.urlopen',return_value=fake) as net:
            first,src=lyrics.lookup('Song','A',200)
            again,offline=lyrics.lookup('SONG (Official Video)','A',201)
            self.assertEqual(net.call_count,1)
            self.assertEqual(offline,'Offline')
            self.assertEqual(first,again)
            self.assertEqual(lyrics.display_row(again[0])[1],'naa paata')
    def test_conflicts(self):
        for name in ['A','B']:
            catalog.save('Sun',name,220,[(2,name,())],'test')
        self.assertFalse(catalog.find('Sun','',220))
        self.assertFalse(catalog.find('Sun','A',320))
        self.assertEqual(catalog.find('Sun','B',220)[0][1],'B')
    def test_import(self):
        file=Path(self.tmp.name)/'My song.lrc'
        file.write_text('[ti:నా పాట]\n[00:02]Hello',encoding='utf-8')
        self.assertTrue(catalog.import_lrc(file))
        self.assertTrue(catalog.find('naa paata','',0))
        db=Path(self.tmp.name)/'export.db'
        src=sqlite3.connect(db)
        src.executescript("create table tracks(id,name,artist_name); create table lyrics(track_id,synced_lyrics); insert into tracks values(1,'Cloud','A'),(2,'Wind','B'); insert into lyrics values(1,'[00:01]నా పాట'),(2,'[00:01]Test');")
        src.close()
        catalog.import_dump(db)
        self.assertEqual(catalog.count(),2)
