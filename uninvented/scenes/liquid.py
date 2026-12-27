"""Water for the films: a small C particle solver (liquid.c, compiled on first use with gcc) and a surface mesher."""
import ctypes, hashlib, os, subprocess
import numpy as np
from numpy.ctypeslib import ndpointer

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), 'data')


def lib():
    src = os.path.join(HERE, 'liquid.c')
    so = os.path.join(DATA, 'liquid-' + hashlib.sha1(open(src, 'rb').read()).hexdigest()[:10] + '.so')
    if not os.path.exists(so):
        os.makedirs(DATA, exist_ok=True)
        subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', so, src, '-lm'], check=True)
    L = ctypes.CDLL(so)
    A, I, F = ndpointer('f4', flags='C'), ctypes.c_int, ctypes.c_float
    L.advance.argtypes = [I, A, A, A, A, I, I, I, F, F, I, F, F, A, A]
    L.splat.argtypes = [I, A, I, I, I, A, F, F, A]
    return L


class Tank:
    """Particles x, v in scene units with the floor at z = 0; the box spans +-half around the origin."""
    def __init__(self, x, v, half, height, dx, spacing):
        self.L, self.dx, self.vol = lib(), dx, spacing ** 3
        self.off = np.array([half, half, 2 * dx], 'f4')
        self.x, self.v = np.ascontiguousarray(x + self.off, 'f4'), np.ascontiguousarray(v, 'f4')
        n = len(x)
        self.C, self.J = np.zeros((n, 9), 'f4'), np.ones(n, 'f4')
        self.dim = (int(2 * half / dx) + 1,) * 2 + (int(height / dx) + 6,)
        self.grid = np.zeros(int(np.prod(self.dim)) * 4, 'f4')

    def step(self, dt, n, stiff, post=(99, 99, .1, .1), hold=(0, 0, 0, 0, 0), drag=3.):
        """post: obstacle x y r h. hold: wall x y r strength h."""
        o = self.off
        ob = np.array([post[0] + o[0], post[1] + o[1], post[2], post[3], hold[0] + o[0], hold[2], hold[3], hold[4] + o[2], hold[1] + o[1], drag], 'f4')
        self.L.advance(len(self.x), self.x, self.v, self.C, self.J, *self.dim, self.dx, dt, n, stiff, self.vol, ob, self.grid)

    def pos(self):
        return self.x - self.off


def surface(x, h, rad, iso):
    """Smooth surface around particles: vertices, triangles."""
    from skimage.measure import marching_cubes
    x = np.ascontiguousarray(x, 'f4')
    lo = x.min(0) - 2.2 * rad
    dim = tuple(int(k) for k in np.ceil((x.max(0) + 2.2 * rad - lo) / h) + 1)
    f = np.zeros(dim, 'f4')
    lib().splat(len(x), x, *dim, lo.astype('f4'), h, rad, f)
    v, t, _, _ = marching_cubes(np.minimum(f, 3 * iso), iso)
    return v * h + lo, t[:, ::-1]
