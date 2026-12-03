"""Arm bones (humerus, radius, ulna; L+R) from BodyParts3D 4.0 (DBCLS, CC BY 4.0; MRI of one male),
in the torso's build frame: v' = (v - o) * sc from build_torso.prepare(), so the humeral heads meet the
torso's glenoids. Donor elbows are flexed ~21 deg (research a1/a2/a3); extend() rotates the forearm
about the elbow flexion axis to full extension (anatomical position).
numpy only, so it runs offline too:  python arms_pose.py  (self-check)."""
import numpy as np, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "testing_25_11_2026_5_torso", "scripts"))
import torso_load as TL
REF = os.path.join(HERE, "..", "refs", "a1")
NAMES = {"right humerus": "Humerus_R", "left humerus": "Humerus_L", "right radius": "Radius_R",
         "left radius": "Radius_L", "right ulna": "Ulna_R", "left ulna": "Ulna_L"}


def load(o, sc):
    parts = {}
    for ln in list(open(os.path.join(REF, "MANIFEST.tsv")))[1:]:
        long, fj, fn = ln.rstrip("\n").split("\t")
        if long not in NAMES: continue
        V, F = TL.read_obj(os.path.join(REF, fn))
        u, inv = np.unique(V.round(3), axis=0, return_inverse=True); inv = inv.ravel()
        V, F = TL.largest(u, [[int(inv[a]) for a in t] for t in F])
        parts[NAMES[long]] = ((V - o) * sc, F)
    return parts


def torso_frame():
    """(o, sc) exactly as build_torso.prepare() computes them (offline copy)."""
    P = TL.load_all(); V = {n: v for n, (v, f) in P.items()}
    t12 = V["T12"]; o = np.array((0.0, t12[t12[:, 1] < np.percentile(t12[:, 1], 35)].mean(0)[1], 0.0))
    o[2] = min(p[:, 2].min() for p in V.values())
    return o, 0.97834385662


def surf(V, F, n=20000, seed=0):
    """area-uniform surface samples: the source meshes bunch vertices at the bone ends, which biased
    every vertex-PCA axis (fact-check fc1/fc2 found 6-10 deg of residual flexion that way)."""
    T = np.array([[f[0], f[i], f[i + 1]] for f in F for i in range(1, len(f) - 1)])
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    w = np.linalg.norm(np.cross(B - A, C - A), axis=1); rng = np.random.default_rng(seed)
    k = rng.choice(len(T), n, p=w / w.sum()); r1, r2 = rng.random(n), rng.random(n); m = r1 + r2 > 1
    r1[m], r2[m] = 1 - r1[m], 1 - r2[m]
    return A[k] + r1[:, None] * (B[k] - A[k]) + r2[:, None] * (C[k] - A[k])


def rot(ax, deg):
    ax = ax / np.linalg.norm(ax); a = np.radians(deg); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def nearest_d(A, B):
    out = np.empty(len(A))
    for i in range(0, len(A), 128):
        out[i:i + 128] = np.sqrt(((A[i:i + 128, None] - B[None]) ** 2).sum(-1)).min(1)
    return out


class Frame:
    """landmark frame of one arm, from surface samples:
    E elbow centre (mid-epicondyles), ax epicondylar (flexion) axis medial->lateral,
    h humeral axis (head centre -> E), forearm axis E -> W (wrist centre)."""
    def __init__(self, S, side):
        H, U, R = S["Humerus"], S["Ulna"], S["Radius"]
        lo = H[H[:, 2] < H[:, 2].min() + 45]
        lat_sign = -1.0 if side == "R" else 1.0                       # subject's lateral is -X on the right
        self.lat = lo[np.argmax(lo[:, 0] * lat_sign)]; self.med = lo[np.argmin(lo[:, 0] * lat_sign)]
        self.E = 0.5 * (self.lat + self.med); ax = self.lat - self.med; self.ax = ax / np.linalg.norm(ax)
        top = H[H[:, 2] > H[:, 2].max() - 25]; self.head = top.mean(0)
        h = self.E - self.head; self.h = h / np.linalg.norm(h)        # points distally
        self.n = np.cross(self.ax, self.h); self.n /= np.linalg.norm(self.n)   # AP
        self.side = side

    def forearm(self, S):
        FA = np.vstack([S["Ulna"], S["Radius"]]); W = FA[FA[:, 2] < FA[:, 2].min() + 15].mean(0)
        f = W - self.E; return f / np.linalg.norm(f), W

    def flexion(self, S):
        f, _ = self.forearm(S); hp = self.h - self.ax * (self.h @ self.ax); fp = f - self.ax * (f @ self.ax)
        return np.degrees(np.arctan2(np.cross(hp, fp) @ self.ax, hp @ fp))

    def carrying(self, S):
        """+ = valgus: forearm deviates laterally from the humeral axis, in the plane normal to AP."""
        f, _ = self.forearm(S); hp = self.h - self.n * (self.h @ self.n); fp = f - self.n * (f @ self.n)
        a = np.degrees(np.arccos(np.clip(hp @ fp / np.linalg.norm(hp) / np.linalg.norm(fp), -1, 1)))
        return a if (fp / np.linalg.norm(fp) - hp / np.linalg.norm(hp)) @ self.ax > 0 else -a


def turn(S, parts, side, ax, pv, deg):
    R = rot(ax, deg)
    for nm in ("Ulna", "Radius"):
        S[nm] = (S[nm] - pv) @ R.T + pv
        V, F = parts[nm + "_" + side]; parts[nm + "_" + side] = ((V - pv) @ R.T + pv, F)


def head_centre(H):
    """robust sphere fit to the top of the humerus (trimmed least squares drops the tubercles)."""
    P = H[H[:, 2] > H[:, 2].max() - 30]
    for _ in range(8):
        A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); x = np.linalg.lstsq(A, b, rcond=None)[0]
        c = x[:3]; r = np.sqrt(x[3] + c @ c); res = np.abs(np.linalg.norm(P - c, axis=1) - r)
        P = P[res <= np.percentile(res, 70)]
    return c, r


def straighten_humerus(parts, side):
    """remove the donor's ~6 deg shoulder extension (fact-check fc3): rotate the whole arm about the
    humeral head centre so the humeral axis has no sagittal tilt. Abduction is kept (fc2/fc3)."""
    S = {nm: surf(*parts[nm + "_" + side]) for nm in ("Humerus", "Ulna", "Radius")}
    c, r = head_centre(S["Humerus"]); fr = Frame(S, side); h = fr.E - c; h /= np.linalg.norm(h)
    ang = np.degrees(np.arctan2(h[1], -h[2]))                       # + = elbow behind the shoulder
    for nm in ("Humerus", "Ulna", "Radius"):
        V, F = parts[nm + "_" + side]; parts[nm + "_" + side] = ((V - c) @ rot(np.array((1.0, 0, 0)), ang).T + c, F)
    S2 = {"Humerus": surf(*parts["Humerus_" + side])}; h2 = Frame({**S2, "Ulna": S["Ulna"], "Radius": S["Radius"]}, side).E - c
    if abs(h2[1]) > abs(h[1] * np.linalg.norm(h2)):                 # wrong sign: rotate back twice
        for nm in ("Humerus", "Ulna", "Radius"):
            V, F = parts[nm + "_" + side]; parts[nm + "_" + side] = ((V - c) @ rot(np.array((1.0, 0, 0)), -2 * ang).T + c, F)
    return dict(head_radius=r, sagittal_before=ang)


def pose(parts, side="R", carry=11.0, fossa_gap=0.5):
    """extend the elbow (about the epicondylar axis, pivot = best contact-preserving point) until the
    landmark flexion is 0 or the olecranon reaches the fossa; then rotate about the AP axis through
    the trochlear-notch contact centre (no sideways slide) to the target carrying angle. Iterated."""
    S = {nm: surf(*parts[nm + "_" + side]) for nm in ("Humerus", "Ulna", "Radius")}
    fr = Frame(S, side); hd = S["Humerus"][S["Humerus"][:, 2] < S["Humerus"][:, 2].min() + 40]
    c0 = fr.carrying(S); f0 = fr.flexion(S)
    C = S["Ulna"][nearest_d(S["Ulna"], hd) < 3.0]; d0 = nearest_d(C, hd)
    e1 = np.cross(fr.ax, fr.h); e2 = np.cross(fr.ax, e1); best = None
    for s_ in np.arange(-15, 15.1, 1.0):
        for t_ in np.arange(-15, 15.1, 1.0):
            p = fr.E + s_ * e1 + t_ * e2; Cr = (C - p) @ rot(fr.ax, 8).T + p
            err = np.mean((nearest_d(Cr, hd) - d0) ** 2)
            if best is None or err < best[0]: best = (err, p)
    pflex = best[1]
    def olec_gap(S):                                   # olecranon TIP to the humerus (fossa), not the notch contact
        U = S["Ulna"]; return nearest_d(U[U[:, 2] > U[:, 2].max() - 4], hd).min()
    def stepped(deg, ax, pv):
        T = {k: v.copy() for k, v in S.items()}; P2 = dict(parts); turn(T, P2, side, ax, pv, deg); return T, P2
    for _ in range(4):
        T, _p = stepped(0.5, fr.ax, pflex); sg = 0.5 if abs(fr.flexion(T)) < abs(fr.flexion(S)) else -0.5
        while abs(fr.flexion(S)) > 0.3:
            T, P2 = stepped(sg, fr.ax, pflex)
            if (olec_gap(T) < fossa_gap and olec_gap(T) < olec_gap(S)) or abs(fr.flexion(T)) >= abs(fr.flexion(S)): break
            S, parts = T, P2
        Cn = S["Ulna"][nearest_d(S["Ulna"], hd) < 2.5]; pv = Cn.mean(0) if len(Cn) else fr.E
        dc = carry - fr.carrying(S); T, P2 = stepped(dc, fr.n, pv)
        if abs(fr.carrying(T) - carry) > abs(dc) * 0.5: T, P2 = stepped(-dc, fr.n, pv)
        S, parts = T, P2
    olec = olec_gap(S); rc = nearest_d(S["Radius"][S["Radius"][:, 2] > S["Radius"][:, 2].max() - 12], hd).min()
    return parts, dict(flex_before=f0, carry_before=c0, flex=fr.flexion(S), carry=fr.carrying(S),
                       olecranon_fossa_gap=olec, radius_capitulum_min=rc, pivot_err=best[0])


def mirror_to_left(parts, m=-0.65 * 0.9783):
    """left arm = mirror of the posed right arm about x=m (the torso's pair mirror plane, build mm)."""
    for nm in ("Humerus", "Radius", "Ulna"):
        V, F = parts[nm + "_R"]; W = V.copy(); W[:, 0] = 2 * m - W[:, 0]
        parts[nm + "_L"] = (W, [list(f)[::-1] for f in F])
    return parts


if __name__ == "__main__":
    o, sc = torso_frame(); P = load(o, sc)
    print(straighten_humerus(P, "R"))
    P, r = pose(P, "R"); print({k: round(float(v), 2) for k, v in r.items()})
    assert abs(r["carry"] - 11.0) < 1.0 and r["olecranon_fossa_gap"] >= 0.5 and abs(r["flex"]) < 1.0
    S = {nm: surf(*P[nm + "_R"]) for nm in ("Humerus", "Ulna", "Radius")}; c, _ = head_centre(S["Humerus"])
    hs = Frame(S, "R").E - c; print("humerus sagittal tilt %.2f deg" % np.degrees(np.arctan2(hs[1], -hs[2])))
    assert abs(np.degrees(np.arctan2(hs[1], -hs[2]))) < 1.0
    mirror_to_left(P); assert np.allclose(P["Humerus_L"][0][:, 1], P["Humerus_R"][0][:, 1])
