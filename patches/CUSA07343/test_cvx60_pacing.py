"""Run actual wait loops selected by the emitted late-frame tail jump.

Graphics/device work before each wait is outside this focused timing test. A
simulated vblank arrives after an unsatisfied wait polls again. No R5900 SQ/LQ,
renderer callbacks or hardware DMA are emulated.
"""
import os
from pathlib import Path
import re
import struct
import unittest
import sony_cvx60


@unittest.skipUnless(os.environ.get('CVX_PAL_RAM') and os.environ.get('CVX60_PNACH'),
                     'Set CVX_PAL_RAM and CVX60_PNACH to external verified inputs')
class PacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ram = Path(os.environ['CVX_PAL_RAM']).read_bytes()
        pnach = Path(os.environ['CVX60_PNACH']).read_bytes()
        source, _ = sony_cvx60.generate(cls.ram, pnach)
        body = re.search(r'local payload = \{(.*?)\n\}', source, re.S).group(1)
        cls.payload = b''.join(struct.pack('<I', int(word, 16))
                               for word in re.findall(r'0x([0-9A-Fa-f]{8})', body))

    def wait(self, target, elapsed):
        from unicorn import Uc, UC_ARCH_MIPS, UC_MODE_MIPS64, UC_MODE_LITTLE_ENDIAN, UC_HOOK_MEM_READ
        from unicorn.mips_const import UC_MIPS_REG_PC, UC_MIPS_REG_V0
        cpu = Uc(UC_ARCH_MIPS, UC_MODE_MIPS64 | UC_MODE_LITTLE_ENDIAN)
        cpu.mem_map(0x1144000, 0x1000)
        if target == 0x1e7af78:  # CVX60 custom one-refresh swap
            cpu.mem_map(0x1e7a000, 0x2000)
            cpu.mem_write(0x1e78000 + 0x2fe4, self.payload[0x2fe4:0x300c])
            entry, stop = 0x1e7afe4, 0x1e7b00c
            cpu.reg_write(UC_MIPS_REG_V0, 0x1144398)
        elif target == 0x2e89f0:  # native Ps2SwapDBuff two-refresh wait
            cpu.mem_map(0x2e8000, 0x1000)
            cpu.mem_write(0x2e8a30, self.ram[0x2e8a30:0x2e8a4c])
            entry, stop = 0x2e8a38, 0x2e8a4c
        else:
            self.fail('Late fallback targets an unknown pacing routine')
        cpu.mem_write(0x1144398, struct.pack('<I', elapsed))
        ticks, polls = [elapsed], [0]
        def read(uc, access, address, size, value, data):
            if address == 0x1144398:
                if polls[0]:
                    ticks[0] += 1
                    uc.mem_write(address, struct.pack('<I', ticks[0]))
                polls[0] += 1
        cpu.hook_add(UC_HOOK_MEM_READ, read)
        cpu.emu_start(entry, stop, count=100)
        self.assertEqual(cpu.reg_read(UC_MIPS_REG_PC), stop)
        return ticks[0]

    def late_target(self):
        jump = struct.unpack_from('<I', self.payload, 0x3594)[0]
        self.assertEqual(jump >> 26, 2)  # unconditional MIPS J, delay slot retained
        return (jump & 0x3ffffff) << 2

    def test_one_elapsed_refresh_cannot_finish_a_logic_tick(self):
        self.assertEqual(self.wait(self.late_target(), 1), 2)

    def test_normal_interpolation_keeps_each_custom_swap_at_one_refresh(self):
        self.assertEqual(self.wait(0x1e7af78, 0), 1)

    def test_late_fallback_adds_no_wait_after_two_or_more_refreshes(self):
        for elapsed in (2, 3):
            with self.subTest(elapsed=elapsed):
                self.assertEqual(self.wait(self.late_target(), elapsed), elapsed)


if __name__ == '__main__':
    unittest.main()
