"""Read-only teaching model: line fill on a miss, true LRU within each set."""

import sys
import unittest


class Cache:
    def __init__(self, line_bytes, sets, ways):
        if min(line_bytes, sets, ways) <= 0:
            raise ValueError("cache dimensions must be positive")
        self.line_bytes = line_bytes
        self.ways = ways
        # Each list holds only valid tags, oldest first.
        self.lines = [[] for _ in range(sets)]

    def mapping(self, addr):
        if addr < 0:
            raise ValueError("addresses must be unsigned")
        block, offset = divmod(addr, self.line_bytes)
        tag, index = divmod(block, len(self.lines))
        return tag, index, offset

    def read(self, addr):
        tag, index, _ = self.mapping(addr)
        valid = self.lines[index]
        hit = tag in valid
        if hit:
            valid.remove(tag)
        elif len(valid) == self.ways:
            valid.pop(0)
        valid.append(tag)
        return hit


def demo():
    trace = (0, 64, 0, 64, 0, 64)
    for name, sets, ways in (("direct", 4, 1), ("2-way", 2, 2)):
        model = Cache(16, sets, ways)
        hits = sum(model.read(addr) for addr in trace)
        print(f"{name}: {hits} hits, {len(trace) - hits} misses")


class Checks(unittest.TestCase):
    def test_cold_and_repeated(self):
        c = Cache(16, 4, 1)
        self.assertEqual([c.read(0) for _ in range(3)], [False, True, True])

    def test_byte_offsets(self):
        c = Cache(16, 4, 1)
        self.assertEqual(c.mapping(95), (1, 1, 15))
        self.assertEqual([c.read(x) for x in (16, 31, 32)], [False, True, False])

    def test_equal_capacity_conflict(self):
        trace = (0, 64, 0, 64, 0, 64)
        direct = Cache(16, 4, 1)
        two_way = Cache(16, 2, 2)
        self.assertEqual([direct.read(x) for x in trace], [False] * 6)
        self.assertEqual([two_way.read(x) for x in trace],
                         [False, False, True, True, True, True])

    def test_hit_refreshes_lru(self):
        c = Cache(16, 2, 2)
        # Blocks 0, 2 and 4 all map to set zero. Revisiting block zero
        # means block two is evicted before it, unlike FIFO.
        self.assertEqual([c.read(x) for x in (0, 32, 0, 64, 0, 32)],
                         [False, False, True, False, True, False])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        unittest.main(argv=[sys.argv[0], *sys.argv[2:]])
    else:
        demo()
