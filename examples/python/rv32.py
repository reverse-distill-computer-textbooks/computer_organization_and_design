"""Teaching RV32I semantics for ADDI and BEQ only. No loader or simulator of timing."""
import unittest


def signed(x, bits):
    x &= (1 << bits) - 1
    sign = 1 << (bits - 1)
    return (x ^ sign) - sign


def branch_displacement(word):
    """Reconstruct B-immediate, including the implicit low zero."""
    field = ((word >> 31 & 1) << 12 | (word >> 7 & 1) << 11
             | (word >> 25 & 63) << 5 | (word >> 8 & 15) << 1)
    return signed(field, 13)


class Core:
    def __init__(self):
        self.pc = 0
        self.reg = [0] * 32

    def step(self, word):
        if not 0 <= word < (1 << 32):
            raise ValueError("not a 32-bit instruction")
        opcode, funct3 = word & 127, (word >> 12) & 7
        src1 = (word >> 15) & 31
        a = 0 if src1 == 0 else self.reg[src1]
        next_pc = (self.pc + 4) & 0xffffffff
        if (opcode, funct3) == (0x13, 0):
            dest = (word >> 7) & 31
            if dest:
                self.reg[dest] = (a + signed(word >> 20, 12)) & 0xffffffff
        elif (opcode, funct3) == (0x63, 0):
            src2 = (word >> 20) & 31
            b = 0 if src2 == 0 else self.reg[src2]
            if a == b:
                next_pc = (self.pc + branch_displacement(word)) & 0xffffffff
                if next_pc % 4:
                    raise ValueError("taken branch has a misaligned target")
        else:
            raise ValueError("instruction not modeled")
        self.pc = next_pc


def encode_beq(displacement, rs1=0, rs2=0):
    # Test-only helper, not an assembler.
    if not -4096 <= displacement <= 4094 or displacement % 2:
        raise ValueError("out of range for a B-immediate")
    d = displacement & 0x1fff
    return (
        0x63 | rs1 << 15 | rs2 << 20 | (d & 0x1000) << 19
        | (d & 0x800) >> 4 | (d & 0x7e0) << 20 | (d & 0x1e) << 7
    )


class Tests(unittest.TestCase):
    def test_all_displacements(self):
        for displacement in range(-4096, 4096, 2):
            self.assertEqual(branch_displacement(encode_beq(displacement)), displacement)

    def test_all_addi_immediates(self):
        for imm in range(-2048, 2048):
            m = Core()
            m.step(((imm & 0xfff) << 20) | 0x93)  # addi x1,x0,imm
            self.assertEqual(m.reg[1], imm % (1 << 32))
            self.assertEqual(m.pc, 4)

    def test_fixed_words_and_errors(self):
        m = Core()
        m.step(0xfff00093)  # addi x1,x0,-1
        self.assertEqual(m.reg[1], 0xffffffff)
        m.step(0x00108093)  # addi x1,x1,1
        self.assertEqual(m.reg[1], 0)
        m.step(0x00100013)  # discarded destination x0
        self.assertEqual(m.reg[0], 0)
        m.step(0x00000463)  # beq x0,x0,+8 from PC 12
        self.assertEqual(m.pc, 20)
        m.step(0xfe000ee3)  # beq x0,x0,-4 from PC 20
        self.assertEqual(m.pc, 16)
        with self.assertRaises(ValueError):
            m.step(0x00000163)  # BEQ +2 taken but outside IALIGN=32
        self.assertEqual(m.pc, 16)
        m.reg[1] = 1
        m.step(0x00100163)  # BEQ +2 not taken; no alignment exception
        self.assertEqual(m.pc, 20)
        with self.assertRaises(ValueError):
            m.step(0xffffffff)
        self.assertEqual(m.pc, 20)


if __name__ == "__main__":
    unittest.main(verbosity=2)
