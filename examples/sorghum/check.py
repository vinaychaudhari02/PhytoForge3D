"""Check the archived evidence without Blender or third-party packages."""
import csv
import hashlib
import json
import statistics
from pathlib import Path
from Rebuild.design import generate, read

root = Path(__file__).resolve().parent
def table(name):
    with (root / 'evidence' / (name + '.csv')).open() as f:
        return list(csv.DictReader(f))

def series(name):
    rows = table(name)
    assert [int(r['frame']) for r in rows] == list(range(1, 146)), name
    return rows

assert __debug__, 'Run Python without -O'
records = generate()
assert sum(int(r['tillers']) for r in records) == 1699
assert sum(int(r['headed_tillers']) for r in records) == 1001
profiles = read('Genotypes.csv')
assert len(set(r['PI'] for r in profiles)) == 33
coverage = [sum(bool(r[key].strip()) for r in profiles)
            for key in ('grin_panicle_cm', 'grin_glume', 'grin_awn')]
assert coverage == [12, 8, 10]
assert sum(int(r['any_other']) for r in table('fitted')) == 664589
print('GRIN records with length, glume and awn entries', coverage)
summary = table('summary')
assert {r['plot'] for r in summary} == {r['plot'] for r in read('Genotypes.csv')}
assert all(int(r['before']) == int(r['omitted']) + int(r['retained']) for r in summary)
assert [sum(int(r[k]) for r in summary) for k in ('before','rotated','omitted','retained')] == [68318,12676,5895,62423]
heads = table('heads')
assert len(heads) == 1056 and {r['plant'] for r in heads} == {r['plant_id'] for r in records}
assert all(int(r['pairs']) == 0 for r in heads)
cross = table('crosscheck')
assert len(cross) == 628 and all(r['agree']=='1' and r['intersects']=='False' for r in cross)
for name, affected, conflicts in [('before-fit',973,14260),('fitted',0,0)]:
    rows = table(name)
    assert len(rows) == 2057 and sum(int(r['grains']) for r in rows) == 3892397
    assert sum(int(r['grain']) > 0 for r in rows) == affected
    assert sum(int(r['grain']) for r in rows) == conflicts
assert all(int(r['grain_pairs']) == 0 for r in series('wind_frames'))
blades = series('blade_audit')
means = [round(statistics.mean(int(r[k]) for r in blades),2) for k in ('before_pairs','after_pairs')]
assert means == [11598.61,1825.88]
assert min(int(r['after_pairs']) for r in blades) == 1140
assert max(int(r['after_pairs']) for r in blades) == 2948
assert all(int(r['same_shoot_pairs'])==0 for r in blades)
print('Mean intersecting leaf pairs per frame in the leaf study', means)
motion = series('motion-check')
for key in motion[0]:
    if key == 'frame':
        continue
    trace = [abs(float(r[key])) for r in motion]
    assert max(trace) > 0 and max(trace[0],trace[-1]) < 0.01
    print(key, round(max(trace),2), 'mm peak in G06')
assert not table('overlap') and int(table('rover')[0]['blades']) == 27
assert json.loads((root/'evidence/verification.json').read_text())['meshes'] == 2685
for line in (root/'checksums.sha256').read_text().splitlines():
    expected, name = line.split('  ',1)
    digest = hashlib.sha256()
    with (root/name).open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            digest.update(chunk)
    assert digest.hexdigest() == expected, name
print('Archived model inputs and reports passed. This check does not run Blender.')
