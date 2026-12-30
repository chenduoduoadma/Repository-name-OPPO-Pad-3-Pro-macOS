import json
import re
import unittest
from opd2401 import HERE, analyze, desktop, touch_frame, pen, load_inputs, packet_rows
from cpu_profile import cpu_profile, generate

class OPD2401(unittest.TestCase):
    def setUp(self):
        self.log,self.src=load_inputs()
        self.profile=analyze(self.log,self.src)
        self.touch=self.profile["input"]

    def test_locked_model_is_not_accepted_for_install(self):
        self.assertTrue(self.profile["fork_project_match"])
        for key in ("main_model_match","fork_model_match","bootable","installation_supported"):
            self.assertFalse(self.profile[key])

    def test_wrong_board_or_lock_fields(self):
        for a,b in (("OPD2401","OPD2404"),("23926","23927"),("OP5D76L1","OP5D77L1"),
                    ("ro.boot.flash.locked=1","ro.boot.flash.locked=0"),("=green","=unknown")):
            with self.subTest(a=a), self.assertRaises(ValueError):
                analyze(self.log.replace(a,b),self.src)

    def test_partial_snapshot(self):
        with self.assertRaises(ValueError):
            analyze(self.log.split("[L |")[0],self.src)

    def test_display_programs(self):
        panel=self.profile["display"]
        self.assertEqual(len(panel["timing"]),7)
        self.assertEqual(len(panel["programs"]),13)
        self.assertEqual(sum(r[1] for r in panel["programs"]),153)
        self.assertTrue(panel["same_programs"] and panel["same_timing"])

    def test_truncation(self):
        g=self.src["panel"]["commands"]["On"]
        for invalid in ("","00",g["bytes"][:-2],g["bytes"]+"ff"):
            with self.assertRaises(ValueError):
                packet_rows(dict(g,bytes=invalid))

    def test_command_drift(self):
        self.src["uni"]["commands"]["Hz144"]["packets"][0][-1]^=1
        self.assertFalse(analyze(self.log,self.src)["display"]["same_programs"])

    def test_transport_drift(self):
        self.src["uni"]["commands"]["On"]["lp"]=False
        self.assertFalse(analyze(self.log,self.src)["display"]["same_programs"])

    def test_timing_drift(self):
        self.src["panel"]["times"]["50"][2]+=1
        self.assertFalse(analyze(self.log,self.src)["display"]["same_timing"])

    def test_coordinate_corners(self):
        expected=[(0,21199),(0,0),(29999,21199),(29999,0)]
        self.assertEqual([desktop(self.touch,x,y) for x,y in
                        [(0,0),(21199,0),(0,29999),(21199,29999)]],expected)

    def test_all_individual_axes_invert(self):
        for x in range(21200):
            u,v=desktop(self.touch,x,0)
            self.assertEqual((21199-v,u),(x,0))
        for y in range(30000):
            u,v=desktop(self.touch,0,y)
            self.assertEqual((21199-v,u),(0,y))

    def test_outside_digitizer(self):
        for x,y in [(-1,0),(0,-1),(21200,0),(0,30000),(True,7)]:
            with self.assertRaises(ValueError):
                desktop(self.touch,x,y)

    def test_ten_contacts_and_duplicate(self):
        ten=[(i,i*10,i*30) for i in range(1,11)]
        self.assertEqual(len(touch_frame(self.touch,ten)),10)
        for contacts in (ten+[ten[0]],[ten[0],ten[0]],[(0,1,1)],[(11,1,1)]):
            with self.assertRaises(ValueError):
                touch_frame(self.touch,contacts)

    def test_pen_limits(self):
        self.assertEqual(pen(self.touch,0,29999,16383,60,-60),(29999,21199,16383,-60,-60))
        for bad in ((-1,0,0),(16384,0,0),(1,61,-60),(1,1,-61)):
            with self.assertRaises(ValueError):
                pen(self.touch,0,0,*bad)

    def test_audio_controller_mapping(self):
        rows=self.profile["audio_by_controller"]
        self.assertEqual([(r[0],r[2],r[5]) for r in rows],
                         [(4,"0x99c000",i) for i in (1,3,5)]+[(7,"0x990000",i) for i in (0,2,6)])

    def test_duplicate_amplifier(self):
        self.src["amps"][0]=self.src["amps"][1]
        with self.assertRaises(ValueError):
            analyze(self.log,self.src)

    def test_sensor_and_storage_drift(self):
        for a,b in (("bu52053nvx","unknown"),("sda14","sda16")):
            with self.assertRaises(ValueError):
                analyze(self.log.replace(a,b),self.src)

    def test_static_cpu_fragment(self):
        text=generate()
        self.assertEqual(re.findall(r"&cpu(\d+) \{",text),list("01234567"))
        self.assertEqual([text.count("arm,cortex-"+m) for m in ("a520","a720","x4")],[2,5,1])
        self.assertEqual(text,(HERE/"results/opd2401-cpu.dtsi").read_text(encoding="utf-8"))
        self.assertNotRegex(text,r"(?m)^\s*(reg\s*=|memory@|reserved-memory\s*\{|status\s*=)")

    def test_cpu_model_and_path_mismatch(self):
        text=(HERE/"inputs/cpu.txt").read_text(encoding="utf-8")
        ref=json.loads((HERE/"inputs/cpu_reference.json").read_text(encoding="utf-8"))
        ota=text.splitlines()[3]
        for a,b in (("0xd82","0xd81"),("cpu@700","cpu@100"),("OPD2401","OPD2403")):
            with self.assertRaises(ValueError):
                cpu_profile(text.replace(a,b),ref,self.profile,ota)

if __name__=="__main__":
    unittest.main()
