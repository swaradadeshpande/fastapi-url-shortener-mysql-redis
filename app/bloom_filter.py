import math
import hashlib

class SimpleBloomFilter:
    """Pure Python Bloom Filter using double-hashing logic."""
    def __init__(self, expected_elements: int = 100000, false_positive_rate: float = 0.01):
        self.n = expected_elements
        self.p = false_positive_rate
        self.m = int(- (self.n * math.log(self.p)) / (math.log(2) ** 2))
        self.k = int((self.m / self.n) * math.log(2))
        self.bit_array = [0] * self.m

    def _hashes(self, item: str):
        hashes = []
        for i in range(self.k):
            digest = hashlib.sha256(f"{item}:{i}".encode('utf-8')).hexdigest()
            hash_val = int(digest, 16) % self.m
            hashes.append(hash_val)
        return hashes

    def add(self, item: str):
        for h in self._hashes(item):
            self.bit_array[h] = 1

    def contains(self, item: str) -> bool:
        for h in self._hashes(item):
            if self.bit_array[h] == 0:
                return False
        return True