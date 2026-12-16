from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh


class TestNovaScotiaExport(unittest.TestCase):
    def test_publisher_count(self):
        self.assertEqual(refresh.expected_rows(b'[{"count":"523822"}]'), 523822)
        for bad in (b'[]', b'[{"count":"1,000"}]', b'[{"count":0}]'):
            with self.assertRaises(ValueError):
                refresh.expected_rows(bad)

    def test_short_export_does_not_publish(self):
        raw = b'Fiscal Year,File No.,Location,Description,Contract Price\n2020,007,Here,Lot,"1,200"\n'
        with self.assertRaisesRegex(ValueError, "Expected 2"):
            list(refresh.provincial(raw, 2))
        item, = refresh.provincial(raw, 1)
        self.assertEqual((item['file'],item['price']), ('007','1,200'))
