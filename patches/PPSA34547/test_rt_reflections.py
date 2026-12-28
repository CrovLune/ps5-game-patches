"""Execute original/modified sanitizers; the optional RT patch is separate from timing."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import struct
import unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_MEM_WRITE
from unicorn.x86_const import *

ROOT = Path(__file__).parent


@unittest.skipUnless(os.environ.get('CONTROL_IMAGE'), 'Set CONTROL_IMAGE to the documented original capture')
class ReflectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = Path(os.environ['CONTROL_IMAGE']).read_bytes()
        cls.manifest = json.loads((ROOT / 'rt-manifest.json').read_text())
        m = cls.manifest
        off = int(m['functionOffset'], 16)
        assert hashlib.sha256(cls.image[off:off + m['functionLength']]).hexdigest() == m['functionSha256']
        cls.original = cls.image[off:off + 0x90]
        code = bytearray(cls.original)
        for edit in m['edits']:
            address = int(edit['offset'], 16)
            before, after = bytes.fromhex(edit['original']), bytes.fromhex(edit['replacement'])
            assert len(before) == len(after) and cls.image[address:address + len(before)] == before
            if off <= address and address + len(before) <= off + len(code):
                code[address - off:address - off + len(before)] = after
        cls.modified = bytes(code)

    def execute(self, code, config):
        u = Uc(UC_ARCH_X86, UC_MODE_64)
        entry = int(self.manifest['functionOffset'], 16)
        page = entry & ~0xfff
        u.mem_map(page, 0x2000)
        u.mem_write(entry, code)
        u.mem_map(0x100000, 0x2000)
        u.mem_write(0x100000, bytes(config))
        u.mem_map(0x200000, 0x2000)
        stack = 0x201000
        stop = page + 0x1000
        u.mem_write(stack, struct.pack('<Q', stop))
        u.reg_write(UC_X86_REG_RSP, stack)
        u.reg_write(UC_X86_REG_RDI, 0x100000)
        kept = [UC_X86_REG_RBX, UC_X86_REG_RBP, UC_X86_REG_R12, UC_X86_REG_R13, UC_X86_REG_R14, UC_X86_REG_R15, UC_X86_REG_RDI]
        values = {r: 0x12340000 + i for i, r in enumerate(kept)}
        values[UC_X86_REG_RDI] = 0x100000
        for reg, value in values.items():
            u.reg_write(reg, value)
        writes = []
        u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, access, addr, size, value, data: writes.append((addr, size)))
        u.emu_start(entry, stop, count=100)
        self.assertEqual(u.reg_read(UC_X86_REG_RIP), stop)
        self.assertEqual(u.reg_read(UC_X86_REG_RSP), stack + 8)
        self.assertEqual({r: u.reg_read(r) for r in kept}, values)
        for address, size in writes:
            self.assertTrue(0x100000 <= address and address + size <= 0x100100 or address == stack - 8 and size == 8)
        return bytes(u.mem_read(0x100000, len(config)))

    def test_export_refuses_changed_function_or_helper_padding(self):
        import rt_reflections
        rt_reflections.verify(self.image)
        for edit in self.manifest['edits']:
            changed = bytearray(self.image)
            changed[int(edit['offset'], 16)] ^= 1
            with self.assertRaises(ValueError):
                rt_reflections.verify(changed)

    def test_only_reflection_changes_and_native_sanitization_survives(self):
        rng = random.Random(34547)
        boundaries = (0, 1, 127, 128, 129, 0x7fffffff, 0x80000000, 0xffffffff)
        count = 0
        for width, height in itertools.product(boundaries, repeat=2):
            for level in (0, 1, 2):
                config = bytearray(rng.randbytes(0x100))
                struct.pack_into('<I', config, 0x48, level)
                struct.pack_into('<II', config, 0xbc, width, height)
                original = self.execute(self.original, config)
                expected = bytearray(original)
                struct.pack_into('<I', expected, 0x48, 1)
                actual = self.execute(self.modified, config)
                self.assertEqual(actual, expected)
                self.assertEqual(struct.unpack_from('<I', actual, 0x60)[0], 0)
                count += 1
        self.assertEqual(count, 192)

@unittest.skipUnless(os.environ.get('CONTROL_IMAGE'), 'Set CONTROL_IMAGE to the documented original capture')
class DeviceInitTests(unittest.TestCase):
    def test_rt_only_query_keeps_separate_ml_query_and_disable_option(self):
        image = Path(os.environ['CONTROL_IMAGE']).read_bytes()
        entry, stop = 0x1dd4430, 0x1dd44c1
        patch = json.loads((ROOT / 'rt-manifest.json').read_text())['edits'][-1]
        for hardware, flags, modified in itertools.product((0, 1), (0, 2), (False, True)):
            with self.subTest(hardware=hardware, flags=flags, modified=modified):
                u = Uc(UC_ARCH_X86, UC_MODE_64)
                u.mem_map(entry & ~0xfff, 0x2000)
                u.mem_write(entry, image[entry:stop])
                if modified:
                    u.mem_write(int(patch['offset'], 16), bytes.fromhex(patch['replacement']))
                u.mem_map(0x5475000, 0x1000)
                u.mem_write(0x54756e0, struct.pack('<Q', 0x100000))
                u.mem_map(0x100000, 0x3000)
                u.mem_write(0x100000, struct.pack('<Q', 0xabcdef))
                u.mem_write(0x101000, bytes([flags]))
                u.mem_map(0x200000, 0x2000)
                u.reg_write(UC_X86_REG_RSP, 0x201000)
                u.reg_write(UC_X86_REG_RDI, 0x102000)
                u.reg_write(UC_X86_REG_RSI, 0x101000)
                calls = []
                targets = (0x3fb5230, 0x3fb9910, 0x3fb7100, 0x3fc6890,
                           0x3fc6a40, 0x401b760, 0x16e0, 0x1ddabd0)
                for target in targets:
                    page = target & ~0xfff
                    if not any(start <= page <= end for start, end, prot in u.mem_regions()):
                        u.mem_map(page, 0x1000)
                    u.mem_write(target, b'\xc3')
                def hook(uc, address, size, data):
                    if address in targets:
                        calls.append((address, uc.reg_read(UC_X86_REG_RDI)))
                        if address == 0x3fb7100:
                            uc.reg_write(UC_X86_REG_RAX, hardware)
                from unicorn import UC_HOOK_CODE
                u.hook_add(UC_HOOK_CODE, hook)
                u.emu_start(entry, stop, count=200)
                self.assertEqual(u.reg_read(UC_X86_REG_RIP), stop)
                requested = 0 if flags & 2 else (1 if modified else hardware)
                self.assertEqual(bytes(u.mem_read(0x1021c8, 1)), bytes([requested]))
                self.assertEqual(bytes(u.mem_read(0x101000, 1)), bytes([flags]))
                names = [address for address, arg in calls]
                self.assertEqual(0x3fc6890 in names, bool(requested))
                self.assertEqual(0x1ddabd0 in names, bool(hardware))
                self.assertEqual(0x401b760 in names, bool(hardware))
                if requested:
                    self.assertIn((0x3fc6a40, 1), calls)
                self.assertEqual(names.count(0x3fb7100), 1 if modified or flags & 2 else 2)


if __name__ == '__main__':
    unittest.main()
