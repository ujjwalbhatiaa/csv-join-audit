import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from join_audit import audit, load_keys


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        self.left = Path(self.root.name) / 'left.csv'
        self.right = Path(self.root.name) / 'right.csv'

    def test_matches_multiply_and_unmatched_count(self):
        result = audit(Counter({('a',): 2, ('b',): 1}), Counter({('a',): 3, ('c',): 2}), 1, 1)
        self.assertEqual((result['inner_join_rows'], result['left_join_rows'], result['full_join_rows']), (6, 8, 11))
        self.assertEqual(result['many_to_many_keys'], 1)

    def test_no_shared_keys(self):
        self.assertEqual(audit(Counter({('a',): 3}), Counter({('b',): 1}))['full_join_rows'], 4)

    def test_blank_keys_never_match(self):
        self.assertEqual(audit(Counter(), Counter(), 2, 3)['inner_join_rows'], 0)
        self.assertEqual(audit(Counter(), Counter(), 2, 3)['full_join_rows'], 5)

    def test_composite_keys_preserve_commas_and_spaces(self):
        self.left.write_text('name,site\n"a,b", Toronto\n"a,b",Toronto\n,London\n')
        keys, blanks = load_keys(self.left, ['name', 'site'])
        self.assertEqual(keys, {('a,b', ' Toronto'): 1, ('a,b', 'Toronto'): 1})
        self.assertEqual(blanks, 1)

    def test_missing_key(self):
        self.left.write_text('foo\nabc\n')
        with self.assertRaisesRegex(ValueError, 'missing key columns'):
            load_keys(self.left, ['id'])

    def test_bad_width(self):
        self.left.write_text('id,item\n1\n')
        with self.assertRaisesRegex(ValueError, 'incorrect field count'):
            load_keys(self.left, ['id'])

    def test_duplicate_headers(self):
        self.left.write_text('id,id\na,b\n')
        with self.assertRaisesRegex(ValueError, 'duplicate column names'):
            load_keys(self.left, ['id'])

    def test_cli_exit_and_no_row_values(self):
        self.left.write_text('id\nsynthetic-key\nsynthetic-key\n')
        self.right.write_text('id\nsynthetic-key\n')
        script = Path(__file__).with_name('join_audit.py')
        command = [sys.executable, str(script), str(self.left), str(self.right), '--key', 'id', '--expect']
        for expectation, status in [('many-to-one', 0), ('one-to-one', 1)]:
            run = subprocess.run(command + [expectation], capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, status)
            self.assertNotIn('synthetic-key', run.stdout)
            self.assertEqual(json.loads(run.stdout)['inner_join_rows'], 2)


if __name__ == '__main__':
    unittest.main()
