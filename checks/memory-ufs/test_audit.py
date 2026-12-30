"""Regression checks for the December OPD2401 snapshot and synthetic error cases."""
import unittest
from audit import load,analyze,overlap,cover_pages,union_length,block_ids,MIB

class Layout(unittest.TestCase):
    def setUp(self):
        self.log,self.regions,self.mac,self.ufs=load()
    def runcheck(self):
        return analyze(self.log,self.regions,self.mac,self.ufs)
    def test_metadata_only(self):
        tables,summary=self.runcheck()
        self.assertEqual([summary[x] for x in ['node_names_matched','selected_property_sets_matched','reg','dynamic']],[56,56,41,15])
        self.assertTrue(all(r[-1]=='否' for r in tables['regions'][1:]))
        self.assertEqual([summary[x] for x in ['fixed_nonzero_enabled_candidates','zero_placeholders','disabled_in_board']],[36,2,3])
        self.assertEqual(summary['fixed_overlaps'][0][2],65536)
    def test_snapshot_has_no_geometry(self):
        s=self.runcheck()[1]
        self.assertTrue(all(s[x] is None for x in ['actual_memory_reg','actual_sector_size','actual_gpt_bounds']))
        self.assertFalse(s['macos_boot_verified'])
    def test_half_open_and_granularity(self):
        self.assertEqual(overlap((12,16),(16,20)),0)
        self.assertEqual(cover_pages((0x1001,0x4000)),(0,0x4000))
        self.assertEqual(cover_pages((0x4000,0x4001)),(0x4000,0x8000))
        self.assertEqual(union_length([(1,10),(4,8),(10,11),(14,18)]),14)
        self.assertEqual(block_ids([(128,256)],128),{1})
    def test_conflict_is_detected(self):
        target=next(r for r in self.regions if r['name']=='splash_region')
        target['bytes']=hex(int(target['bytes'],16)+1)
        self.assertEqual(self.runcheck()[1]['intersecting_banks_16k'],1)
    def test_reference_intersections(self):
        t,s=self.runcheck()
        self.assertEqual((s['reference_banks'],s['intersecting_banks_16k']),(13,0))
        self.assertTrue(all(r[3:6]==['无','无','无'] for r in t['banks'][1:]))
    def test_128mib_case(self):
        t,s=self.runcheck()
        self.assertEqual(s['oneplus_coarse_rounding_excess_bytes'],42*MIB)
        self.assertEqual(s['oneplus_high_bytes'],14166*MIB)
        self.assertEqual(t['block_hypotheses'][1][2],111)
        self.assertEqual([(n,exists,extra//MIB) for n,exists,_,extra,_ in t['high_blocks_128'][1:] if extra],
                         [(277,True,9),(278,True,33),(279,False,128)])
    def test_luns(self):
        t,s=self.runcheck()
        self.assertEqual([x[2] for x in t['lun'][1:]],[14,6,6,8,91,14])
        self.assertEqual(s['visible_partitions'],139)
        self.assertTrue(s['ufs_pairs_match'])
    def test_inconsistent_ufs(self):
        self.ufs['pairs']['HCI']['oppo'][1]+=1
        self.assertFalse(self.runcheck()[1]['ufs_pairs_match'])
    def test_bad_data_rejected(self):
        for old,new in [('OPD2401','OPD2404'),('userdata /dev/block/sda14','userdata /dev/block/sda12'),
                        ('no-map\n',''),('0:0:0:4/block/sde','0:0:0:2/block/sde')]:
            with self.subTest(old=old),self.assertRaises(ValueError):
                analyze(self.log.replace(old,new,1),self.regions,self.mac,self.ufs)
    def test_overlap_between_reference_banks(self):
        banks=[x for x in self.mac if x['name'].startswith('PadRam')]
        banks[0]['addr']=banks[1]['addr']
        with self.assertRaises(ValueError):self.runcheck()

if __name__=='__main__': unittest.main()
