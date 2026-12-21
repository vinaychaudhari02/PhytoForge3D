"""Compare a finished local rebuild to the archived quality checks."""
import csv
from pathlib import Path
import math

root = Path(__file__).resolve().parent
assert __debug__
for name, current in {
    'summary.csv': 'Detail/Packing/summary.csv',
    'crosscheck.csv': 'Detail/Packing/crosscheck.csv',
    'heads.csv': 'Detail/Packing/heads.csv',
    'before-fit.csv': 'Detail/Contacts/head_contacts.csv',
    'fitted.csv': 'Detail/Contacts/Fitted/head_contacts.csv',
    'wind_frames.csv': 'Detail/Wind/wind_frames.csv',
    'motion-check.csv': 'Production/Flex/motion-check.csv',
    'overlap.csv': 'Production/Flex/overlap.csv',
    'rover.csv': 'Production/Flex/summary.csv',
    'verification.json': 'Production/Variation/verification.json',
}.items():
    assert (root/'evidence'/name).read_bytes() == (root/current).read_bytes(), current
    print('Identical', current)
with (root/'evidence/blade_audit.csv').open() as f:
    baseline = list(csv.reader(f))[1:]
with (root/'Detail/Leaves/batch-0.csv').open() as f:
    rebuilt = list(csv.reader(f))
assert len(baseline) == len(rebuilt) == 145
for i, (a, b) in enumerate(zip(baseline,rebuilt),1):
    assert len(a) == len(b) and a[:5] == b[:5], i
    assert all(math.isclose(float(x),float(y),abs_tol=1e-8) for x,y in zip(a[5:],b[5:])), i
print('Matched blade audit across 145 frames')
