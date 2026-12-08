"""Offline tests for tools/pchtxt2ips.py (no game files or original mod needed).

    python3 -m unittest discover -s tests -v
"""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import pchtxt2ips  # noqa: E402


def records(blob):
    assert blob[:5] == b'IPS32' and blob[-4:] == b'EEOF'
    out, i = [], 5
    while blob[i:i + 4] != b'EEOF':
        off, n = struct.unpack_from('>IH', blob, i)
        out.append((off, blob[i + 6:i + 6 + n]))
        i += 6 + n
    return out


class Pchtxt2IpsTest(unittest.TestCase):
    def write(self, text):
        f = tempfile.NamedTemporaryFile('w', suffix='.pchtxt', delete=False)
        f.write(text)
        f.close()
        self.addCleanup(os.unlink, f.name)
        return f.name

    def test_offset_shift_enabled_disabled_stop(self):
        p = self.write('@nsobid-ABCD0000\n'
                       '# info\n@flag offset_shift 0x100\n'
                       '// a\n@enabled\n00000010 1F2003D5\n'
                       '// b\n@disabled\n00000020 DEADBEEF\n'
                       '@enabled\n00000030 "hi\\n"\n@stop\n00000040 FFFFFFFF\n')
        bid, blob, _ = pchtxt2ips.convert([p])
        self.assertEqual(bid, 'ABCD0000')
        self.assertEqual(records(blob), [(0x110, bytes.fromhex('1F2003D5')), (0x130, b'hi\n')])
        self.assertEqual(pchtxt2ips.patch_file_name(bid), 'ABCD.ips32')

    def test_merge_adjacent_and_conflict(self):
        a = self.write('@nsobid-AB\n@enabled\n00000100 0102\n')
        b = self.write('@nsobid-AB00\n@enabled\n00000102 0304\n')
        _, blob, _ = pchtxt2ips.convert([a, b])
        self.assertEqual(records(blob), [(0x100, bytes.fromhex('01020304'))])
        c = self.write('@nsobid-AB\n@enabled\n00000101 FF\n')
        with self.assertRaises(ValueError):
            pchtxt2ips.convert([a, c])

    def test_build_id_mismatch(self):
        a = self.write('@nsobid-AB\n@enabled\n00000100 01\n')
        b = self.write('@nsobid-CD\n@enabled\n00000200 02\n')
        with self.assertRaises(ValueError):
            pchtxt2ips.convert([a, b])


if __name__ == '__main__':
    unittest.main()
