"""python -m unittest discover tests"""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from src import scenes
from src.gaussians import importance, init_from_points, load_quantized, render, render_torch, save_quantized
from src.metrics import chamfer, generation_metrics, psnr, ssim

CFG = {"seed": 0, "size": 24, "n_train": 5, "n_test": 1, "init_points": 80, "test_every": 3}


def view(s, i):
    f = lambda a: torch.tensor(a[i], dtype=torch.float32)
    return f(s["R"]), f(s["t"]), f(s["K"]), CFG["size"], CFG["size"]


class Metrics(unittest.TestCase):
    def test_values(self):
        a = torch.rand(6, 50, 3)
        self.assertLess(chamfer(a, a[:, torch.randperm(50)]).max(), 1e-6)
        self.assertAlmostEqual(chamfer(torch.zeros(1, 1, 3), torch.ones(1, 1, 3)).item(), 6, places=5)
        self.assertEqual(generation_metrics(a, a + 10)["1-NNA"], 1)
        im = torch.rand(20, 20, 3)
        self.assertAlmostEqual(ssim(im, im).item(), 1, places=4)
        self.assertAlmostEqual(psnr(torch.zeros(4, 4, 3), torch.full((4, 4, 3), .1)).item(), 20, places=3)


class Splatting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = scenes.synthetic(CFG)
        cls.g = init_from_points(cls.s["points"], cls.s["colors"], "cpu")

    def test_single_gaussian_position(self):
        g = init_from_points(np.eye(4, 3), np.ones((4, 3)) * .5, "cpu")
        g = {k: v[:1] for k, v in g.items()} | {"xyz": torch.tensor([[.2, -.1, .3]]), "scale": torch.full((1, 3), -2.5)}
        R, t, K, W, H = view(self.s, 2)
        im = render(g, (R, t, K, W, H), 0.)[..., 0]
        gy, gx = torch.meshgrid(torch.arange(H) + .5, torch.arange(W) + .5, indexing="ij")
        q = K @ (R @ g["xyz"][0] + t)
        self.assertAlmostEqual(((im * gx).sum() / im.sum()).item(), (q[0] / q[2]).item(), delta=.1)
        self.assertAlmostEqual(((im * gy).sum() / im.sum()).item(), (q[1] / q[2]).item(), delta=.1)

    def test_tiles_match_full_render(self):
        v, c = view(self.s, 3), torch.sigmoid(self.g["color"])
        a, b = (render_torch(self.g, *v, 1., c, tile=k) for k in (8, 24))
        self.assertLess((a - b).abs().max(), .002)

    def test_front_hides_back(self):
        g = init_from_points(np.array([[0, 0, 3.], [0, 0, 2.], [9, 9, -5], [9, 8, -5]]),
                             np.array([[0, 1, 0], [1, 0, 0], [0, 0, 0], [0, 0, 0.]]), "cpu")
        g["opacity"][:] = 9
        K = torch.tensor([[24., 0, 12], [0, 24, 12], [0, 0, 1]])
        r, gr, _ = render(g, (torch.eye(3), torch.zeros(3), K, 24, 24), 0.)[12, 12]
        self.assertGreater(r, 10 * gr)

    def test_importance_sums_to_coverage(self):
        v = view(self.s, 0)
        cover = render(self.g, v, 0., color=torch.ones(80, 3))[..., 0].sum()
        self.assertAlmostEqual((importance(self.g, [v], "torch").sum() / cover).item(), 1, places=3)

    def test_quantized_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            save_quantized(Path(d) / "g.npz", self.g)
            q = load_quantized(Path(d) / "g.npz")
        v = view(self.s, 1)
        self.assertGreater(psnr(render(self.g, v, 1.), render(q, v, 1.)), 35)

    def test_colmap_reader(self):
        """Exporte la scene au format COLMAP ; les projections relues doivent coincider."""
        s = self.s
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "images").mkdir()
            (d / "sparse_txt").mkdir()
            K = s["K"][0]
            (d / "sparse_txt/cameras.txt").write_text(f"# c\n1 PINHOLE 24 24 {K[0,0]} {K[1,1]} {K[0,2]} {K[1,2]}\n")
            rows = ["# images"]
            for i, (R, t) in enumerate(zip(s["R"], s["t"])):
                e, U = np.linalg.eigh(np.array([  # quaternion par la methode de Bar-Itzhack
                    [R[0,0]+R[1,1]+R[2,2], R[2,1]-R[1,2], R[0,2]-R[2,0], R[1,0]-R[0,1]],
                    [R[2,1]-R[1,2], R[0,0]-R[1,1]-R[2,2], R[0,1]+R[1,0], R[0,2]+R[2,0]],
                    [R[0,2]-R[2,0], R[0,1]+R[1,0], R[1,1]-R[0,0]-R[2,2], R[1,2]+R[2,1]],
                    [R[1,0]-R[0,1], R[0,2]+R[2,0], R[1,2]+R[2,1], R[2,2]-R[0,0]-R[1,1]]]))
                rows += [" ".join(map(str, [i+1, *U[:, -1], *t, 1, f"im {i}.png"])), ""]
                Image.fromarray((s["images"][i] * 255).astype(np.uint8)).save(d / f"images/im {i}.png")
            (d / "sparse_txt/images.txt").write_text("\n".join(rows) + "\n")
            (d / "sparse_txt/points3D.txt").write_text("".join(
                f"{i} {p[0]} {p[1]} {p[2]} 10 20 30 0.5 1 2\n" for i, p in enumerate(s["points"])))
            c = scenes.colmap(CFG | {"scene": str(d)})
        def proj(q, i):
            x = (q["points"] @ q["R"][i].T + q["t"][i]) @ q["K"][i].T
            return x[:, :2] / x[:, 2:]
        for i in range(6):
            np.testing.assert_allclose(proj(c, i), proj(s, i), atol=1e-3)
        self.assertGreater(c["up"] @ [0, 0, 1], .9)


if __name__ == "__main__":
    unittest.main()
