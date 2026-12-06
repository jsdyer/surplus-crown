from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from edition import atlas_links


class AtlasLinks(unittest.TestCase):
    def test_number_stays_in_its_region(self):
        provinces = {
            'Alberta':'AB', 'British Columbia':'BC', 'Manitoba':'MB', 'New Brunswick':'NB',
            'Newfoundland and Labrador':'NL', 'Northwest Territories':'NT', 'Nova Scotia':'NS',
            'Nunavut':'NU', 'Ontario':'ON', 'Prince Edward Island':'PE', 'Quebec':'QC',
            'Québec':'QC', 'Saskatchewan':'SK', 'Yukon':'YT',
        }
        for name, region in provinces.items():
            with self.subTest(name=name):
                links = atlas_links(dict(id='sale-00123', province=name, property='00123'))['atlas']
                self.assertEqual(links['compare'], f'/federal-property-atlas/compare/?region={region}&property=00123')
                self.assertEqual(links['search'], f'/federal-property-atlas/?region={region}&q=00123')

    def test_unnumbered_is_separate_and_has_no_parcel_search(self):
        links = atlas_links(dict(id='bank-CLC003', province='Alberta'))['atlas']
        self.assertEqual(links, dict(compare='/federal-property-atlas/compare/?region=AB&record=bank-CLC003'))

    def test_no_guess_for_unknown_or_provincial_sources(self):
        self.assertFalse(atlas_links(dict(id='bank-X', province='Unknown', property='123')))
        self.assertFalse(atlas_links(dict(id='ns-X', province='Nova Scotia', property='123')))
