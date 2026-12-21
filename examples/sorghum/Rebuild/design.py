"""Generate seeded main-head parameters without requiring the original photo guide."""
from pathlib import Path
import csv
import random

root = Path(__file__).resolve().parents[1]
def read(name):
    with (root / 'data' / name).open() as f:
        return list(csv.DictReader(f))

def generate():
    plants = read('Plants.csv')
    profiles = read('Genotypes.csv')
    assert len(profiles) == len({r['plot'] for r in profiles}) == 33
    assert len(plants) == len({p['plant_id'] for p in plants}) == 1056
    assert {int(p['instance_id']) for p in plants} == set(range(1, 1057))
    records = []
    for r in profiles:
        group = [p for p in plants if p['plot'] == r['plot']]
        assert {(int(p['row']),int(p['plant'])) for p in group} == {
            (i,j) for i in range(1,5) for j in range(1,9)}
        L = float(r["model_panicle_cm"])
        R = float(r["model_spread_radius_cm"])
        A = float(r["model_axis_curve_deg"])
        for p in group:
            assert p['PI'] == r['PI'] and p['genotype'] == r['genotype']
            assert 0 <= int(p['headed_tillers']) <= int(p['tiller_count'])
            row = int(p["row"])
            col = int(p["plant"])
            seed = 70000 + int(p["instance_id"])
            rng = random.Random(seed)
            scale = float(p["scale"])
            length = L * scale * rng.uniform(0.96, 1.04)
            radius = R * scale * rng.uniform(0.91, 1.09)
            bend = max(0, A + rng.uniform(-5, 5))
            records.append(
                dict(
                    plant_id=p["plant_id"],
                    plot=r["plot"],
                    genotype=r["genotype"],
                    PI=r["PI"],
                    row=row,
                    plant=col,
                    original_form=p["form"],
                    original_scale=p["scale"],
                    tillers=p["tiller_count"],
                    headed_tillers=p["headed_tillers"],
                    model_shape=r["model_form"],
                    baseline_length_cm=L,
                    grin_length_cm=r["grin_panicle_cm"],
                    proposed_length_cm=round(length, 3),
                    proposed_radius_cm=round(radius, 3),
                    proposed_bend_deg=round(bend, 2),
                    seed=seed,
                    source="Synthetic main panicle design",
                )
            )
    return records

if __name__ == '__main__':
    records = generate()
    out = root / 'Rebuilt' / 'Panicle designs.csv'
    out.parent.mkdir(exist_ok=True)
    with out.open('w', newline='') as f:
        writer = csv.DictWriter(f, records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(len(records), 'designs written to', out)
