"""Portable Wavefront and optional Blender handoff."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from .engine import gusts

COLORS = {
    "floret": (0.13, 0.044, 0.01),
    "stem": (0.109, 0.255, 0.045),
    "leaf": (0.075, 0.29, 0.041),
    "rib": (0.31, 0.46, 0.09),
    "seed": (0.50, 0.22, 0.052),
    "fruit": (0.77, 0.052, 0.024),
    "petal": (1.0, 0.56, 0.025),
}


def export(poses, folder, blend=False, render=False, blender=None):
    with (folder / "plant.obj").open("w") as obj, (folder / "plant.mtl").open("w") as mtl:
        obj.write("# metres, Z up\nmtllib plant.mtl\n")
        offset = 1
        for name, m in poses[0].items():
            color = COLORS[name]
            print("newmtl", name, file=mtl)
            print("Kd", *color, file=mtl)
            print("o", name, file=obj)
            print("usemtl", name, file=obj)
            for v in m.vertices:
                print("v", *v, file=obj)
            for face in m.faces:
                print("f", *(i + offset for i in face), file=obj)
            offset += len(m.vertices)
    if not (blend or render):
        return
    exe = blender or shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    data = {
        k: {"color": COLORS[k], "faces": m.faces, "poses": [p[k].vertices for p in poses]}
        for k, m in poses[0].items()
    }
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "model.json"
        path.write_text(json.dumps({"organs": data, "motion": gusts()}))
        subprocess.run(
            [
                exe,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "2",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).with_name("blender_scene.py")),
                "--",
                str(path),
                str(folder.resolve()),
                str(int(render)),
            ],
            check=True,
        )
