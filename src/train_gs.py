"""Reconstruit une scene par Gaussian Splatting : python -m src.train_gs --config ..."""
import time

import numpy as np
import torch

from .common import device, load_config, outdir, save_json
from .gaussians import init_from_points, render, save_ply
from .metrics import psnr, ssim
from .scenes import load_scene


def views_of(scene, idx, dev):
    def ten(a): return torch.tensor(np.asarray(a), dtype=torch.float32, device=dev)
    out = []
    for i in idx:
        im = ten(scene["images"][i])
        out.append(((ten(scene["R"][i]), ten(scene["t"][i]), ten(scene["K"][i]), im.shape[1], im.shape[0]), im))
    return out


@torch.no_grad()
def evaluate(g, views, bg, backend):
    s = []
    for v, im in views:
        r = render(g, v, bg, backend).clamp(0, 1)
        s.append((psnr(r, im).item(), ssim(r, im).item()))
    return {"PSNR": float(np.mean([a for a, _ in s])), "SSIM": float(np.mean([b for _, b in s]))}


class Trainer:
    def __init__(self, g, cfg):
        self.cfg = cfg
        self.lrs = {"xyz": cfg["lr_xyz"], "scale": .01, "rot": .003, "opacity": .05, "color": .03}
        self.g = {k: v.clone().requires_grad_() for k, v in g.items()}
        self.opt = torch.optim.Adam([{"params": [v], "lr": self.lrs[k], "name": k} for k, v in self.g.items()], eps=1e-15)
        self.reset()

    def reset(self):
        self.grad = torch.zeros(len(self.g["xyz"]), device=self.g["xyz"].device)

    def replace(self, new, src):
        """Installe de nouveaux tenseurs en conservant l'etat Adam des gaussiennes gardees (src >= 0)."""
        for grp in self.opt.param_groups:
            k = grp["name"]
            st = self.opt.state.pop(self.g[k], None)
            p = new[k].detach().clone().requires_grad_()
            if st:
                for m in ("exp_avg", "exp_avg_sq"):
                    st[m] = st[m][src.clamp_min(0)] * (src >= 0).view(-1, *[1] * (p.dim() - 1))
                self.opt.state[p] = st
            grp["params"], self.g[k] = [p], p
        self.reset()

    @torch.no_grad()
    def densify(self):
        """Supprime les gaussiennes transparentes ; dedouble celles dont la position recoit le plus de gradient."""
        g = self.g
        idx = (torch.sigmoid(g["opacity"]) > .02).nonzero()[:, 0]
        n = min(self.cfg["max_gaussians"] - len(idx), len(idx) // 5)
        base = {k: v[idx].clone() for k, v in g.items()}
        src = idx
        if n > 0:
            top = self.grad[idx].topk(n).indices
            extra = {k: v[top].clone() for k, v in base.items()}
            extra["xyz"] += torch.randn_like(extra["xyz"]) * extra["scale"].exp()
            for d, sel in ((base, top), (extra, slice(None))):
                d["scale"][sel] -= np.log(1.6)
            base = {k: torch.cat([base[k], extra[k]]) for k in base}
            src = torch.cat([idx, torch.full((n,), -1, device=idx.device)])
        self.replace(base, src)

    def step(self, view, im, bg, progress):
        self.opt.param_groups[0]["lr"] = self.lrs["xyz"] * .05 ** progress
        r, w = render(self.g, view, bg, self.cfg["backend"]), self.cfg["ssim_weight"]
        loss = (1 - w) * (r - im).abs().mean() + w * (1 - ssim(r, im))
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        self.grad += self.g["xyz"].grad.norm(dim=1)
        self.opt.step()
        return loss.item()


def main(cfg):
    dev, bg, be = device(), cfg["background"], cfg["backend"]
    if be == "gsplat" and dev != "cuda":
        raise SystemExit("Le moteur gsplat demande un GPU NVIDIA : utiliser Colab ou Kaggle.")
    scene = load_scene(cfg)
    train = views_of(scene, np.flatnonzero(~scene["test"]), dev)
    test = views_of(scene, np.flatnonzero(scene["test"]), dev)
    tr = Trainer(init_from_points(scene["points"], scene["colors"], dev), cfg)
    log = [{"etape": 0, "n": len(tr.g["xyz"]), **evaluate(tr.g, test, bg, be)}]
    print(log[-1], flush=True)
    t0, order = time.time(), []
    for s in range(1, cfg["steps"] + 1):
        order = order or list(np.random.permutation(len(train)))
        tr.step(*train[order.pop()], bg, s / cfg["steps"])
        if s % cfg["densify_every"] == 0 and s <= cfg["densify_until"]:
            tr.densify()
        if s % max(1, cfg["steps"] // 5) == 0:
            log.append({"etape": s, "n": len(tr.g["xyz"]), "s": round(time.time() - t0, 1), **evaluate(tr.g, test, bg, be)})
            print(log[-1], flush=True)
    g = {k: v.detach() for k, v in tr.g.items()}
    torch.save({k: v.cpu() for k, v in g.items()}, outdir("checkpoints") / f"{cfg['name']}.pt")
    save_ply(outdir("checkpoints") / f"{cfg['name']}.ply", g)
    info = {"vues_train": len(train), "vues_test": len(test), "duree_s": time.time() - t0, "appareil": dev, "journal": log}
    if dev == "cuda":
        info["vram_max_Go"] = torch.cuda.max_memory_allocated() / 2**30
    save_json(outdir("results", cfg["name"]) / "train.json", info)


if __name__ == "__main__":
    main(load_config("configs/gs_synth_cpu.json"))
