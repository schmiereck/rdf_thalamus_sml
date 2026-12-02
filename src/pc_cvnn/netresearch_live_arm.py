"""Bruecke Phase F am Arm (NetResearch PLAN_TRAINER R2): "Hand zum Wuerfel" live im MuJoCo-Simulator, gesteuert von
NetResearch-Spielern, die im Latent-Space eines eingefrorenen Netzes vorausschauen (Weltmodell P, Erfolgs- und
Wert-Kopf aus eigener Erfahrung, netresearch/arm_plan.py), gegen das wache Netz allein.

    # Netz-Seite (NetResearch-Umgebung mit torch):
    ..\\NetResearch\\.venv\\Scripts\\python.exe ..\\NetResearch\\scripts\\policy_server.py --port 6073
    # Simulator-Seite (diese Umgebung mit mujoco):
    .venv\\Scripts\\python.exe src\\pc_cvnn\\netresearch_live_arm.py --port 6073 --plan <arm_plan_s0.pt>

Szenen wie die Export-Aufgabe reachseq (export_netresearch.sample_reachseq), aber mit eigener Saat: der Blick ruht
auf dem roten Wuerfel, der Greifpunkt startet 4-10 cm daneben in 5 cm Hoehe. Jeder Spieler bekommt dieselben
Startlagen und macht T Schritte (0 = bleiben, 1..8 = 1,5 cm in Richtung k * 45 Grad in der Tischebene, kinematisch
ueber reach_kinematic wie im Export); die Fovea wird bei jedem Schritt aus dem aktuellen Kamerabild neu abgetastet.
Spieler: random und expert (Richtung aus dem wahren Versatz) hier, wake / look<d> auf der Netz-Seite.
Getrennt nach Startseite (NetResearch R3): seen = Hand startet rechts vom Wuerfel (Welt-x), held = links; die
R3-Spieler haben nur Erfahrung mit der Hand rechts vom Wuerfel. --side-balance waehlt gleich viele Szenen je Seite.
Gemessen: Hand ueber dem Wuerfel (Abstand in der Tischebene < 1,5 cm) am Ende, irgendwann erreicht, Abstand am Ende.
Kein Lernzustand wird gelesen oder geschrieben; act23 wird nicht beruehrt.
-> ../NetResearch/results/robot_live_arm.jsonl (eine Zeile je Spieler)

Tag (NetResearch R6, Schlaf ueber mehrere Naechte): --record DATEI.npz zeichnet die Erfahrung des ersten Spielers
in --kinds auf, im Format des Exports reachseq (obs [N, T+1, 3, 16, 16], target [N, T], cells [N, T+1, 4], dist,
dxy; Startlagen beider Seiten wie im Export, ohne --side-balance); --eps = Anteil zufaelliger Aktionen (Erkunden).
Die Etiketten (cells, dist, dxy) kommen wie im Export nur aus dem Simulator, das Netz sieht nur die Fovea.

Kopplung mit ProveNet K-A (NetResearch PLAN_TRAINER Abschnitt 10): --table CODE_ACTION.csv (65 536 Zeilen code,action,
ein bewiesenes ProveNet-Programm als Wahrheitstabelle). code = hand_col | hand_row << 4 | cube_col << 8 |
cube_row << 12, 0xFFFF = Hand ausser Sicht (wie NetResearch scripts/provenet_batch.py). Spieler
    table      Zellen aus dem Simulator (wie die Etiketten des Exports)
    tablenet   Hand-Zelle so, wie das eingefrorene NetResearch-Netz sie aus der Fovea liest (policy_server arm_cells,
               Plan mit robot_handcell-Encoder); Wuerfel-Zelle aus dem Simulator (der Blick ruht auf dem Wuerfel)
    tablenet_ctx  NetResearch K-A v3, Code mit Zeitkontext: wie tablenet, aber die Bits 8-15 tragen statt der
               (immer gleichen) Wuerfel-Zelle die vorige gelesene Hand-Zelle; vorher ausser Sicht oder t = 0: die
               aktuelle. code = col | row << 4 | prev_col << 8 | prev_row << 12
    tablecode  NetResearch K2: der Code hat keine vorgegebene Bedeutung, das NetResearch-Netz schreibt ihn frei
               (policy_server --code-net, op arm_code); die ProveNet-Tabelle waehlt den Schritt
"""
import argparse
import json
import os
import sys
import time
from multiprocessing.connection import Client

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pc_cvnn.export_netresearch as ex  # noqa: E402

NEAR = 0.015
TABLE = None                                    # ProveNet K-A: code -> action (--table)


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


def start(sc, seed):
    """Dieselbe Startlage fuer jeden Spieler: Szene, Blick, Greifpunkt (wie sample_reachseq), oder None."""
    rng = np.random.default_rng(seed)
    sc.layout(rng)
    obj = sc.sim.obj_pos(ex.TARGET)
    gaze = sc.project(obj)
    if not (0 <= gaze[0] < ex.RES and 0 <= gaze[1] < ex.RES):
        return None
    ang, rad = rng.uniform(0, 2 * np.pi), rng.uniform(0.04, 0.10)
    p0 = np.array([obj[0] + rad * np.cos(ang), obj[1] + rad * np.sin(ang), 0.05])
    if sc.reach_kinematic(p0) > 0.01:
        return None
    return obj, gaze, ("seen" if np.cos(ang) > 0 else "held")


def summary(fin, reached, steps_to):
    fin = np.array(fin)
    return {"success_end": round(float((fin < NEAR).mean()), 4), "reached": round(float(np.mean(reached)), 4),
            "final_cm": round(float(fin.mean() * 100), 2), "steps_to": round(float(np.mean(steps_to)), 2),
            "n": int(len(fin))}


def run(sc, conn, kind, seeds, T, rng, eps=0.0, rec=None):
    fin, reached, steps_to, sides = [], [], [], []
    for sd in seeds:
        obj, gaze, side = start(sc, sd)
        sides.append(side)
        dist = []
        prev = None                                              # tablenet_ctx: vorige gelesene Hand-Zelle
        ro, co, _ = ex.nearest_cell(gaze, gaze)
        ep = {"obs": [], "target": [], "cells": [], "dxy": []}
        for t in range(T + 1):
            g = sc.sim.grasp_pos()
            d = obj[:2] - g[:2]
            dist.append(float(np.linalg.norm(d)))
            view = sc.fovea(gaze)
            if rec is not None:
                rh, ch, dh = ex.nearest_cell(gaze, sc.project(g))
                ep["obs"].append(view)
                ep["cells"].append((ch, rh, co, ro) if dh <= 2 * ex.K else (-128, -128, co, ro))
                ep["dxy"].append(d.copy())
            if t == T:
                break
            if eps and rng.random() < eps:
                a = int(rng.integers(0, len(ex.REACH_DIRS)))
            elif kind == "random":
                a = int(rng.integers(0, len(ex.REACH_DIRS)))
            elif kind == "tablecode":
                send(conn, {"op": "arm_code"}, {"views": view[None]})
                a = int(TABLE[int(recv(conn)[1]["code"][0])])
            elif kind == "tablenet_ctx":
                send(conn, {"op": "arm_cells"}, {"views": view[None]})
                c = recv(conn)[1]["cells"][0]
                hc = None if 16 in c else (int(c[0]), int(c[1]))
                pc = prev if prev is not None else hc
                code = 0xFFFF if hc is None else hc[0] | hc[1] << 4 | pc[0] << 8 | pc[1] << 12
                prev = hc
                a = int(TABLE[code])
            elif kind in ("table", "tablenet"):
                if kind == "table":
                    rh, ch, dh = ex.nearest_cell(gaze, sc.project(g))
                    hc = (ch, rh) if dh <= 2 * ex.K else None
                else:
                    send(conn, {"op": "arm_cells"}, {"views": view[None]})
                    c = recv(conn)[1]["cells"][0]
                    hc = None if 16 in c else (int(c[0]), int(c[1]))
                code = 0xFFFF if hc is None else hc[0] | hc[1] << 4 | co << 8 | ro << 12
                a = int(TABLE[code])
            elif kind == "expert":
                a = 0 if np.linalg.norm(d) < 0.01 else 1 + int(np.round(np.arctan2(d[1], d[0]) / (np.pi / 4))) % 8
            else:
                send(conn, {"op": "arm_act", "kind": kind}, {"views": view[None]})
                _, arr = recv(conn)
                a = int(arr["act"][0])
            ep["target"].append(a)
            if a:
                sc.reach_kinematic(np.array([*(g[:2] + ex.REACH_STEP * ex.REACH_DIRS[a]), 0.05]))
        dist = np.array(dist)
        if rec is not None:
            rec["obs"].append(np.stack(ep["obs"]))
            rec["target"].append(np.array(ep["target"], np.int8))
            rec["cells"].append(np.array(ep["cells"], np.int8))
            rec["dist"].append(dist.astype(np.float32))
            rec["dxy"].append(np.array(ep["dxy"], np.float32))
        fin.append(dist[-1])
        hit = np.flatnonzero(dist < NEAR)
        reached.append(len(hit) > 0)
        steps_to.append(int(hit[0]) if len(hit) else T + 1)
    out = summary(fin, reached, steps_to)
    sides = np.array(sides)
    for g in ("seen", "held"):
        m = sides == g
        if m.any():
            out[g] = summary(np.array(fin)[m], np.array(reached)[m], np.array(steps_to)[m])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=6073)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--scenes", type=int, default=200)
    ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--seed", type=int, default=77000)
    ap.add_argument("--kinds", nargs="+", default=["random", "expert", "wake", "look1", "look2", "look3"])
    ap.add_argument("--tag", default="")
    ap.add_argument("--side-balance", action="store_true")
    ap.add_argument("--record", default=None, help="R6 Tag: Erfahrung des ersten Spielers als .npz (Format reachseq)")
    ap.add_argument("--eps", type=float, default=0.0, help="Anteil zufaelliger Aktionen (Erkunden)")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "..", "..", "NetResearch",
                                                   "results", "robot_live_arm.jsonl"))
    ap.add_argument("--table", default=None, help="ProveNet K-A: Wahrheitstabelle code,action (CSV)")
    a = ap.parse_args()
    if a.table:
        global TABLE
        t = np.loadtxt(a.table, delimiter=",", skiprows=1, dtype=np.int64)
        TABLE = np.full(65536, -1, np.int64)
        TABLE[t[:, 0]] = t[:, 1]
        assert (TABLE >= 0).all() and TABLE.max() <= 8
    sc = ex.Scene()
    seeds, s = [], a.seed
    count = {"seen": 0, "held": 0}
    while len(seeds) < a.scenes:                                   # Startlagen, die sich herstellen lassen
        r = start(sc, s)
        if r is not None and (not a.side_balance or count[r[2]] < a.scenes // 2):
            seeds.append(s)
            count[r[2]] += 1
        s += 1
    conn = Client(("127.0.0.1", a.port), authkey=b"netresearch-live")
    send(conn, {"op": "load_arm", "plan": a.plan, "seed": 0})
    assert recv(conn)[0]["ok"]
    for i, kind in enumerate(a.kinds):
        t0 = time.time()
        rec = {k: [] for k in ("obs", "target", "cells", "dist", "dxy")} if a.record and i == 0 else None
        r = run(sc, conn, kind, seeds, a.steps, np.random.default_rng(1), a.eps, rec)
        if rec is not None:
            np.savez_compressed(a.record, **{k: np.stack(v) for k, v in rec.items()})
            print("recorded", len(rec["obs"]), "episodes ->", a.record, flush=True)
        row = {"kind": kind, "plan": a.plan, "tag": a.tag, "scenes": a.scenes, "steps": a.steps,
               "scene_seed": a.seed, "eps": a.eps, **({"table": a.table} if a.table and "table" in kind else {}), **r}
        print(json.dumps(row), f"({time.time() - t0:.0f} s)", flush=True)
        with open(a.out, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    send(conn, {"op": "quit"})
    conn.close()


if __name__ == "__main__":
    main()
