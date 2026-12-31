import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

from src import partie_b as b
from src.common import ROOT
from src.gaussians import init_from_points, render, rotmat, save_ply
from src.scenes import synthetic

CFG = {"seed": 0, "size": 32, "n_train": 12, "n_test": 1, "init_points": 120}


class PartieB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.train_gs import views_of
        s = synthetic(CFG)
        cls.vues = views_of(s, range(12), "cpu")
        cls.g = init_from_points(s["points"], s["colors"], "cpu")
        cls.g["rot"] = torch.randn(120, 4)
        cls.g["opacity"] = torch.linspace(-5, 3, 120)
        cls.g["scale"] = cls.g["scale"] + torch.randn(120, 3) * .3

    def test_ply_meme_image(self):
        with tempfile.TemporaryDirectory() as d:
            save_ply(Path(d) / "a.ply", self.g)
            g = b.lire_ply(Path(d) / "a.ply")
        v = self.vues[3][0]
        self.assertLess((b.rendu(g, v, 1., "torch") - render(self.g, v, 1.)).abs().max(), 1e-4)

    def test_harmoniques_orthonormees(self):
        d = torch.nn.functional.normalize(torch.randn(200000, 3, generator=torch.Generator().manual_seed(0)), dim=1)
        cols = []
        for i in range(16):
            sh = torch.zeros(1, 16, 3)
            sh[0, 0], sh[0, i] = 10, sh[0, i] + 1  # decalage pour eviter la troncature a 0
            base = torch.zeros(1, 16, 3)
            base[0, 0] = 10
            cols.append((b.couleurs_sh(sh.expand(len(d), -1, -1), d) - b.couleurs_sh(base.expand(len(d), -1, -1), d))[:, 0]
                        if i else torch.full((len(d),), .28209479))
        Y = torch.stack(cols, 1)
        self.assertLess((Y.T @ Y * 4 * np.pi / len(d) - torch.eye(16)).abs().max(), .03)

    def test_repere(self):
        centre, haut, dist, _ = b.repere(self.vues)
        np.testing.assert_allclose(centre, [0, 0, .25], atol=.01)
        self.assertGreater(haut[2], .999)
        self.assertAlmostEqual(dist, 3, places=2)

    def test_isoler(self):
        with tempfile.TemporaryDirectory() as d:
            save_ply(Path(d) / "a.ply", self.g)
            c = b.isoler(Path(d) / "a.ply", self.vues, Path(d) / "b.ply", .2)
            q = b.lire_ply(Path(d) / "b.ply")
        dist = b.repere(self.vues)[2]
        proche = (self.g["xyz"] - torch.tensor(c, dtype=torch.float32)).norm(dim=1) < .2 * dist
        petit = self.g["scale"].exp().amax(1) < .15 * dist
        self.assertTrue(0 < len(q["xyz"]) < 120)
        torch.testing.assert_close(q["xyz"], self.g["xyz"][proche & petit])
        torch.testing.assert_close(q["rot"], self.g["rot"][proche & petit])

    @unittest.skipUnless((ROOT / "outils/node_modules").exists(), "splat-transform absent")
    def test_compression_et_redressement(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            save_ply(d / "a.ply", self.g)
            v = b.compresser(d / "a.ply", d / "v")
            n = {k: len(b.lire_ply(p)["xyz"]) for k, (p, _) in v.items()}
            attendu = int((torch.sigmoid(self.g["opacity"]) > .05).sum())  # seuil sur l'opacite reelle, pas le logit
            self.assertEqual(n, {"original": 120, "elague": attendu, "leger": attendu, "compresse": attendu})
            c = torch.tensor([.5, -.3, .2])  # scene decentree
            save_ply(d / "c.ply", self.g | {"xyz": self.g["xyz"] + c})
            vues = [((R, t - R @ c, *r), im) for (R, t, *r), im in self.vues]
            b.page_html(d / "c.ply", vues, d / "s.html", d / "v", 1.)
            q, g = b.lire_ply(d / "v/redresse.ply"), self.g
            # haut (z) -> -y ; centre -> origine ; covariance tournee de la meme facon
            np.testing.assert_allclose(-q["xyz"][:, 1], g["xyz"][:, 2] - .25, atol=.02)
            np.testing.assert_allclose(q["xyz"].norm(dim=1), (g["xyz"] - torch.tensor([0, 0, .25])).norm(dim=1), atol=.02)
            def cov(h):
                M = rotmat(h["rot"]) * h["scale"].exp()[:, None]
                return M @ M.transpose(1, 2)
            torch.testing.assert_close(cov(q)[:, 1, 1], cov(g)[:, 2, 2], rtol=.05, atol=1e-4)


if __name__ == "__main__":
    unittest.main()
