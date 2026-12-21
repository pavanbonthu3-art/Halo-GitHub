from cinema import frame
import unittest
class CinemaTests(unittest.TestCase):
    def test_playback(self):
        rows=[(1,'naa paata',((1,'naa '),(1.5,'paata'))),(3,'నా పాట',()),(6,'',())]
        def draw(pos,t=1):
            return frame((640,360),t,rows,pos,('Song','Artist',30),['#3200ee','#ffaadd'])
        self.assertNotEqual(draw(1.2).crop((0,120,640,225)).tobytes(),draw(2).crop((0,120,640,225)).tobytes())
        for pos in (0,3,3.15,4,8,1):
            self.assertEqual(draw(pos).size,(640,360))
        self.assertNotEqual(draw(2,3).tobytes(),draw(2,5).tobytes())
    def test_waiting(self):
        self.assertEqual(frame((360,640),1,[],0,None,['#eeaacc','#333333'],hint=True).size,(360,640))
    def test_native_resolution_and_scenes(self):
        from tempfile import TemporaryDirectory
        from PIL import Image
        from pathlib import Path
        text="naa kanti mundu velige velugulu nee paata lona merise rangulu"
        with TemporaryDirectory() as folder:
            path=str(Path(folder)/'bg.png')
            Image.new('RGB',(360,600),'#7232aa').save(path)
            def draw(scene,size):
                return frame(size,1,[(0,text,())],2,None,['#3200ee','#ffaadd'],scene=scene,path=path)
            self.assertEqual(len({draw(i,(640,360)).tobytes() for i in range(5)}),5)
            for size in [(1920,1080),(3840,2160)]:
                image=draw(0,size)
                self.assertEqual(image.size,size)
                self.assertEqual(image.getextrema()[0][1],255)
