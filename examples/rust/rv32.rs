//! Teaching RV32I semantics for ADDI and BEQ only.
fn signed(x: u32, bits: u32) -> i32 {
    let sh = 32 - bits;
    ((x << sh) as i32) >> sh
}

fn branch_displacement(word: u32) -> i32 {
    let field = ((word >> 31 & 1) << 12)
        | ((word >> 7 & 1) << 11)
        | ((word >> 25 & 63) << 5)
        | ((word >> 8 & 15) << 1);
    signed(field, 13)
}

#[derive(Default)]
struct Core {
    pc: u32,
    reg: [u32; 32],
}

#[derive(Debug, PartialEq, Eq)]
enum Fault {
    MisalignedTarget,
    Unsupported,
}

impl Core {
    fn read(&self, n: usize) -> u32 {
        if n == 0 { 0 } else { self.reg[n] }
    }

    fn step(&mut self, word: u32) -> Result<(), Fault> {
        let a = self.read((word >> 15 & 31) as usize);
        let mut next = self.pc.wrapping_add(4);
        match (word & 127, word >> 12 & 7) {
            (0x13, 0) => {
                let dest = (word >> 7 & 31) as usize;
                if dest != 0 {
                    self.reg[dest] = a.wrapping_add_signed(signed(word >> 20, 12));
                }
            }
            (0x63, 0) => {
                let b = self.read((word >> 20 & 31) as usize);
                if a == b {
                    next = self.pc.wrapping_add_signed(branch_displacement(word));
                    if next % 4 != 0 {
                        return Err(Fault::MisalignedTarget);
                    }
                }
            }
            _ => return Err(Fault::Unsupported),
        }
        self.pc = next;
        Ok(())
    }
}

fn encode_beq(displacement: i32) -> u32 {
    assert!((-4096..=4094).contains(&displacement) && displacement % 2 == 0);
    let d = (displacement as u32) & 0x1fff;
    0x63 | ((d & 0x1000) << 19) | ((d & 0x800) >> 4)
        | ((d & 0x7e0) << 20) | ((d & 0x1e) << 7)
}

#[test]
fn all_displacements() {
    for disp in (-4096..4096).step_by(2) {
        assert_eq!(branch_displacement(encode_beq(disp)), disp);
    }
}

#[test]
fn all_addi_immediates() {
    for imm in -2048_i32..2048 {
        let mut m = Core::default();
        m.step(((imm as u32 & 0xfff) << 20) | 0x93).unwrap();
        assert_eq!(m.reg[1], imm as u32);
        assert_eq!(m.pc, 4);
    }
}

#[test]
fn fixed_words_and_errors() {
    let mut m = Core::default();
    m.step(0xfff00093).unwrap();
    assert_eq!(m.reg[1], u32::MAX);
    m.step(0x00108093).unwrap();
    assert_eq!(m.reg[1], 0);
    m.step(0x00100013).unwrap();
    assert_eq!(m.reg[0], 0);
    m.step(0x00000463).unwrap();
    assert_eq!(m.pc, 20);
    m.step(0xfe000ee3).unwrap();
    assert_eq!(m.pc, 16);
    assert_eq!(m.step(0x00000163), Err(Fault::MisalignedTarget));
    assert_eq!(m.pc, 16);
    m.reg[1] = 1;
    m.step(0x00100163).unwrap();
    assert_eq!(m.pc, 20);
    assert_eq!(m.step(0xffffffff), Err(Fault::Unsupported));
    assert_eq!(m.pc, 20);
}
