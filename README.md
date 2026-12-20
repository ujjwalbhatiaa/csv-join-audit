# CSV Join Audit

Check a CSV join before running it. This Python CLI reports duplicate keys, unmatched rows, and the exact sizes of inner, left, and full joins without building the joined table. The report contains counts, never raw keys or row values.

```sh
python join_audit.py orders.csv customers.csv --key customer_id --expect many-to-one
python join_audit.py before.csv after.csv --key account_id --key date
python -m unittest -v
```

With `--expect many-to-one`, right-side duplicate keys trigger exit code 1 so the command can be used as a pipeline check. `one-to-many` checks the left side, `one-to-one` checks both. Invalid input exits 2. For two rows for an ID on the left and three on the right, the inner join contributes six rows. Empty key components are treated as missing and never match; other strings, including spaces and leading zeros, are compared exactly. Unique-key counters bound memory by distinct keys, not the number of joined rows. Use UTF-8 CSVs with a header. Requires Python 3.9 or newer and no third-party packages.

AI-assisted portfolio project. Test records are synthetic.
