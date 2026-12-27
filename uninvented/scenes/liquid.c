/* Water by the MLS-MPM particle-in-cell method (after Hu et al. 2018), written for the UNDO film. Units: 1 = 10 cm, seconds. */
#include <math.h>
#include <stdlib.h>
#include <string.h>

/* Advance n particles by `steps`. x,v: n*3; C: n*9; J: n volume ratios. Box [0,L) with a floor at z = 2dx.
   obst: round obstacle x y r h | holding wall x r strength h y | floor drag. */
void advance(int n, float *x, float *v, float *C, float *J, int nx, int ny, int nz, float dx, float dt, int steps,
             float stiff, float vol, const float *obst, float *grid) {
    const float inv = 1.f / dx, G = 98.1f;
    const size_t N = (size_t)nx * ny * nz;
    for (int s = 0; s < steps; s++) {
        memset(grid, 0, N * 4 * sizeof(float));
        for (int p = 0; p < n; p++) {
            float *X = x + 3 * p, *V = v + 3 * p, *c = C + 9 * p, w[3][3], fx[3];
            int b[3];
            for (int d = 0; d < 3; d++) {
                b[d] = (int)(X[d] * inv - .5f);
                float f = fx[d] = X[d] * inv - b[d];
                w[0][d] = .5f * (1.5f - f) * (1.5f - f);
                w[1][d] = .75f - (f - 1) * (f - 1);
                w[2][d] = .5f * (f - .5f) * (f - .5f);
            }
            float pr = J[p] < 1 ? -dt * 4 * inv * inv * vol * stiff * (J[p] - 1) * -1.f : 0;   /* resists squeezing, not stretching */
            float A[9];
            for (int k = 0; k < 9; k++) A[k] = vol * c[k];
            A[0] -= pr; A[4] -= pr; A[8] -= pr;
            for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) for (int k = 0; k < 3; k++) {
                float q[3] = {(i - fx[0]) * dx, (j - fx[1]) * dx, (k - fx[2]) * dx}, W = w[i][0] * w[j][1] * w[k][2];
                float *g = grid + 4 * (((size_t)(b[0] + i) * ny + b[1] + j) * nz + b[2] + k);
                for (int d = 0; d < 3; d++) g[d] += W * (vol * V[d] + A[3 * d] * q[0] + A[3 * d + 1] * q[1] + A[3 * d + 2] * q[2]);
                g[3] += W * vol;
            }
        }
        for (int i = 0; i < nx; i++) for (int j = 0; j < ny; j++) for (int k = 0; k < nz; k++) {
            float *g = grid + 4 * (((size_t)i * ny + j) * nz + k);
            if (g[3] <= 0) continue;
            float m = 1.f / g[3];
            g[0] *= m; g[1] *= m; g[2] = g[2] * m - dt * G;
            if (k < 3) {
                if (g[2] < 0) g[2] = 0;
                float drag = 1 - obst[9] * dt;      /* wetting: the stone slows the film */
                g[0] *= drag; g[1] *= drag;
            }
            if (obst[5] > 0 && k * dx < obst[7]) {      /* the breaking glass still holds the water back for a moment */
                float hx = i * dx - obst[4], hy = j * dx - obst[8], h = sqrtf(hx * hx + hy * hy);
                if (h > obst[5] && h < obst[5] + .16f) {
                    float vn = (g[0] * hx + g[1] * hy) / h * obst[6];
                    if (vn > 0) { g[0] -= vn * hx / h; g[1] -= vn * hy / h; }
                }
            }
            float ox = i * dx - obst[0], oy = j * dx - obst[1], r = sqrtf(ox * ox + oy * oy);
            if (r < obst[2] && k * dx < obst[3] + 2 * dx && r > 1e-4f) {
                float vn = (g[0] * ox + g[1] * oy) / r;
                if (vn < 0) { g[0] -= vn * ox / r; g[1] -= vn * oy / r; }
            }
        }
        for (int p = 0; p < n; p++) {
            float *X = x + 3 * p, *c = C + 9 * p, w[3][3], fx[3], nv[3] = {0, 0, 0}, B[9] = {0};
            int b[3];
            for (int d = 0; d < 3; d++) {
                b[d] = (int)(X[d] * inv - .5f);
                float f = fx[d] = X[d] * inv - b[d];
                w[0][d] = .5f * (1.5f - f) * (1.5f - f);
                w[1][d] = .75f - (f - 1) * (f - 1);
                w[2][d] = .5f * (f - .5f) * (f - .5f);
            }
            for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) for (int k = 0; k < 3; k++) {
                float q[3] = {i - fx[0], j - fx[1], k - fx[2]}, W = w[i][0] * w[j][1] * w[k][2];
                float *g = grid + 4 * (((size_t)(b[0] + i) * ny + b[1] + j) * nz + b[2] + k);
                for (int d = 0; d < 3; d++) {
                    nv[d] += W * g[d];
                    for (int e = 0; e < 3; e++) B[3 * d + e] += 4 * inv * W * g[d] * q[e];
                }
            }
            memcpy(c, B, sizeof B);
            float hi[3] = {(nx - 4) * dx, (ny - 4) * dx, (nz - 4) * dx};
            for (int d = 0; d < 3; d++) {
                v[3 * p + d] = nv[d];
                X[d] += dt * nv[d];
                float lo = (d == 2 ? 2.05f : 3) * dx;
                if (X[d] < lo) X[d] = lo;
                if (X[d] > hi[d]) X[d] = hi[d];
            }
            J[p] *= 1 + dt * (B[0] + B[4] + B[8]);
            if (J[p] > 1.02f) J[p] = 1.02f;
            if (J[p] < .6f) J[p] = .6f;
        }
    }
}

/* Smooth density field for surface extraction. */
void splat(int n, const float *x, int nx, int ny, int nz, const float *org, float h, float rad, float *f) {
    int R = (int)ceilf(rad / h);
    memset(f, 0, (size_t)nx * ny * nz * sizeof(float));
    for (int p = 0; p < n; p++) {
        float q[3];
        int c[3];
        for (int d = 0; d < 3; d++) { q[d] = (x[3 * p + d] - org[d]) / h; c[d] = (int)floorf(q[d] + .5f); }
        for (int i = c[0] - R; i <= c[0] + R; i++) for (int j = c[1] - R; j <= c[1] + R; j++) for (int k = c[2] - R; k <= c[2] + R; k++) {
            if (i < 0 || j < 0 || k < 0 || i >= nx || j >= ny || k >= nz) continue;
            float a = i - q[0], b = j - q[1], e = k - q[2], r2 = (a * a + b * b + e * e) * h * h / (rad * rad);
            if (r2 < 1) { float u = 1 - r2; f[((size_t)i * ny + j) * nz + k] += u * u * u; }
        }
    }
}
