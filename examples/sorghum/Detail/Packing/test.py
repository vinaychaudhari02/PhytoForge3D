from evaluate import *

p = Path(__file__).resolve().parent
data = np.load(p / "packed.npz")
before = np.load(p.parent / "Overlap/revised.npz")
plan = np.load(p / "plan.npz")
rows = []
total = []
names = {
    row["plot"]: row["genotype"]
    for row in csv.DictReader(open(p.parents[1] / "data/Genotypes.csv"))
}
for key in sorted(names):
    pose = plan[key + "pose"]
    rot = plan[key + "rot"]
    old = np.concatenate([before[key + str(i)] for i in range(4)]).astype(float)
    new = np.concatenate([data[key + str(i)] for i in range(4)])
    anchor = old[:, :9].mean(1, keepdims=True)
    expected = ((old - anchor) @ rot.transpose(0, 2, 1) + anchor)[pose >= 0]
    assert np.max(abs(new - expected)) < 1e-6 and np.allclose(before[key], data[key])
    results = list(run(data, key))
    rows += results
    total.append(
        dict(
            plot=key,
            genotype=names[key],
            before=len(pose),
            rotated=int((pose > 0).sum()),
            omitted=int((pose < 0).sum()),
            retained=len(new),
            retention_pct=round(100 * len(new) / len(pose), 2),
            pairs=sum(r["pairs"] for r in results),
        )
    )
for file, a in [("heads", rows), ("summary", total)]:
    with open(p / (file + ".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(a[0]))
        w.writeheader()
        w.writerows(a)
print(
    len(rows),
    {
        k: sum(a[k] for a in total)
        for k in ["before", "rotated", "omitted", "retained", "pairs"]
    },
)
assert len(rows) == 1056 and not sum(a["pairs"] for a in total)
