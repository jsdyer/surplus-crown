import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import refresh

HEADER = (b"Property-Number,Street-address-Adresse-municipale-eng,City-Ville,"
          b"Province-territory-Province-territoire-eng,Price-Prix,"
          b"Current-Recent-use-Utilisation-actuelle-recente-eng,"
          b"Type-listing-Type-inscription-eng\n").replace(b"actuelle-recente", "actuelle-récente".encode())
ROW = b'00123,"Main, Unit 5",Winnipeg,Manitoba,400,Office,Sale\n'


class SaleDownloadTest(unittest.TestCase):
    @patch("refresh.time.sleep")
    @patch("refresh.source")
    def test_recovers_after_a_timeout_but_does_not_mask_a_second_failure(self, source, sleep):
        source.side_effect = [URLError(TimeoutError()), HEADER + ROW]
        self.assertEqual(refresh.sale_download(), HEADER + ROW)
        self.assertEqual(source.call_count, 2)
        sleep.assert_called_once()
        source.reset_mock()
        source.side_effect = [TimeoutError(), TimeoutError()]
        with self.assertRaises(TimeoutError):
            refresh.sale_download()
        self.assertEqual(source.call_count, 2)

    @patch("refresh.time.sleep")
    @patch("refresh.source")
    def test_sales_table_retry_repeats_only_the_independent_check(self, source, sleep):
        table = (refresh.SALE_TABLE, "sale-list.html")
        source.side_effect = [TimeoutError(), b"table"]
        self.assertEqual(refresh.download(*table), b"table")
        self.assertEqual([call.args for call in source.call_args_list], [table, table])
        sleep.assert_called_once_with(5)

    @patch("refresh.time.sleep")
    @patch("refresh.source")
    def test_incomplete_verification_cannot_publish_a_disappearance(self, source, sleep):
        source.side_effect = [HTTPError(refresh.SALE_TABLE, 503, "", {}, None), TimeoutError()]
        with self.assertRaises(TimeoutError):
            refresh.download(refresh.SALE_TABLE, "sale-list.html")
        self.assertEqual(source.call_count, 2)

    @patch("refresh.source")
    def test_missing_resource_is_not_retried(self, source):
        source.side_effect = HTTPError(refresh.SALE, 404, "absent", {}, None)
        with self.assertRaises(HTTPError):
            refresh.sale_download()
        self.assertEqual(source.call_count, 1)

    @patch("refresh.elements", return_value=[])
    def test_do_not_archive_from_an_empty_or_ambiguous_file(self, elements):
        for bad in (b"", HEADER, HEADER + ROW + ROW, HEADER + b"1,short\n",
                    HEADER + ROW.rstrip() + b",unexpected\n"):
            with self.assertRaises(ValueError):
                refresh.offers(bad, b"")
        row, = refresh.offers(HEADER + ROW, b"")
        self.assertEqual(row["id"], "sale-00123")
