"""python3 test_cine.py : checks the maths and that every camera, lens and move works."""
import math, unittest
import cine
from cine import CAMERAS, LENSES, MOVES, pose, resolve

T = (0.0, 0.0, 1.0)
def dist(a, b): return math.dist(a, b)
def shot(**k): return resolve({"move": "static", **k}, 1.75)


class Framing(unittest.TestCase):
    def test_full_frame_50mm_is_about_40_degrees(self):
        r = resolve({"camera": "canon-r5c", "lens": "sigma-cine", "mm": 50, "move": "static"}, 1.75, 3/2)
        self.assertAlmostEqual(r["fov"], 39.6, delta=.1)
        self.assertAlmostEqual(r["ff"], 50, delta=.01)

    def test_longer_lens_stands_further_back(self):
        self.assertAlmostEqual(shot(mm=75)["dist"] / shot(mm=25)["dist"], 3, places=5)

    def test_two_times_anamorphic_sees_wider(self):
        a = resolve({"camera": "arri-alexa-35", "lens": "cooke-anamorphic", "mm": 50, "move": "static"}, 1.75, 2.39)
        b = resolve({"camera": "arri-alexa-35", "lens": "cooke-s4", "mm": 50, "move": "static"}, 1.75, 2.39)
        self.assertGreater(a["fov"], b["fov"] * 1.4)

    def test_vertical_video_turns_the_camera(self):
        r = resolve({"camera": "canon-r5c", "lens": "sigma-cine", "mm": 50, "move": "static"}, 1.75, 2/3)
        self.assertAlmostEqual(r["sensor_w"], 24, places=5)
        self.assertAlmostEqual(r["ff"], 50, places=5)

    def test_wider_stop_is_shallower(self):
        a, b = shot(mm=50, lens="zeiss-supreme", stop=1.5), shot(mm=50, lens="zeiss-supreme", stop=8)
        self.assertLess(a["far"] - a["near"], b["far"] - b["near"])

    def test_typo_gets_a_suggestion(self):
        with self.assertRaisesRegex(cine.ShotError, "sony-fx3"):
            shot(camera="sony-fx33")

    def test_warnings(self):
        self.assertTrue(shot(mm=33)["warn"])
        self.assertTrue(shot(lens="zoom-24-70", mm=50, stop=1.2)["warn"])
        self.assertTrue(resolve({"mm": 35, "size": "ECU", "move": "static"}, .2)["warn"])
        self.assertTrue(shot(move="follow")["warn"])
        self.assertEqual(shot()["warn"], [])


class Moves(unittest.TestCase):
    def p(self, mv, t, **k): return pose(shot(move=mv, travels=True, **k), t, T)

    def test_every_move_gives_a_clean_smooth_camera(self):
        for name in MOVES:
            with self.subTest(name):
                r, prev = shot(move=name, travels=True), None
                for i in range(201):
                    q = pose(r, i / 200, T)
                    axes = (q["right"], q["up"], q["back"])
                    for a in axes: self.assertAlmostEqual(cine._dot(a, a), 1, places=5)
                    self.assertAlmostEqual(cine._dot(q["right"], q["up"]), 0, places=5)
                    self.assertAlmostEqual(cine._dot(cine._cross(q["right"], q["up"]), q["back"]), 1, places=5)
                    self.assertGreater(q["mm"], 0)
                    if prev:  # no sudden flips
                        self.assertGreater(min(cine._dot(a, b) for a, b in zip(axes, prev)), .9)
                    prev = axes

    def test_every_camera_and_lens_works(self):
        for c in CAMERAS:
            for l, v in LENSES.items():
                for mm in v["mm"]:
                    r = shot(camera=c, lens=l, mm=mm)
                    self.assertTrue(0 < r["dist"] < 1000 and 0 < r["fov"] < 180, (c, l, mm))

    def test_directions(self):
        self.assertGreater(self.p("orbit-right", 1)["pos"][0], self.p("orbit-right", 0)["pos"][0])
        self.assertLess(self.p("truck-left", 1)["pos"][0], self.p("truck-left", 0)["pos"][0])
        self.assertLess(dist(self.p("push-in", 1)["pos"], T), dist(self.p("push-in", 0)["pos"], T))
        self.assertGreater(self.p("crane-up", 1)["pos"][2], self.p("crane-up", 0)["pos"][2])
        self.assertLess(self.p("pan-right", 0)["back"][0] * -1, 0)     # starts looking left
        self.assertLess(self.p("tilt-up", 0)["back"][2] * -1, 0)       # starts looking down
        self.assertGreater(self.p("follow", .5)["pos"][1], 1)          # behind something facing -Y
        self.assertLess(self.p("lead", .5)["pos"][1], -1)

    def test_roll_right_leans_right(self):
        self.assertLess(self.p("roll-right", 1)["right"][2], -.2)

    def test_dolly_zoom_keeps_subject_size(self):
        size = [q["mm"] / dist(q["pos"], T) for q in (self.p("dolly-zoom-in", t) for t in (0, .5, 1))]
        for s in size: self.assertAlmostEqual(s / size[0], 1, places=5)

    def test_loops_close(self):
        for m in ("full-orbit", "boomerang"):
            self.assertLess(dist(self.p(m, 0)["pos"], self.p(m, 1)["pos"]), 1e-6)

    def test_menu_is_up_to_date(self):
        self.assertEqual((cine.ROOT / "MENU.md").read_text(), cine.menu_text())


if __name__ == "__main__":
    unittest.main()
