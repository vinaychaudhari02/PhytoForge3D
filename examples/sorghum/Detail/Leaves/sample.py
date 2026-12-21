from solve import *

frames = [25, 31, 37, 43, 75, 99]
if __name__ == "__main__":
    equilibrium = np.load(p / "equilibrium.npy")
    for frame in frames:
        a = (
            np.load(p / "gust.npy")
            if frame == 37
            else solve(at(frame - 1, equilibrium), 1, 2)
        )
        np.save(p / f"bend{frame}.npy", a)
