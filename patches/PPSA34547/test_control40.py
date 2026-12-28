"""Execute the actual original/patched timing instructions from an external capture."""
import os
from pathlib import Path
import struct
import unittest

import control40


@unittest.skipUnless(os.environ.get('CONTROL_IMAGE'), 'Set CONTROL_IMAGE to the owned, clean flat main-image capture')
class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = Path(os.environ['CONTROL_IMAGE']).read_bytes()
        control40.verify(cls.image)
        cls.patched = bytearray(cls.image)
        for edit in control40.manifest()['edits']:
            address = int(edit['offset'], 16)
            replacement = bytes.fromhex(edit['replacement'])
            cls.patched[address:address + len(replacement)] = replacement

    def cpu(self, code, page):
        from unicorn import Uc, UC_ARCH_X86, UC_MODE_64
        from unicorn.x86_const import UC_CPU_X86_HASWELL
        cpu = Uc(UC_ARCH_X86, UC_MODE_64)
        cpu.ctl_set_cpu_model(UC_CPU_X86_HASWELL)
        cpu.mem_map(page, 0x1000)
        cpu.mem_write(page, bytes(code[page:page + 0x1000]))
        cpu.mem_map(0x100000, 0x1000)
        cpu.mem_map(0x200000, 0x1000)
        return cpu

    def policy(self, image, mode, supported):
        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
        from unicorn.x86_const import UC_X86_REG_R15, UC_X86_REG_R14, UC_X86_REG_R12, UC_X86_REG_RSP, UC_X86_REG_RDX, UC_X86_REG_RAX
        cpu = self.cpu(image, 0x194b000)
        cpu.mem_map(0x1dcb000, 0x1000)
        cpu.mem_write(0x1dcb570, b'\xc3')  # Capability query is mocked; guest branch instructions are real.
        def capability(c, address, size, data):
            if address == 0x1dcb570:
                c.reg_write(UC_X86_REG_RDX, 4 | ((1 << 32) if supported else 0))
        writes = []
        cpu.hook_add(UC_HOOK_CODE, capability)
        cpu.hook_add(UC_HOOK_MEM_WRITE, lambda c, access, a, n, v, data: writes.append((a, n)))
        settings = bytearray(0x180)
        struct.pack_into('<I', settings, 0xa4, mode)
        struct.pack_into('<f', settings, 0x124, 360.0)
        cpu.mem_write(0x100000, bytes(settings))
        cpu.reg_write(UC_X86_REG_R15, 0x100000)
        cpu.reg_write(UC_X86_REG_R14, 1 << 32)
        cpu.reg_write(UC_X86_REG_R12, 0x1234)
        cpu.reg_write(UC_X86_REG_RSP, 0x200800)
        cpu.emu_start(0x194b168, 0x194b1b5, count=100)
        # Float load/mutex release are outside the changed integer branch; execute its real packing tail.
        cpu.emu_start(0x194b1d0, 0x194b1d6, count=10)
        self.assertEqual(bytes(cpu.mem_read(0x100000, len(settings))), bytes(settings))
        self.assertTrue(all(0x200000 <= a and a + n <= 0x201000 for a, n in writes))
        return cpu.reg_read(UC_X86_REG_RAX)

    def test_quality_reuses_native_balanced_policy_without_changing_settings(self):
        for supported in (False, True):
            with self.subTest(supported=supported):
                original_quality = self.policy(self.image, 2, supported)
                native_balanced = self.policy(self.image, 3, supported)
                patched_quality = self.policy(self.patched, 2, supported)
                self.assertEqual(original_quality, 2 << 32)
                self.assertEqual(patched_quality, native_balanced)
                self.assertEqual(patched_quality, (3 << 32) | 1 if supported else 2 << 32)
        for mode in (0, 1, 3, 4, 8, 0xffffffff):
            for supported in (False, True):
                self.assertEqual(self.policy(self.image, mode, supported), self.policy(self.patched, mode, supported))

    def fallback(self, image, result, desired, actual, divisor):
        from unicorn import UC_HOOK_MEM_WRITE
        from unicorn.x86_const import UC_X86_REG_RAX, UC_X86_REG_RBX, UC_X86_REG_R12, UC_X86_REG_R15, UC_X86_REG_ESI
        cpu = self.cpu(image, 0x1dd3000)
        cpu.mem_map(0x56e1000, 0x1000)
        cpu.mem_write(0x56e1ea0, struct.pack('<I', 0x12345678))
        cpu.mem_write(0x100000, struct.pack('<I', desired))
        cpu.reg_write(UC_X86_REG_RBX, 0x100000)
        cpu.reg_write(UC_X86_REG_R12, actual)
        cpu.reg_write(UC_X86_REG_R15, divisor)
        cpu.reg_write(UC_X86_REG_RAX, result)
        writes = []
        cpu.hook_add(UC_HOOK_MEM_WRITE, lambda c, access, a, n, v, data: writes.append((a, n)))
        cpu.emu_start(0x1dd3779, 0x1dd37c4, count=150)
        self.assertFalse(writes)
        self.assertEqual(cpu.reg_read(UC_X86_REG_RBX), 0x100000)
        self.assertEqual(cpu.reg_read(UC_X86_REG_R12), actual)
        return cpu.reg_read(UC_X86_REG_ESI)

    def test_output_success_failure_and_fallback_cadences_actual_instructions(self):
        cases = 0
        for result in (0, 1, 0x80020005):
            for desired in (0, 1, 2):
                for actual in (1, 13):
                    for divisor in (0, 1, 2, 3, 4, 5, 0xffffffff):
                        adjusted = divisor
                        if result:
                            if desired == 1 and actual != 13:
                                adjusted = divisor // 2 + divisor % 2
                            elif desired == 0 and actual == 13:
                                adjusted = (divisor * 2) & 0xffffffff
                        expected = min(adjusted, 4) - 1 if adjusted else 0
                        with self.subTest(result=result, desired=desired, actual=actual, divisor=divisor):
                            new = self.fallback(self.patched, result, desired, actual, divisor)
                            self.assertEqual(new, expected)
                            old = self.fallback(self.image, result, desired, actual, divisor)
                            if not (result and desired == 1 and actual != 13 and divisor % 2):
                                self.assertEqual(new, old)
                        cases += 1
        self.assertEqual(cases, 126)
        self.assertEqual(self.fallback(self.patched, 1, 1, 1, 3), 1)  # 60 Hz / (1 + 1) = 30.
        self.assertEqual(self.fallback(self.patched, 0, 1, 13, 3), 2)  # 120 Hz / (2 + 1) = 40.

    def test_changed_original_refused(self):
        image = bytearray(self.image)
        image[0x194b177] ^= 1
        with self.assertRaises(ValueError):
            control40.verify(bytes(image))


if __name__ == '__main__':
    unittest.main()
