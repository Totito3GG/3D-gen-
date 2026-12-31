"""Metriques : formes 3D (Chamfer, MMD, COV, 1-NNA) et images (PSNR, SSIM)."""
import torch
import torch.nn.functional as F


def chamfer(a, b):
    """Distance de Chamfer (carres) entre lots de nuages [B,N,3]."""
    d = torch.cdist(a, b).square()
    return d.min(2).values.mean(1) + d.min(1).values.mean(1)


def pairwise_chamfer(A, B, chunk=64):
    i, j = torch.meshgrid(torch.arange(len(A)), torch.arange(len(B)), indexing="ij")
    i, j = i.flatten(), j.flatten()
    return torch.cat([chamfer(A[p], B[q]) for p, q in zip(i.split(chunk), j.split(chunk))]).view(len(A), len(B))


def generation_metrics(gen, ref):
    """MMD bas = fidele ; COV haut = divers ; 1-NNA ideal = 0.5 (indiscernable), 1 = tres different."""
    gr, gg, rr = pairwise_chamfer(gen, ref), pairwise_chamfer(gen, gen), pairwise_chamfer(ref, ref)
    full = torch.cat([torch.cat([gg, gr], 1), torch.cat([gr.T, rr], 1)])
    full.fill_diagonal_(float("inf"))
    is_gen = torch.arange(len(full), device=full.device) < len(gen)
    return {"MMD-CD x1000": gr.min(0).values.mean().item() * 1000,
            "COV": gr.argmin(1).unique().numel() / len(ref),
            "1-NNA": (is_gen[full.argmin(1)] == is_gen).float().mean().item()}


def psnr(a, b):
    return -10 * torch.log10(F.mse_loss(a, b).clamp_min(1e-10))


def ssim(a, b, size=11, sigma=1.5):
    """SSIM d'images [H,W,3] dans [0,1]."""
    x = torch.arange(size, device=a.device, dtype=a.dtype) - size // 2
    g = torch.exp(-x**2 / (2 * sigma**2))
    k = (g[:, None] * g / g.sum()**2).expand(3, 1, size, size)
    a, b = a.permute(2, 0, 1)[None], b.permute(2, 0, 1)[None]
    def blur(t): return F.conv2d(t, k, groups=3)
    ma, mb = blur(a), blur(b)
    va, vb, cab = blur(a*a) - ma**2, blur(b*b) - mb**2, blur(a*b) - ma*mb
    return (((2*ma*mb + 1e-4) * (2*cab + 9e-4)) / ((ma**2 + mb**2 + 1e-4) * (va + vb + 9e-4))).mean()
