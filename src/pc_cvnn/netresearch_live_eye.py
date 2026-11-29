"""Bruecke Phase F Stufe 2b: Blick-Kalibrierungen aus dem Wach-Schlaf-Kreislauf von NetResearch LIVE im MuJoCo-
Simulator. Die Koepfe kommen aus NetResearch latent_sleep.py (Traeume im Latent-Space, die Aufgabe nur mit dem roten
Wuerfel in der rechten Haelfte der Fovea erlebt); gefragt ist, ob sie den Blick auch in frischen, live gerenderten
Szenen an den roten Wuerfel bringen, vor allem wenn er in der nie erlebten linken Haelfte startet, und ob die
Pruefung auf gespeicherten Bildern (Stufe 2a, NetResearch latent_loop.py) das Live-Ergebnis vorhersagt.

    # Netz-Seite (NetResearch-Umgebung mit torch):
    ..\\NetResearch\\.venv\\Scripts\\python.exe ..\\NetResearch\\scripts\\policy_server.py --port 6072
    # Simulator-Seite (diese Umgebung mit mujoco):
    .venv\\Scripts\\python.exe src\\pc_cvnn\\netresearch_live_eye.py --port 6072

Szenen wie gazemulti (rot, gruen, blau im Blickfeld, Arm sichtbar in zufaelliger Lage nahe der Ruhelage), eigene
Saat (nicht die des Exports). Je Kopf 3 Blickschritte; die Fovea (16 x 16, Geometrie von NetResearch
tasks/fovea.py) wird bei jedem Schritt aus dem aktuellen Kamerabild neu abgetastet. Das Geraet (die falsche
Kalibrierung) wirkt als Strecke auf der Netz-Seite: der Server gibt Kommando und die dadurch verursachte
Blickbewegung zurueck. Bedingungen:
    static  der Arm bleibt stehen
    away    nach dem ersten Schritt faehrt der Arm 5 cm ueber eine freie Tischstelle im Blickfeld (Hand im Bild,
            verdeckt keinen Wuerfel)
    near    nach dem ersten Schritt faehrt der Arm 5 cm ueber den Wuerfel (gruen oder blau), der dem roten am
            naechsten liegt (Hand als Stoerung neben dem Ziel)
Die Armbewegung haengt nicht vom Kopf ab (je Szene und Bedingung zwei Bilder, fuer alle Koepfe gleich).
Gemessen wie NetResearch latent_loop.py: nach jedem Schritt hoechstens eine Zelle vom roten Wuerfel; ein Blick
aus dem Bild beendet den Lauf. Getrennt nach Start des roten Wuerfels in der gesehenen (dx >= 0) und der
zurueckgehaltenen Haelfte (dx < 0). Kein Lernzustand wird gelesen oder geschrieben; act23 wird nicht beruehrt.
-> ../NetResearch/results/robot_live_eye.jsonl (eine Zeile je Kopf und Bedingung)
"""
import argparse
import importlib.util
import json
import os
import sys
import time
from multiprocessing.connection import Client

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mujoco  # noqa: E402

import pc_cvnn.export_netresearch as ex  # noqa: E402

NR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "NetResearch"))
_spec = importlib.util.spec_from_file_location("nr_fovea", os.path.join(NR, "netresearch", "tasks", "fovea.py"))
fv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fv)

T = 3
HOVER = 0.05
CUBES = ["obj_red", "obj_green", "obj_blue"]
DEVICES = ["flipx", "swap", "rot90", "strong", "weak", "offx"]


def send(conn, head, arrays=None):
    arrays = arrays or {}
    head = dict(head, arrays=[[k, str(v.dtype), list(v.shape)] for k, v in arrays.items()])
    conn.send_bytes(json.dumps(head).encode())
    for v in arrays.values():
        conn.send_bytes(np.ascontiguousarray(v).tobytes())


def recv(conn):
    head = json.loads(conn.recv_bytes().decode())
    arrays = {}
    for name, dtype, shape in head.get("arrays", []):
        arrays[name] = np.frombuffer(conn.recv_bytes(), dtype=dtype).reshape(shape)
    return head, arrays


def ask(conn, head, arrays=None):
    send(conn, head, arrays)
    h, a = recv(conn)
    if not h.get("ok"):
        raise RuntimeError(h)
    return h, a


def inside(g):
    return 0 <= g[0] < fv.RES and 0 <= g[1] < fv.RES


def in_view(gaze, px):
    ro, co, dist = ex.nearest_cell(gaze, px)
    return dist <= 2 * ex.K


def make_scene(sc, rng):
    """Eine gazemulti-Szene und je Bedingung die Bilder vor und nach der Armbewegung (Integralbilder), oder None."""
    r = ex.sample_gazemulti(sc, rng)
    if r is None:
        return None
    _, _, gaze, _ = r
    gaze = np.asarray(gaze, float)
    qpos = sc.sim.d.qpos.copy()
    world = np.array([sc.sim.obj_pos(o) for o in CUBES])
    pos = np.array([sc.project(w) for w in world], np.float32)
    img0 = sc.sim.render(ex.CAM).copy()
    check = bool((fv.sample(fv.integral(img0), gaze) == sc.fovea(gaze)).all())   # Geometrie bitgleich?
    m = world[:, :2].mean(0)
    rr = np.linalg.norm(world[:, :2] - m, axis=1).max()
    best, free = -1.0, None
    for f in (1.0, 1.3, 0.7, 1.6):
        for a in np.linspace(0, 2 * np.pi, 16, endpoint=False):
            w = np.array([m[0] + f * rr * np.cos(a), m[1] + f * rr * np.sin(a), world[:, 2].mean() + HOVER])
            hp = sc.project(w)
            if not in_view(gaze, hp):
                continue
            d = float(np.linalg.norm(pos - hp, axis=1).min())
            if d > best:
                best, free = d, w
    if free is None:
        return None
    k = 1 + int(np.linalg.norm(world[1:, :2] - world[0, :2], axis=1).argmin())
    targets = {"away": free, "near": world[k] + np.array([0, 0, HOVER])}
    sats = {"static": (fv.integral(img0), fv.integral(img0))}
    for cond, w in targets.items():
        sc.sim.d.qpos[:] = qpos
        mujoco.mj_forward(sc.sim.m, sc.sim.d)
        sc.reach_kinematic(w)
        sats[cond] = (sats["static"][0], fv.integral(sc.sim.render(ex.CAM).copy()))
    sc.sim.d.qpos[:] = qpos
    mujoco.mj_forward(sc.sim.m, sc.sim.d)
    red0 = ex.nearest_cell(gaze, pos[0])
    dx0 = red0[1] - ex.F // 2
    return {"gaze": gaze, "pos": pos, "sats": sats, "held": dx0 < 0, "check": check, "free_dist": best}


def true_step(gaze, px):
    dx, dy, _ = fv.nearest_cell(gaze, px)
    return dx, dy


def run(conn, scenes, cond):
    n = len(scenes)
    gaze = np.stack([s["gaze"] for s in scenes]).copy()
    out = np.zeros(n, bool)
    near = np.zeros((n, T), bool)
    for t in range(T):
        ph = 0 if t == 0 else 1                                         # Bild vor / nach der Armbewegung
        views = np.stack([fv.sample(s["sats"][cond][ph], gaze[i]) for i, s in enumerate(scenes)])
        true = np.array([true_step(gaze[i], s["pos"][0]) for i, s in enumerate(scenes)], np.int64)
        _, a = ask(conn, {"op": "eye_step"}, {"views": views.astype(np.uint8), "true": true})
        mv = a["move"]
        for i, s in enumerate(scenes):
            if out[i]:
                continue
            g = fv.shift(gaze[i], int(mv[i, 0]), int(mv[i, 1]))
            if inside(g):
                gaze[i] = g
            else:
                out[i] = True
            dx, dy = true_step(gaze[i], s["pos"][0])
            near[i, t] = max(abs(dx), abs(dy)) <= 1 and not out[i]
    held = np.array([s["held"] for s in scenes])
    r = lambda m: [round(float(x), 4) for x in near[m].mean(0)]
    return {"near": r(np.ones(n, bool)), "near_seen": r(~held), "near_held": r(held), "out": round(float(out.mean()), 4)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=6072)
    ap.add_argument("--scenes", type=int, default=200)
    ap.add_argument("--seed", type=int, default=88000)
    ap.add_argument("--devices", nargs="+", default=DEVICES)
    ap.add_argument("--sources", nargs="+", default=["oracle", "base", "rls_direct", "learn1_fam", "learn1_meta"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[5, 6])
    ap.add_argument("--draw", type=int, default=0)
    ap.add_argument("--pred-tag", default="_h512hw1")
    ap.add_argument("--label-map-tag", default="_long")
    ap.add_argument("--loop2a", type=int, default=400, help="Stufe 2a fuer denselben Kopf auf so vielen Bildern")
    ap.add_argument("--conds", nargs="+", default=["static", "away", "near"])
    ap.add_argument("--out", default=os.path.join(NR, "results", "robot_live_eye.jsonl"))
    a = ap.parse_args()
    sc, rng = ex.Scene(), np.random.default_rng(a.seed)
    t0, scenes = time.time(), []
    while len(scenes) < a.scenes:
        s = make_scene(sc, rng)
        if s is not None:
            scenes.append(s)
    n_held = int(sum(s["held"] for s in scenes))
    n_check = int(sum(s["check"] for s in scenes))
    print(f"{len(scenes)} Szenen ({n_held} zurueckgehalten, Fovea bitgleich {n_check}) in {time.time() - t0:.0f} s",
          flush=True)
    conn = Client(("127.0.0.1", a.port), authkey=b"netresearch-live")
    with open(a.out, "a") as f:
        for dev in a.devices:
            for seed in a.seeds:
                for src in a.sources:
                    if src in ("oracle", "base") and seed != a.seeds[0] and src == "oracle":
                        continue                                        # das Orakel haengt nicht am Startnetz
                    t1 = time.time()
                    info, _ = ask(conn, {"op": "load_sleep", "case": "robot_eye_" + dev, "seed": seed,
                                         "draw": a.draw, "source": src, "pred_tag": a.pred_tag, "holdout": True,
                                         "label_map_tag": a.label_map_tag, "loop": a.loop2a})
                    for cond in a.conds:
                        res = run(conn, scenes, cond)
                        row = {"device": dev, "seed": seed, "draw": a.draw, "source": src, "cond": cond,
                               "scenes": len(scenes), "scene_seed": a.seed, "n_held": n_held, "fovea_exact": n_check,
                               "pred_tag": a.pred_tag, "label_map_tag": a.label_map_tag, **res}
                        if "loop2a" in info:
                            row["loop2a"] = info["loop2a"]
                        if "row" in info:
                            row["offline_held"] = info["row"].get("held", [None])[-1]
                            row["offline_seen"] = info["row"].get("seen", [None])[-1]
                        f.write(json.dumps(row) + "\n")
                        f.flush()
                        print(f"{dev:<7} {seed} {src:<12} {cond:<6} held {res['near_held']} seen {res['near_seen']} "
                              f"2a {info.get('loop2a', {}).get('near_held')} ({time.time() - t1:.0f} s)", flush=True)
    ask(conn, {"op": "quit"})


if __name__ == "__main__":
    main()
