from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from reconcile import check_land_bank, check_sales, check_prior, verify_counts
from refresh import archive, confirm_sales, SALE_TABLE
from unittest.mock import patch
from urllib.error import HTTPError, URLError

HTML = b"""<table><tr><th>Province/territory</th><th>City</th><th>Street address</th>
<th>Type of listing</th><th>Price</th></tr>
<tr><td>Ontario</td><td>Example-Town</td><td>2&nbsp;Main</td><td>Land</td><td>$1,400</td></tr>
<tr><td>Manitoba</td><td>Brandon</td><td>3 Main</td><td>Office</td><td>$5,000</td></tr></table>"""
SALES = [
    dict(province='Manitoba',place='Brandon',title='3 Main',use='Office',price='5000'),
    dict(province='Ontario',place='Example Town',title='2 Main',use='Land (vacant)',price='1400')]

def feature(key):
    return {'attributes':{'objectid':key}}


class CheckDownloads(unittest.TestCase):
    def test_independent_sale_list_matches_after_reorder_but_not_loss_or_substitution(self):
        self.assertEqual(check_sales(SALES,HTML),2)
        for rows in (SALES[:1], SALES[:1]*2, [SALES[0],dict(SALES[1],price='5000')]):
            with self.assertRaisesRegex(ValueError,'disagree'):
                check_sales(rows,HTML)

    @patch('refresh.download')
    def test_table_timeout_requires_both_an_unchanged_csv_and_recent_independent_proof(self, fetch):
        rows = [dict(row, id=f'sale-{i}', property=str(i), status='Listed for sale')
                for i, row in enumerate(SALES)]
        prior = {row['id']: row.copy() for row in rows}
        fetch.return_value = HTML
        n, proof = confirm_sales(rows, b'csv', prior, {}, '2026-12-24')
        self.assertFalse(proof['sale_table_retained'])
        previous = dict(retrieved='2026-12-24', checks=['2026-12-24'],
                        reconciliation=dict(proof, sales=n, sale_table=SALE_TABLE))
        fetch.side_effect = URLError(TimeoutError())
        count, reused = confirm_sales(rows, b'csv', prior, previous, '2027-01-01')
        self.assertEqual(count, n)
        self.assertTrue(reused['sale_table_retained'])
        self.assertEqual(reused['sale_table_checked'], '2026-12-24')
        previous['reconciliation'].update(reused)
        previous.update(retrieved='2027-01-01', checks=['2026-12-24','2027-01-01'])
        for raw, today in ((b'changed','2027-01-01'), (b'csv','2027-01-02'), (b'csv','2026-12-23')):
            with self.assertRaises(URLError):
                confirm_sales(rows, raw, prior, previous, today)
        for changed in (rows[:1], [dict(rows[0],price='400'),rows[1]], [dict(rows[0],id='sale-6'),rows[1]]):
            with self.assertRaises(ValueError):
                confirm_sales(changed, b'csv', prior, previous, '2027-01-01')
        fetch.side_effect = HTTPError(SALE_TABLE, 403, 'denied', {}, None)
        with self.assertRaises(HTTPError):
            confirm_sales(rows, b'csv', prior, previous, '2027-01-01')
        fetch.side_effect = None
        fetch.return_value = HTML.replace(b'1,400', b'1,500')
        with self.assertRaisesRegex(ValueError, 'disagree'):
            confirm_sales(rows, b'csv', prior, previous, '2027-01-01')
        fetch.return_value = HTML
        _, fresh = confirm_sales(rows, b'csv', prior, previous, '2027-01-02')
        self.assertFalse(fresh['sale_table_retained'])
        self.assertEqual(fresh['sale_table_checked'], '2027-01-02')

    def test_land_bank_rejects_a_complete_row_lost_or_replaced(self):
        index = dict(objectIdFieldName='objectid',objectIds=[1,2])
        def check(ids):
            return check_land_bank(dict(objectIdFieldName='objectid',features=list(map(feature,ids))),index)
        self.assertEqual(check([2,1]),2)
        for ids in ([1],[2,2],[1,3],[1,None]):
            with self.assertRaises(ValueError):
                check(ids)


class CompareListings(unittest.TestCase):
    def setUp(self):
        self.current = [dict(id='bank-'+key,property='00011',status='Open',kind='Housing land bank',
                             title='Site',address=key+' Main',place='Example',province='Ontario')
                        for key in ('01','02')]
        self.prior = {r['id']:r for r in archive(deepcopy(self.current),{},'2026-10-01')}

    def test_reordering_preserves_history_and_only_changed_row_gains_a_state(self):
        self.current.reverse()
        self.current[0]['status']='Completed'
        rows=archive(self.current,self.prior,'2026-11-01')
        self.assertEqual([(r['id'],len(r['history'])) for r in rows],[('bank-02',2),('bank-01',1)])

    def test_key_reuse_and_changed_key_fail_even_with_constant_row_count(self):
        for patch in (dict(address='02 Main'),dict(property='11'),dict(id='bank-05')):
            rows=deepcopy(self.current)
            rows[0].update(patch)
            with self.assertRaises(ValueError):
                archive(rows,self.prior,'2026-11-01')

    def test_malformed_prior_history_or_output_count_cannot_publish(self):
        rows=list(self.prior.values())
        meta=dict(checks=['2026-10-01'],count=2,retrieved='2026-10-01')
        check_prior(rows,meta)
        with self.assertRaises(ValueError):
            check_prior(rows[:1]*2,meta)
        with self.assertRaises(ValueError):
            check_prior([dict(rows[0],status='Completed'),rows[1]],meta)
        evidence=dict(sales=0,housing=2,provincial=0,output_rows=2,input_rows=2,retained_unlisted=0)
        verify_counts(rows,evidence)
        with self.assertRaisesRegex(ValueError,'counts'):
            verify_counts(rows,dict(evidence,sales=1,housing=1))
