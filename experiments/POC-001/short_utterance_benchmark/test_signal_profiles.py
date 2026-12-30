import unittest
from array import array
import sys
from signal_profiles import PROFILES, transform

def pcm(values):
    a=array("h",values)
    if sys.byteorder!="little": a.byteswap()
    return a.tobytes()

class ProfileTests(unittest.TestCase):
    def test_baseline_byte_identical(self):
        raw=pcm([0,1,-1,32767,-32768]*22400)
        got,m=transform(raw,"baseline")
        self.assertEqual(got,raw)
        self.assertEqual(m["audio_ms"],7000)

    def test_gain_and_saturation_guard(self):
        raw=pcm([20000,-20000]*56000)
        _,m=transform(raw,"gain_4x")
        self.assertLess(m["applied_gain"],4)
        self.assertLessEqual(m["output_peak"],32760)

    def test_gain_2x(self):
        _,m=transform(pcm([1000,-1000]*56000),"gain_2x")
        self.assertEqual(m["output_peak"],2000)
        self.assertEqual(m["applied_gain"],2)

    def test_trim_margins(self):
        raw=pcm([0]*32000+[1000,-1000]*4000+[0]*72000)
        _,m=transform(raw,"trim_400_600")
        self.assertEqual(m["start_ms"],1600)
        self.assertEqual(m["end_ms"],3100)
        self.assertEqual(m["audio_ms"],1500)

    def test_silence_not_amplified_or_trimmed(self):
        raw=pcm([0,1]*56000)
        for name in PROFILES:
            with self.subTest(name=name):
                self.assertEqual(transform(raw,name)[0],raw)

    def test_normalization_is_bounded(self):
        _,m=transform(pcm([100,-100]*56000),"normalize_peak")
        self.assertEqual(m["applied_gain"],8)
        self.assertEqual(m["output_peak"],800)

    def test_invalid_length(self):
        with self.assertRaises(ValueError): transform(b"","baseline")

    def test_combined_audio_length(self):
        raw=pcm([0]*32000+[1000,-1000]*4000+[0]*72000)
        _,m=transform(raw,"gain4_trim400_600")
        self.assertEqual(m["audio_ms"],1500)
        self.assertEqual(m["output_peak"],4000)

if __name__=="__main__": unittest.main()
