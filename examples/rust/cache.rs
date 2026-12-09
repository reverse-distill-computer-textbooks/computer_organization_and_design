//! Read-only teaching model: line fill on a miss, true LRU within each set.

struct Cache {
    line_bytes: u64,
    ways: usize,
    // Only valid tags are present. Each set is ordered oldest to newest.
    lines: Vec<Vec<u64>>,
}

impl Cache {
    fn new(line_bytes: u64, sets: usize, ways: usize) -> Self {
        assert!(line_bytes > 0 && sets > 0 && ways > 0);
        Self { line_bytes, ways, lines: vec![Vec::new(); sets] }
    }

    fn mapping(&self, addr: u64) -> (u64, usize, u64) {
        let block = addr / self.line_bytes;
        let sets = self.lines.len() as u64;
        (block / sets, (block % sets) as usize, addr % self.line_bytes)
    }

    fn read(&mut self, addr: u64) -> bool {
        let (tag, index, _) = self.mapping(addr);
        let valid = &mut self.lines[index];
        let existing = valid.iter().position(|&t| t == tag);
        if let Some(i) = existing {
            valid.remove(i);
        } else if valid.len() == self.ways {
            valid.remove(0);
        }
        valid.push(tag);
        existing.is_some()
    }
}

fn main() {
    let trace = [0, 64, 0, 64, 0, 64];
    for (name, sets, ways) in [("direct", 4, 1), ("2-way", 2, 2)] {
        let mut model = Cache::new(16, sets, ways);
        let hits = trace.into_iter().filter(|&addr| model.read(addr)).count();
        println!("{name}: {hits} hits, {} misses", trace.len() - hits);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cold_and_repeated() {
        let mut c = Cache::new(16, 4, 1);
        assert_eq!([0, 0, 0].map(|addr| c.read(addr)), [false, true, true]);
    }

    #[test]
    fn byte_offsets() {
        let mut c = Cache::new(16, 4, 1);
        assert_eq!(c.mapping(95), (1, 1, 15));
        assert_eq!([16, 31, 32].map(|addr| c.read(addr)), [false, true, false]);
    }

    #[test]
    fn equal_capacity_conflict() {
        let trace = [0, 64, 0, 64, 0, 64];
        let mut direct = Cache::new(16, 4, 1);
        let mut two_way = Cache::new(16, 2, 2);
        assert_eq!(trace.map(|addr| direct.read(addr)), [false; 6]);
        assert_eq!(trace.map(|addr| two_way.read(addr)),
                   [false, false, true, true, true, true]);
    }

    #[test]
    fn hit_refreshes_lru() {
        let mut c = Cache::new(16, 2, 2);
        // Revisiting block zero protects it from eviction, unlike FIFO.
        assert_eq!([0, 32, 0, 64, 0, 32].map(|addr| c.read(addr)),
                   [false, false, true, false, true, false]);
    }
}
