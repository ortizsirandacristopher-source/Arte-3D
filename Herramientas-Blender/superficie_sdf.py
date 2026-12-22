"""Superficie continua a partir de un campo de distancias (SDF) con numpy + 'surface nets' (sin tablas, sin scikit-image).
Sirve para formas organicas que se funden de verdad (crema derretida, gotas, charcos): una sola malla, no piezas pegadas."""
import numpy as np

def smin(a, b, k):
    """Union suave polinomica (Quilez). a,b: arrays; k: ancho de la mezcla en metros."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25

class Campo:
    def __init__(self, lo, hi, h):
        self.h = h; self.lo = np.array(lo, np.float32)
        self.n = np.ceil((np.array(hi) - np.array(lo)) / h).astype(int) + 1
        self.F = np.full(tuple(self.n), 1.0, np.float32)
    def _caja(self, c, m):
        """Sub-caja (slices) alrededor de c con margen m."""
        c = np.array(c, np.float32); a = np.floor((c - m - self.lo) / self.h).astype(int); b = np.ceil((c + m - self.lo) / self.h).astype(int) + 1
        a = np.maximum(a, 0); b = np.minimum(b, self.n)
        if np.any(b <= a): return None
        return tuple(slice(int(a[i]), int(b[i])) for i in range(3))
    def _P(self, sl):
        ax = [self.lo[i] + np.arange(sl[i].start, sl[i].stop, dtype=np.float32) * self.h for i in range(3)]
        return np.meshgrid(*ax, indexing='ij')
    def _unir(self, sl, d, k):
        F = self.F[sl]
        self.F[sl] = smin(F, d, k) if k > 0 else np.minimum(F, d)
    def elipsoide(self, c, ejes, k):
        """Elipsoide de semiejes 'ejes' (x,y,z)."""
        m = max(ejes) + k * 2 + self.h * 3; sl = self._caja(c, m)
        if sl is None: return
        X, Y, Z = self._P(sl); q = np.sqrt(((X - c[0]) / ejes[0]) ** 2 + ((Y - c[1]) / ejes[1]) ** 2 + ((Z - c[2]) / ejes[2]) ** 2)
        self._unir(sl, (q - 1.0) * min(ejes), k)
    def esfera(self, c, r, k): self.elipsoide(c, (r, r, r), k)
    def cono(self, a, b, ra, rb, k):
        """Segmento redondeado de radio variable (capsula conica aproximada)."""
        a = np.array(a, np.float32); b = np.array(b, np.float32); cen = (a + b) / 2; m = np.linalg.norm(b - a) / 2 + max(ra, rb) + k * 2 + self.h * 3; sl = self._caja(cen, m)
        if sl is None: return
        X, Y, Z = self._P(sl); ab = b - a; L2 = float(ab @ ab) + 1e-12
        t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1] + (Z - a[2]) * ab[2]) / L2, 0, 1)
        d = np.sqrt((X - (a[0] + t * ab[0])) ** 2 + (Y - (a[1] + t * ab[1])) ** 2 + (Z - (a[2] + t * ab[2])) ** 2) - (ra + t * (rb - ra))
        self._unir(sl, d, k)
    def cadena(self, pts, k):
        """pts: lista de (x,y,z,r): cadena de conos que se funden entre si."""
        for (p, q) in zip(pts[:-1], pts[1:]): self.cono(p[:3], q[:3], p[3], q[3], k)
    def coords(self):
        ax = [self.lo[i] + np.arange(self.n[i], dtype=np.float32) * self.h for i in range(3)]
        return np.meshgrid(*ax, indexing='ij')

def ruido(X, Y, Z, frec, semilla=0):
    """Ruido de valores 3D (suave, -1..1) vectorizado."""
    x, y, z = X * frec, Y * frec, Z * frec; ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    fx, fy, fz = (x - ix).astype(np.float32), (y - iy).astype(np.float32), (z - iz).astype(np.float32)
    sx, sy, sz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    def h(a, b, c):
        v = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791) ^ (semilla * 2654435761); v = (v ^ (v >> 13)) * 1274126177; v = v ^ (v >> 16)
        return ((v & 0xFFFF).astype(np.float32) / 32767.5) - 1.0
    c000, c100, c010, c110 = h(ix, iy, iz), h(ix + 1, iy, iz), h(ix, iy + 1, iz), h(ix + 1, iy + 1, iz)
    c001, c101, c011, c111 = h(ix, iy, iz + 1), h(ix + 1, iy, iz + 1), h(ix, iy + 1, iz + 1), h(ix + 1, iy + 1, iz + 1)
    l = lambda a, b, t: a + (b - a) * t
    return l(l(l(c000, c100, sx), l(c010, c110, sx), sy), l(l(c001, c101, sx), l(c011, c111, sx), sy), sz)

_CANT = [((0,0,0),(1,0,0)),((0,1,0),(1,1,0)),((0,0,1),(1,0,1)),((0,1,1),(1,1,1)),((0,0,0),(0,1,0)),((1,0,0),(1,1,0)),((0,0,1),(0,1,1)),((1,0,1),(1,1,1)),((0,0,0),(0,0,1)),((1,0,0),(1,0,1)),((0,1,0),(0,1,1)),((1,1,0),(1,1,1))]

def surface_nets(F, lo, h):
    """Devuelve (vertices Nx3, caras Mx4) de la isosuperficie F=0 (dentro: F<0)."""
    nx, ny, nz = F.shape; ins = F < 0
    s = np.zeros((nx - 1, ny - 1, nz - 1), np.int8)
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1): s += ins[di:nx - 1 + di, dj:ny - 1 + dj, dk:nz - 1 + dk]
    act = np.nonzero((s > 0) & (s < 8)); ii, jj, kk = act
    vid = np.full(s.shape, -1, np.int32); vid[act] = np.arange(len(ii), dtype=np.int32)
    acc = np.zeros((len(ii), 3), np.float64); cnt = np.zeros(len(ii), np.float64)
    for (p0, p1) in _CANT:
        a = F[ii + p0[0], jj + p0[1], kk + p0[2]]; b = F[ii + p1[0], jj + p1[1], kk + p1[2]]; cr = (a < 0) != (b < 0)
        t = np.where(cr, a / np.where(cr, a - b, 1.0), 0.0)
        for ax in range(3): acc[:, ax] += np.where(cr, p0[ax] + (p1[ax] - p0[ax]) * t, 0.0)
        cnt += cr
    cnt = np.maximum(cnt, 1); V = (np.stack([ii, jj, kk], 1) + acc / cnt[:, None]) * h + lo
    quads = []
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3; sl = [slice(None)] * 3; sl[b] = slice(1, ny if b == 1 else (nx if b == 0 else nz) - 1); sl[c] = slice(1, ny if c == 1 else (nx if c == 0 else nz) - 1)
        sh = F.shape; lo_s = [slice(0, sh[i]) for i in range(3)]; hi_s = list(lo_s)
        lo_s[ax] = slice(0, sh[ax] - 1); hi_s[ax] = slice(1, sh[ax])
        for d in (b, c):
            lo_s[d] = slice(1, sh[d] - 1); hi_s[d] = slice(1, sh[d] - 1)
        A, B = F[tuple(lo_s)], F[tuple(hi_s)]; m = (A < 0) != (B < 0); idx = np.nonzero(m)
        if len(idx[0]) == 0: continue
        base = [idx[0].copy(), idx[1].copy(), idx[2].copy()]
        base[b] = base[b] + 1; base[c] = base[c] + 1                      # desplaza al indice real en F
        def cell(db, dc):
            q = [base[0].copy(), base[1].copy(), base[2].copy()]; q[b] = q[b] + db; q[c] = q[c] + dc; return vid[q[0], q[1], q[2]]
        c0, c1, c2, c3 = cell(-1, -1), cell(0, -1), cell(0, 0), cell(-1, 0)
        flip = A[idx] < 0; Q = np.stack([c0, c1, c2, c3], 1); Q[flip] = Q[flip][:, ::-1]; quads.append(Q)
    Q = np.concatenate(quads, 0); ok = np.all(Q >= 0, 1); return V.astype(np.float32), Q[ok]

def a_malla_bm(V, Q, suavizar=3):
    import bmesh
    bm = bmesh.new(); vs = [bm.verts.new(tuple(map(float, p))) for p in V]; bm.verts.ensure_lookup_table()
    for q in Q:
        try: bm.faces.new([vs[i] for i in q])
        except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if suavizar: 
        for _ in range(suavizar): bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    return bm
