import sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from maze_route import Router, raster, LAYERS, N, RES, HALF
R = Router(sys.argv[1]); net = sys.argv[2]
isl = R.islands(net)
print(net, "islands:", len(isl), [len(i) for i in isl])
blocked, via_block = R.masks(net, ignore_tracks=True)
fig, axs = plt.subplots(1, 3, figsize=(24, 8))
ext = [-HALF, HALF, HALF, -HALF]
for ax, L, name in zip(axs, LAYERS, ("F", "B")):
    img = np.zeros((N, N, 3)); img[blocked[L]] = (0.6, 0.6, 0.6)
    cols = [(1, 0, 0), (0, 0.7, 0), (0, 0, 1), (1, 0.5, 0), (0.6, 0, 0.6), (0, 0.6, 0.6)]
    for k, I in enumerate(isl):
        m = raster([it.geom for it in I if it.layer in (L, None)]); img[m] = cols[k % 6]
    ax.imshow(img, extent=ext); ax.set_title(f"{net} {name}.Cu (grey = blocked, ignoring tracks)")
axs[2].imshow(via_block, extent=ext, cmap="gray_r"); axs[2].set_title("via blocked")
for ax in axs:
    ax.set_xlim(-33 + 100 - 100, 33); ax.set_ylim(33, -33)
plt.tight_layout(); plt.savefig(f"diag_{net}.png", dpi=60)
