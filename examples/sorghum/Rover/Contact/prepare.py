from pathlib import Path
import numpy as np, csv, json, sys

p = Path(__file__).resolve().parent
root = p.parents[1] / "Detail"
rows = list(csv.DictReader(open(root / "Wind/plants.csv")))
D = np.load(root / "Wind/after.npz")
M = D["mat"].astype(float)
weights = D["weights"]
control = np.load(root / "Leaves/control.npy", mmap_mode="r")
modes = np.load(root / "Leaves/modes.npy")
widths = np.array([7 if r["class"] == "sorghum" else 5 for r in rows])
ends = np.cumsum(np.where(widths == 7, 1771, 715))
starts = ends - np.where(widths == 7, 1771, 715)


def grid(j):
    w = widths[j]
    keys = control[:, starts[j] : ends[j]].reshape(9, 11, -1, w, 3)
    coeff = np.column_stack([np.ones(145), weights[:, int(rows[j]["mesh"])], modes])
    return (coeff @ keys.reshape(9, -1)).reshape(145, 11, -1, w, 3)


def make(plot):
    group = [j for j, r in enumerate(rows) if r["object"].startswith(plot + "_")]
    mains = [j for j in group if widths[j] == 7]
    assert len(mains) == 32
    loc = M[0, mains, :3, 3]
    offset = np.array([np.median(loc[:, 0]), loc[:, 1].min(), np.median(loc[:, 2])])
    pack = dict(plot=plot, offset=offset.tolist(), leaves=[], stems=[])
    for j in group:
        T = M[:, j]
        base = T[0, :3, 3] - offset
        if abs(base[0]) > 1.2:
            continue
        w = widths[j]
        G = grid(j)
        world = (
            G @ T[:, None, None, :3, :3].transpose(0, 1, 2, 4, 3)
            + (T[:, :3, 3] - offset)[:, None, None, None]
        )
        pack["stems"].append([base.tolist(), world[0, :, 0, w // 2].tolist()])
        for l in range(11):
            a = world[:, l]
            c = a[:, :, w // 2]
            r = np.linalg.norm(a - c[:, :, None], axis=3).max(2)
            if not np.any(
                (np.abs(c[:, :, 0]) < 0.40 + r)
                & (c[:, :, 2] < 0.61 + r)
                & (c[:, :, 2] > -0.04 - r)
            ):
                continue
            half = (a[:, :, -1] - a[:, :, 0]) * 0.5
            d = np.concatenate([c, half, r[:, :, None]], axis=2)
            length = np.linalg.norm(np.diff(c[0], axis=0), axis=1)
            area = np.sum(length * (r[0, 1:] + r[0, :-1]))
            pack["leaves"].append(
                dict(
                    shoot=int(j),
                    rank=l,
                    name=rows[j]["object"],
                    length=length.sum(),
                    area=area,
                    points=np.round(d, 5).tolist(),
                )
            )
    return pack


if __name__ == "__main__":
    for k in sys.argv[1:] or ["G06"]:
        a = make(k)
        print(k, len(a["leaves"]), a["offset"])
        (p / (k + ".json")).write_text(json.dumps(a, separators=(",", ":")))
