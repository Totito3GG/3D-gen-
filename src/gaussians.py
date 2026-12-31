"""Representation Gaussian Splatting et rendu differentiable.

Deux moteurs : 'torch' (ecrit ici, lisible, petites images, CPU) et 'gsplat' (CUDA, scenes reelles).
Chaque gaussienne : centre xyz, log-echelles (3), quaternion wxyz, logit d'opacite, couleur RGB (logit).
"""
import numpy as np
import torch

KEYS = ("xyz", "scale", "rot", "opacity", "color")


def init_from_points(points, colors, device):
    p = torch.tensor(points, dtype=torch.float32, device=device)
    d = torch.cat([torch.cdist(c, p).topk(4, largest=False).values[:, 1:].mean(1) for c in p.split(2048)])
    c = torch.tensor(colors, dtype=torch.float32, device=device).clamp(.02, .98)
    rot = torch.zeros(len(p), 4, device=device)
    rot[:, 0] = 1
    return {"xyz": p, "scale": (d.clamp(1e-3, .3) * .7).log()[:, None].repeat(1, 3), "rot": rot,
            "opacity": torch.full((len(p),), -1., device=device), "color": torch.logit(c)}


def rotmat(q):
    w, x, y, z = torch.nn.functional.normalize(q, dim=-1).unbind(-1)
    return torch.stack([1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y), 2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x),
                        2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)], -1).unflatten(-1, (3, 3))


def render_torch(g, R, t, K, W, H, bg, color, tile=16):
    """tile : cote des tuiles ; seules les gaussiennes a moins de 4 sigma d'une tuile y sont calculees."""
    cam = g["xyz"] @ R.T + t
    keep = cam[:, 2] > .05
    order = cam[:, 2].detach().masked_fill(~keep, float("inf")).argsort()[:int(keep.sum())]  # avant -> arriere
    x, y, z = cam[order].unbind(1)
    fx, fy = K[0, 0], K[1, 1]
    uv = torch.stack([fx * x / z + K[0, 2], fy * y / z + K[1, 2]], 1)
    o = torch.zeros_like(z)
    J = torch.stack([fx / z, o, -fx * x / z**2, o, fy / z, -fy * y / z**2], 1).view(-1, 2, 3)
    # covariance 3D = (Rot.S)(Rot.S)^T, projetee par la jacobienne de la perspective
    M = J @ R @ (rotmat(g["rot"][order]) * g["scale"][order].exp()[:, None])
    C = M @ M.transpose(1, 2)
    a, b, d = C[:, 0, 0] + .1, C[:, 0, 1], C[:, 1, 1] + .1  # +0.1 px^2 : anticrenelage
    det = a * d - b * b
    op, col = torch.sigmoid(g["opacity"][order]), color[order]
    with torch.no_grad():
        rx, ry = 4 * a.sqrt(), 4 * d.sqrt()
    rows = []
    for y0 in range(0, H, tile):
        row = []
        for x0 in range(0, W, tile):
            x1, y1 = min(x0 + tile, W), min(y0 + tile, H)
            s = ((uv[:, 0] + rx > x0) & (uv[:, 0] - rx < x1) & (uv[:, 1] + ry > y0) & (uv[:, 1] - ry < y1)).nonzero()[:, 0]
            gy, gx = torch.meshgrid(torch.arange(y0, y1, device=z.device) + .5,
                                    torch.arange(x0, x1, device=z.device) + .5, indexing="ij")
            dx, dy = gx.reshape(-1, 1) - uv[s, 0], gy.reshape(-1, 1) - uv[s, 1]
            e = (d[s] * dx * dx - 2 * b[s] * dx * dy + a[s] * dy * dy) / det[s]
            al = op[s] * torch.exp(-.5 * e)
            T = torch.cat([dx.new_ones(len(dx), 1), torch.cumprod(1 - al + 1e-7, 1)], 1)  # transmittance
            row.append(((al * T[:, :-1]) @ col[s] + T[:, -1:] * bg).view(y1 - y0, x1 - x0, 3))
        rows.append(torch.cat(row, 1))
    return torch.cat(rows)


def render_gsplat(g, R, t, K, W, H, bg, color):
    from gsplat import rasterization
    view = torch.eye(4, device=R.device)
    view[:3, :3], view[:3, 3] = R, t
    img, _, _ = rasterization(g["xyz"], g["rot"], g["scale"].exp(), torch.sigmoid(g["opacity"]), color,
                              view[None], K[None], W, H, near_plane=.05, packed=False,  # packed=True refuse un fond dans gsplat 1.5.3
                              backgrounds=torch.full((1, 3), float(bg), device=R.device))
    return img[0]


def render(g, view, bg, backend="torch", color=None):
    """view = (R, t, K, W, H)."""
    color = torch.sigmoid(g["color"]) if color is None else color
    return (render_gsplat if backend == "gsplat" else render_torch)(g, *view, bg, color)


def importance(g, views, backend):
    """Contribution de chaque gaussienne aux images : derivee de l'image par rapport a sa couleur,
    c'est-a-dire la somme de ses poids alpha*transmittance. Valable pour les deux moteurs."""
    g = {k: v.detach() for k, v in g.items()}
    c = torch.zeros(len(g["xyz"]), 3, device=g["xyz"].device, requires_grad=True)
    for v in views:
        render(g, v, 0., backend, c).sum().backward()
    return c.grad[:, 0]


# ---------- stockage ----------

def save_ply(path, g):
    """PLY standard 3DGS (float32), lisible par SuperSplat et les autres visionneuses."""
    n = len(g["xyz"])
    names = ["x", "y", "z", "nx", "ny", "nz", "f_dc_0", "f_dc_1", "f_dc_2", "opacity",
             "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]
    dc = (torch.sigmoid(g["color"]) - .5) / .28209479
    a = torch.cat([g["xyz"], torch.zeros_like(g["xyz"]), dc, g["opacity"][:, None], g["scale"], g["rot"]], 1)
    head = f"ply\nformat binary_little_endian 1.0\nelement vertex {n}\n" + \
        "".join(f"property float {k}\n" for k in names) + "end_header\n"
    with open(path, "wb") as f:
        f.write(head.encode())
        f.write(a.detach().cpu().numpy().astype("<f4").tobytes())


def save_quantized(path, g):
    """Positions sur 16 bits, reste sur 8 bits (min-max par canal), puis compression zip."""
    out = {}
    for k in KEYS:
        v = g[k].detach()
        if k == "rot":
            v = torch.nn.functional.normalize(v, dim=1)
        if k in ("opacity", "color"):
            v = torch.sigmoid(v)
        v = v.cpu().numpy().reshape(len(v), -1)
        levels, typ = (65535, np.uint16) if k == "xyz" else (255, np.uint8)
        lo, hi = v.min(0), v.max(0)
        out[k] = np.round((v - lo) / np.maximum(hi - lo, 1e-9) * levels).astype(typ)
        out[k + "_lohi"] = np.stack([lo, hi]).astype(np.float32)
    np.savez_compressed(path, **out)


def load_quantized(path, device="cpu"):
    z, g = np.load(path), {}
    for k in KEYS:
        lo, hi = z[k + "_lohi"]
        v = z[k] / (65535 if k == "xyz" else 255) * np.maximum(hi - lo, 1e-9) + lo
        v = torch.tensor(v, dtype=torch.float32, device=device)
        if k in ("opacity", "color"):
            v = torch.logit(v.clamp(.001, .999))
        g[k] = v[:, 0] if k == "opacity" else v
    return g
