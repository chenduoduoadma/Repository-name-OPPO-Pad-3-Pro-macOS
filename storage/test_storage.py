"""Recheck the published OPD2401 partition inventory offline with Python 3."""
import csv
import json
import unittest
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def table(filename):
    with (ROOT / filename).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


NODES = table("01_分区节点与别名.csv")
PARTITIONS = table("02_super分区汇总.csv")
EXTENTS = table("03_super相对区间.csv")
META = json.loads((ROOT / "04_B槽元数据.json").read_text(encoding="utf-8-sig"))


class StorageSnapshot(unittest.TestCase):
    def test_visible_nodes_and_aliases(self):
        nodes = {r["Linux节点"]: r["Android分区别名"] for r in NODES}
        self.assertEqual(len(nodes), len(NODES))
        self.assertEqual(len(nodes), 139)
        counts = Counter(int(r["逻辑单元"]) for r in NODES)
        self.assertEqual(counts, dict(enumerate([14, 6, 6, 8, 91, 14])))
        self.assertEqual({n for n, name in nodes.items() if name == "未见别名"},
                         {"sdb6", "sdc6", "sde91", "sdf14"})
        self.assertEqual(sum(r["by-name 对照结果"] == "两处一致" for r in NODES), 135)
        self.assertEqual((nodes["sda13"], nodes["sda14"]), ("super", "userdata"))

    def test_super_extents_per_metadata_slot(self):
        device, = META["block_devices"]
        self.assertEqual(device["name"], "super")
        limit = int(device["size"])
        self.assertEqual(limit, 14 * 1024**3)
        self.assertEqual({r["元数据槽"] for r in EXTENTS + PARTITIONS}, {"0", "1"})
        # liblp offsets are relative to super, in 512-byte units. They are not GPT LBAs.
        for slot, total, cow in [("0", 117, 10), ("1", 123, 6)]:
            with self.subTest(slot=slot):
                rows = [r for r in PARTITIONS if r["元数据槽"] == slot]
                spans = [r for r in EXTENTS if r["元数据槽"] == slot]
                self.assertEqual(len(spans), total)
                self.assertEqual(Counter(r["类型"] for r in rows), {"动态分区": 17, "COW 条目": cow})
                self.assertEqual(len({r["名称"] for r in rows}), len(rows))
                sizes = defaultdict(list)
                previous_end = 0
                for r in sorted(spans, key=lambda x: int(x["起始扇区_相对super"])):
                    start = int(r["起始扇区_相对super"])
                    end = int(r["结束扇区_不含"])
                    self.assertGreaterEqual(start, previous_end)
                    self.assertGreater(end, start)
                    self.assertLessEqual(end * 512, limit)
                    self.assertEqual(end - start, int(r["扇区数_每扇区512字节"]))
                    self.assertEqual((end - start) * 512, int(r["字节数"]))
                    sizes[r["分区名"]].append(int(r["字节数"]))
                    previous_end = end
                self.assertEqual(set(sizes), {r["名称"] for r in rows})
                for r in rows:
                    parts = sizes[r["名称"]]
                    self.assertEqual(len(parts), int(r["分段数"]))
                    self.assertEqual(sum(parts), int(r["长度_字节"]))

    def test_slot_b_json_and_mapper(self):
        actual = {r["名称"]: int(r["长度_字节"]) for r in PARTITIONS
                  if r["元数据槽"] == "1" and r["类型"] == "动态分区"}
        expected = {p["name"] + "_b": int(p["size"]) for p in META["partitions"]}
        self.assertEqual(len(expected), 17)
        self.assertEqual(actual, expected)
        state = (ROOT / "05_只读核对状态.txt").read_text(encoding="utf-8-sig")
        for snapshot in state.split("--- 最后核对 Android 状态与 mapper ---"):
            self.assertEqual(set(actual), {n for n in snapshot.splitlines() if n.endswith("_b") and n != "_b"})


if __name__ == "__main__":
    unittest.main()
