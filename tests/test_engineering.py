import unittest
import math
import engineering as e
import catia_bridge as c
from unittest.mock import patch

class EngineeringTests(unittest.TestCase):
    def test_draft(self):
        result=e.draft([[1,0,0],[0,0,1],[0,0,-1]], [0,0,1],3)
        self.assertEqual(result["below_threshold"],1)
        self.assertEqual([r["signed_draft_deg"] for r in result["samples"]],[0,90,-90])
    def test_continuity(self):
        result=e.continuity([{"point_a":[0,0,0],"point_b":[.001,0,0],"normal_a":[0,0,1],"normal_b":[0,0,-1]}],.01,1)
        self.assertTrue(result["all_sampled_g1"])
        self.assertEqual(result["g2"],"not evaluated")
    def test_rib(self):
        self.assertEqual(e.rib_screen(2.5,1.9)["finding"],"potential_sink_mark_risk")
        self.assertEqual(e.rib_screen(2.5,1.5)["finding"],"within_screening_band")
    def test_wall(self):
        self.assertEqual(e.wall_screen([2.5,3,2.4],2.5,.2)["out_of_tolerance_indices"],[2])
    def test_snap_fit(self):
        r=e.snap_fit(25,8,2,1,2000)
        self.assertAlmostEqual(r["force_n"],2.048)
        self.assertAlmostEqual(r["root_bending_stress_mpa"],9.6)
    def test_clamp(self):
        self.assertAlmostEqual(e.clamp_force(10000,40,2,1.2,0)["estimated_clamping_force_kn"],960)
    def test_clearance(self):
        self.assertEqual(e.clearance(-.2,.3)["finding"],"potential_interference")
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): e.draft([[0,0,0]],[0,0,1],3)
        with self.assertRaises(ValueError): e.rib_screen(math.nan,1)
        with self.assertRaises(ValueError): e.snap_fit(0,2,2,1,2000)
    def test_write_default_off(self):
        with patch.dict("os.environ",{"SI_ENABLE_WRITES":"0"}):
            with self.assertRaises(c.CatiaError): c.operation("offset",distance_mm=2.5,reverse_orientation=True)
    def test_notch(self):
        self.assertEqual(e.notch_screen(.2,2,.3)["finding"],"potential_stress_concentration_review")

if __name__=="__main__":
    unittest.main()
