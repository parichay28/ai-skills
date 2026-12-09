#!/usr/bin/env python3
"""Self-tests for scripts/verify.py.

    python3 scripts/test_verify.py

Two kinds of test:

1. Maths, against published values. CIEDE2000 is checked against Sharma et al.'s
   reference pairs, which exist precisely because the formula is easy to get
   subtly wrong. SSIM is checked against identities and one analytic case.
2. Structure, against synthetic files with known defects. Each asserts that the
   checker fails what it should fail, not just passes what it should pass.
"""
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as V  # noqa: E402


class TestCIEDE2000(unittest.TestCase):
    """Sharma, Wu & Dalal (2005) reference pairs. Published ΔE00 to 4 dp."""

    CASES = [
        ((50.0000, 2.6772, -79.7751), (50.0000, 0.0000, -82.7485), 2.0425),
        ((50.0000, 3.1571, -77.2803), (50.0000, 0.0000, -82.7485), 2.8615),
        ((50.0000, 2.8361, -74.0200), (50.0000, 0.0000, -82.7485), 3.4412),
        ((50.0000, -1.3802, -84.2814), (50.0000, 0.0000, -82.7485), 1.0000),
        ((50.0000, -1.1848, -84.8006), (50.0000, 0.0000, -82.7485), 1.0000),
        ((50.0000, -0.9009, -85.5211), (50.0000, 0.0000, -82.7485), 1.0000),
    ]

    def test_reference_pairs(self):
        for lab1, lab2, expected in self.CASES:
            got = float(V.de00(np.array([lab1], float), np.array([lab2], float))[0])
            self.assertAlmostEqual(got, expected, places=3,
                                   msg=f"{lab1} vs {lab2}")

    def test_identity_is_zero(self):
        a = np.array([[50.0, 10.0, -20.0]])
        self.assertAlmostEqual(float(V.de00(a, a)[0]), 0.0, places=6)

    def test_symmetry(self):
        a = np.array([[40.0, -30.0, 15.0]])
        b = np.array([[60.0, 20.0, -25.0]])
        self.assertAlmostEqual(float(V.de00(a, b)[0]), float(V.de00(b, a)[0]), places=6)

    def test_black_against_white_is_large(self):
        # Lab(0,0,0) vs Lab(100,0,0): the L term alone is 100 / S_L(50) = 100
        d = float(V.de00(np.array([[0.0, 0, 0]]), np.array([[100.0, 0, 0]]))[0])
        self.assertGreater(d, 95)
        self.assertLess(d, 105)


class TestSSIM(unittest.TestCase):
    def test_identical_images(self):
        rng = np.random.default_rng(0)
        a = rng.random((64, 64, 3)) * 255
        self.assertGreater(V.ssim(a, a), 0.9999)

    def test_black_against_white(self):
        a = np.zeros((32, 32, 3))
        b = np.full((32, 32, 3), 255.0)
        self.assertLess(V.ssim(a, b), 0.01)

    def test_gain_invariant_near_unity(self):
        rng = np.random.default_rng(1)
        a = rng.random((48, 48, 3)) * 200 + 20
        self.assertGreater(V.ssim(a, a + 2), 0.99)

    def test_noise_lowers_score(self):
        rng = np.random.default_rng(2)
        a = np.full((40, 40, 3), 128.0)
        noisy = np.clip(a + rng.normal(0, 12, a.shape), 0, 255)
        score = V.ssim(a, noisy)
        self.assertLess(score, 0.95)
        self.assertGreater(score, 0.2)


class TestStructure(unittest.TestCase):
    """vector_check must reject each known way a file stops being pure vector."""

    GOOD = ('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" '
            'viewBox="0 0 10 10"><path d="M0,0 L10,0 L10,10 Z" fill="#000"/></svg>')

    def check(self, body):
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
            f.write(body)
            p = f.name
        try:
            return V.vector_check(p)
        finally:
            os.unlink(p)

    def test_clean_path_passes(self):
        r = self.check(self.GOOD)
        self.assertTrue(r["ok"], r["problems"])
        self.assertEqual(r["elements"], {"svg": 1, "path": 1})

    def test_group_and_defs_allowed(self):
        body = self.GOOD.replace("<path", "<defs><clipPath id='c'></clipPath></defs><g><path")
        body = body.replace("/></svg>", "/></g></svg>")
        self.assertTrue(self.check(body)["ok"])

    def test_image_rejected(self):
        body = self.GOOD.replace("<path", "<image href='data:image/png;base64,AAAA'/><path")
        r = self.check(body)
        self.assertFalse(r["ok"])
        self.assertIn("image", " ".join(r["problems"]))

    def test_text_rejected(self):
        body = self.GOOD.replace("<path", "<text x='0' y='5'>hi</text><path")
        r = self.check(body)
        self.assertFalse(r["ok"])
        self.assertIn("text", " ".join(r["problems"]))

    def test_base64_string_rejected_even_if_element_is_clean(self):
        body = self.GOOD.replace('fill="#000"', 'fill="#000" data-x="base64:AAAA"')
        r = self.check(body)
        self.assertFalse(r["ok"])
        self.assertIn("base64", " ".join(r["problems"]))

    def test_non_numeric_geometry_rejected(self):
        body = self.GOOD.replace('d="M0,0 L10,0 L10,10 Z"', 'd="M0,0 L10,0 L10,10 Z garbage"')
        r = self.check(body)
        self.assertFalse(r["ok"])
        self.assertGreater(r["invalid_paths"], 0)

    def test_malformed_xml_rejected(self):
        r = self.check("<svg><path></svg>")
        self.assertFalse(r["ok"])
        self.assertIn("well-formed", " ".join(r["problems"]))

    def test_no_paths_is_reported_not_rejected(self):
        # primitives are still vector, so this is a trace flag, not a defect
        r = self.check('<svg xmlns="http://www.w3.org/2000/svg"><rect width="1" height="1"/></svg>')
        self.assertTrue(r["ok"])
        self.assertFalse(r["has_paths"])


class TestEndToEnd(unittest.TestCase):
    """The full harness on a synthetic pair with a known answer."""

    def setUp(self):
        if not V.CHROME:
            self.skipTest("no Chrome")

    def render_pair(self, svg_fill):
        from PIL import Image, ImageDraw
        d = tempfile.mkdtemp()
        src = os.path.join(d, "src.png")
        im = Image.new("RGB", (120, 80), "white")
        ImageDraw.Draw(im).rectangle([20, 20, 100, 60], fill="#1a3d7c")
        im.save(src)
        svg = os.path.join(d, "out.svg")
        open(svg, "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="80" '
            f'viewBox="0 0 120 80"><rect width="120" height="80" fill="white"/>'
            f'<rect x="20" y="20" width="80" height="40" fill="{svg_fill}"/></svg>')
        return d, src, svg

    def test_matching_vector_passes(self):
        _, src, svg = self.render_pair("#1a3d7c")
        r = V.vector_check(svg)
        self.assertTrue(r["ok"])
        got = V.render(svg, "/tmp/_t1.png", 120, 80, "/tmp/_t1.svg")
        ref = np.array(__import__("PIL.Image", fromlist=["Image"])
                       .open(src).convert("RGB")).astype(float)
        # a 120 px raster has wide anti-aliased edges relative to the crisp
        # vector, so this is a sanity floor, not a fidelity claim
        self.assertGreater(V.ssim(got, ref), 0.90)

    def test_wrong_colour_is_caught(self):
        _, src, svg = self.render_pair("#c81e1e")     # red instead of navy
        got = V.render(svg, "/tmp/_t2.png", 120, 80, "/tmp/_t2.svg")
        from PIL import Image
        ref = np.array(Image.open(src).convert("RGB")).astype(float)
        d = V.de00(V.lab(got), V.lab(ref))
        # the rectangle is a third of the image, so use the mean and the tail,
        # not the median over a mostly-white canvas
        self.assertGreater(float(d.mean()), 5)
        self.assertGreater(float(np.percentile(d, 90)), 20)

    def test_missing_viewbox_exits(self):
        d = tempfile.mkdtemp()
        svg = os.path.join(d, "bad.svg")
        open(svg, "w").write('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10">'
                             '<path d="M0,0 L1,1 Z"/></svg>')
        with self.assertRaises(SystemExit):
            V.render(svg, "/tmp/_t3.png", 10, 10, "/tmp/_t3.svg")


if __name__ == "__main__":
    unittest.main(verbosity=2)
