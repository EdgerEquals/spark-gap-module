"""Compiled A* for maze_route.py (numba). Same moves and costs as maze_route.astar, about a hundred times faster.
Written for this project (Claude, 2026-11-10). numba is BSD-2-Clause, used as a library."""
import numpy as np
from numba import njit


@njit(cache=True)
def _push(hk, hv, n, k, v):
    if n >= hk.shape[0]:
        return -1
    i = n
    hk[i] = k; hv[i] = v
    while i > 0:
        p = (i - 1) >> 1
        if hk[p] <= hk[i]:
            break
        tk = hk[p]; hk[p] = hk[i]; hk[i] = tk
        tv = hv[p]; hv[p] = hv[i]; hv[i] = tv
        i = p
    return n + 1


@njit(cache=True)
def _pop(hk, hv, n):
    k = hk[0]; v = hv[0]
    n -= 1
    hk[0] = hk[n]; hv[0] = hv[n]
    i = 0
    while True:
        a = 2 * i + 1; b = a + 1; m = i
        if a < n and hk[a] < hk[m]:
            m = a
        if b < n and hk[b] < hk[m]:
            m = b
        if m == i:
            break
        tk = hk[m]; hk[m] = hk[i]; hk[i] = tk
        tv = hv[m]; hv[m] = hv[i]; hv[i] = tv
        i = m
    return k, v, n


@njit(cache=True)
def astar_nb(free, S, T, SO, HI, via_block, via_soft, soft_cost, via_cost, x0, x1, y0, y1, max_exp, heap_cap, hist_w=0.0):
    NL, N, _ = free.shape
    NN = N * N
    g = np.full(NL * NN, np.inf, dtype=np.float32)
    prev = np.full(NL * NN, -1, dtype=np.int32)
    closed = np.zeros(NL * NN, dtype=np.bool_)
    hk = np.empty(heap_cap, dtype=np.float32)
    hv = np.empty(heap_cap, dtype=np.int32)
    n = 0
    dxs = np.array([1, -1, 0, 0, 1, 1, -1, -1]); dys = np.array([0, 0, 1, -1, 1, -1, 1, -1])
    cs = np.array([1.0, 1.0, 1.0, 1.0, 1.414, 1.414, 1.414, 1.414])
    for l in range(NL):
        for y in range(N):
            for x in range(N):
                if S[l, y, x]:
                    s = l * NN + y * N + x
                    g[s] = 0.0
                    dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
                    n = _push(hk, hv, n, np.float32(max(dx, dy) + 0.414 * min(dx, dy)), s)
                    if n < 0:
                        return np.empty(0, dtype=np.int32)
    n_exp = 0
    while n > 0:
        f, s, n = _pop(hk, hv, n)
        if closed[s]:
            continue
        closed[s] = True
        l = s // NN; r = s - l * NN; y = r // N; x = r - y * N
        if T[l, y, x]:
            cnt = 0; k = s
            while k >= 0:
                cnt += 1; k = prev[k]
            out = np.empty(cnt, dtype=np.int32)
            k = s
            for i in range(cnt - 1, -1, -1):
                out[i] = k; k = prev[k]
            return out
        n_exp += 1
        if n_exp > max_exp:
            return np.empty(0, dtype=np.int32)
        gc = g[s]
        for d in range(8):
            nx = x + dxs[d]; ny = y + dys[d]
            if nx < 0 or ny < 0 or nx >= N or ny >= N:
                continue
            if not (free[l, ny, nx] or T[l, ny, nx] or (S[l, y, x] and S[l, ny, nx])):
                continue
            c = cs[d]
            ng = gc + c * (1.0 + hist_w * HI[l, ny, nx])      # PathFinder history: contested cells stay dearer
            if SO[l, ny, nx]:
                ng += c * soft_cost * (1.0 + HI[l, ny, nx])
            ns = l * NN + ny * N + nx
            if ng < g[ns]:
                g[ns] = ng; prev[ns] = s
                ddx = max(x0 - nx, 0, nx - x1); ddy = max(y0 - ny, 0, ny - y1)
                n = _push(hk, hv, n, np.float32(ng + max(ddx, ddy) + 0.414 * min(ddx, ddy)), ns)
                if n < 0:
                    return np.empty(0, dtype=np.int32)
        if not via_block[y, x] and not S[l, y, x]:
            for ol in range(NL):
                if ol == l or not (free[ol, y, x] or T[ol, y, x]):
                    continue
                ng = gc + via_cost + (soft_cost * 10.0 if via_soft[y, x] else 0.0)
                ns = ol * NN + y * N + x
                if ng < g[ns]:
                    g[ns] = ng; prev[ns] = s
                    ddx = max(x0 - x, 0, x - x1); ddy = max(y0 - y, 0, y - y1)
                    n = _push(hk, hv, n, np.float32(ng + max(ddx, ddy) + 0.414 * min(ddx, ddy)), ns)
                    if n < 0:
                        return np.empty(0, dtype=np.int32)
    return np.empty(0, dtype=np.int32)
