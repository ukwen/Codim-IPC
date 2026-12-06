"""Isolated C-IPC moving-boundary runner for triangular shell meshes in metres.

Input is a validated, intersection-free cloth reference and an ordered body
trajectory. This runner is not a dressing initializer or a fit certificate.
No Blender, user assets, or custom physics engine are embedded.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys


def read_obj(path):
    v, f = [], []
    for line in Path(path).read_text().splitlines():
        words = line.split()
        if not words:
            continue
        if words[0] == "v":
            if len(words) != 4:
                raise ValueError("Expected xyz vertices")
            v.append(tuple(map(float, words[1:])))
        elif words[0] == "f":
            if len(words) != 4:
                raise ValueError("Triangulate the input first")
            f.append(tuple(int(w.split("/")[0]) - 1 for w in words[1:]))
    if not v or not f or not all(math.isfinite(x) for p in v for x in p):
        raise ValueError("Empty or nonfinite OBJ")
    for tri in f:
        if min(tri) < 0 or max(tri) >= len(v) or len(set(tri)) != 3:
            raise ValueError("Invalid triangle indices")
        a, b, c = (v[i] for i in tri)
        u = [b[i]-a[i] for i in range(3)]
        w = [c[i]-a[i] for i in range(3)]
        cross = [u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]]
        if sum(x*x for x in cross) <= 1e-28:
            raise ValueError("Degenerate triangle")
    return v, f


def write_obj(path, v, f):
    with Path(path).open("w") as out:
        for p in v:
            out.write("v %.17g %.17g %.17g\n" % tuple(p))
        for tri in f:
            out.write("f %d %d %d\n" % tuple(i+1 for i in tri))


def distance(a, b):
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))


def run(job, runtime):
    job = Path(job).resolve()
    runtime = Path(runtime).resolve()
    spec = json.loads((job/"job.json").read_text())
    if spec.get("schema") != 1 or spec.get("units") != "m" or spec.get("initial_clearance_audited") is not True:
        raise ValueError("Expected audited reference in metres; no clearance claim is inferred")
    count = spec["steps"]
    if not isinstance(count, int) or not 1 <= count <= 1000:
        raise ValueError("Invalid step count")
    cloth, cf = read_obj(job/"cloth.obj")
    body, bf = read_obj(job/"body_0000.obj")
    targets = [body]
    for n in range(1, count+1):
        v, f = read_obj(job/("body_%04d.obj" % n))
        if len(v) != len(body) or f != bf:
            raise ValueError("Body topology/order must remain constant")
        targets.append(v)
    dt = float(spec.get("dt", 0.02))
    thickness = float(spec.get("thickness", 0.0003))
    barrier = float(spec.get("barrier_distance", 0.001))
    stretch = float(spec.get("strain_limit", 1.12))
    offset = float(spec.get("contact_offset", thickness))
    if not (0 < dt <= .1 and 0 < thickness < barrier <= .02 and 0 <= offset < barrier and 1 < stretch <= 1.5):
        raise ValueError("Invalid physical settings")
    if any(max(distance(x,y) for x,y in zip(a,b)) > .02 for a,b in zip(targets,targets[1:])):
        raise ValueError("Body increments exceed 2 cm; subdivide the trajectory")
    if max(abs(x) for p in cloth+body for x in p) > 10:
        raise ValueError("Unexpected coordinate magnitude; normalize metres")
    out = job/"results"
    out.mkdir(exist_ok=False)
    os.chdir(out)
    sys.path[:0] = [str(runtime/"build"), str(runtime/"Python")]
    _dll_directory_handles = []
    if os.name == "nt":
        for dll_dir in (runtime/"build", runtime/"bin"):
            if dll_dir.is_dir():
                _dll_directory_handles.append(os.add_dll_directory(str(dll_dir)))
    # Avoid upstream's argv-based output names. The worker owns its scratch directory.
    sys.argv[:] = [str(Path(__file__).resolve())]
    import JGSL as J
    from Drivers import FEMDiscreteShellBase
    sim = FEMDiscreteShellBase("double", 3)
    sim.dt = sim.frame_dt = dt
    sim.withCollision = True
    sim.mu = float(spec.get("friction", .2))
    sim.MDBC_tmax = -1
    zero = J.Vector3d(0,0,0)
    sim.add_shell_3D(str(job/"cloth.obj"), zero, zero, J.Vector3d(1,0,0), 0)
    if sim.compNodeRange[-1] != len(cloth):
        raise RuntimeError("Unexpected upstream garment vertex offset")
    sim.add_mannequin(str(job/"body_0000.obj"), zero, J.Vector3d(1,1,1), zero, J.Vector3d(1,0,0), 0)
    sim.initialize(472.64, 82100, .243, thickness, 1)
    sim.bendingStiffMult = 1
    sim.kappa_s = J.Vector2d(1000,0)
    sim.s = J.Vector2d(stretch,0)
    sim.initialize_OIPC(barrier, offset)
    frames=[]
    topology = cf + [tuple(i+len(cloth) for i in t) for t in bf]
    for n in range(count+1):
        if n:
            J.FEM.Load_Dirichlet(str(job/("body_%04d.obj" % n)), len(cloth), zero, sim.DBC)
            sim.current_frame=n
            sim.advance_one_time_step(dt)
            if J.Get_Parameter("Terminate", False):
                raise RuntimeError("C-IPC terminated before target")
        sim.write(n)
        v, f = read_obj(Path(sim.output_folder)/("shell%d.obj" % n))
        if len(v)!=len(cloth)+len(body) or f!=topology:
            raise RuntimeError("Solver vertex/face ordering mismatch")
        body_error=max(distance(x,y) for x,y in zip(v[len(cloth):],targets[n]))
        if body_error > max(2e-5, thickness*.1):
            raise RuntimeError("Prescribed body position not reached: %g" % body_error)
        write_obj(out/("cloth_%04d.obj" % n),v[:len(cloth)],cf)
        frames.append({"frame":n,"body_target_error_m":body_error,"max_cloth_motion_m":max(distance(x,y) for x,y in zip(v[:len(cloth)],cloth))})
    if sim.PNIterCount <= 0:
        raise RuntimeError("No native nonlinear iterations observed")
    report={"schema":1,"backend":"Codim-IPC/JGSL","module":str(J.__file__),"steps":count,"nonlinear_iterations":int(sim.PNIterCount),"contact_offset":offset,"frames":frames,"solver_completed":True,"production_accepted":False,"warning":"Independent mesh/contact/strain audit required"}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("job")
    p.add_argument("--runtime",required=True)
    a=p.parse_args()
    run(a.job,a.runtime)
