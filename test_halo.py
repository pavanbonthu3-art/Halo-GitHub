import unittest
from PIL import Image
from art import strips,palettes
from player import panel
from halo import Pulse,defaults
class Tests(unittest.TestCase):
    def test_edges(self):
        for w,h in [(1366,768),(1920,1080),(3840,2160),(1080,1920)]:
            for t,g in [(1,0),(4,85),(18,160)]:
                frame=Image.new('RGBA',(w,h))
                for x,y,im in strips(w,h,'#ff0000','#0000ff',t,g):
                    frame.paste(im,(x,y))
                self.assertEqual(frame.getpixel((0,0)),(255,0,0,255))
                self.assertEqual(frame.getpixel((w-1,h-1)),(0,0,255,255))
                self.assertEqual(frame.getpixel((w//2,h//2))[3],0)
                for i in range(t+g+1):
                    alpha=frame.getpixel((0+i,h//2))[3]
                    self.assertEqual(alpha,frame.getpixel((i,i))[3])
                    self.assertEqual(alpha,frame.getpixel((w//2,i))[3])
                    if i<t:self.assertEqual(alpha,255)
    def test_music(self):
        p=Pulse()
        self.assertEqual(p.sample(0),.18)
        for _ in range(100):p.sample(.1)
        self.assertGreater(p.sample(.85),.85)
        for _ in range(40):p.sample(0)
        self.assertLess(p.level,.001)
    def test_panel(self):
        for i,(_,a,b) in enumerate(palettes):
            s=defaults()
            s.update(colors=[a,b],mode=i%3,on=i%2==0)
            self.assertEqual(panel(s,None,False,settings=True).size,(1000,640))
if __name__=='__main__':unittest.main()
