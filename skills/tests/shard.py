"""Run every N-th unittest of a folder, so that several processes can share a slow one.

usage: shard.py <folder with test_*.py> <which, from 1> <of how many>
"""
import sys
import unittest


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


folder, which, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
found = list(flatten(unittest.defaultTestLoader.discover(folder)))
mine = unittest.TestSuite(found[which - 1::count])
print(f"{mine.countTestCases()} of {len(found)} tests", file=sys.stderr)
result = unittest.TextTestRunner().run(mine)
sys.exit(0 if found and result.wasSuccessful() else 1)
