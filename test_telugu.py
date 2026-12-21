import unittest
from telugu import roman,display_row,TELUGU
from lyrics import caption
class TeluguTests(unittest.TestCase):
    def test_mixed(self):
        self.assertEqual(roman('నువ్వు నా ప్రాణం, darling!'),'nuvvu naa praanam, darling!')
        self.assertEqual(roman('నీ కోసం ౧౨౩'),'nee kosam 123')
        self.assertEqual(roman('hello my love'),'hello my love')
    def test_timing(self):
        row=(22,'నా పాట',((22,'నా '),(23.4,'పాట')))
        self.assertEqual(display_row(row),(22,'naa paata',((22,'naa '),(23.4,'paata'))))
        self.assertEqual(display_row(row,False),row)
        for mode in [True,False]:
            self.assertIsNotNone(caption([display_row(row,mode)],0,1,900,100,'#ff7799').getbbox())
