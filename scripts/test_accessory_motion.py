"""The keyed swing of a Spin (a throttle that opens and closes). Standard library only."""

import re
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from accessory_motion import Accessory, path  # noqa: E402
from bake_accessory import ACCESSORIES, Spin, explode_tracks, operating_tracks, rotate, spin_angles  # noqa: E402
from slick_lesson import simulate  # noqa: E402


class SpinAngles(unittest.TestCase):
    def test_keyed_angles_go_out_and_back(self):
        spin = Spin("x", (0, 0, 0), (0, 0, 1), 0, angles=((0.0, 0.0), (0.5, 60.0), (1.0, 0.0)))
        got = [round(math.degrees(a), 6) for a in spin_angles(spin, 4)]
        self.assertEqual(got, [0.0, 30.0, 60.0, 30.0, 0.0])

    def test_turning_parts_are_unchanged(self):
        self.assertAlmostEqual(spin_angles(Spin("x", (0, 0, 0), (0, 0, 1), 2), 4)[-1], 2 * math.tau)

    def test_psh5bd_is_defined(self):
        self.assertEqual(ACCESSORIES["bendix-psh5bd-carburetor"].issue, 353)


class CombinedMotion(unittest.TestCase):
    """glTF is in metres: CAD X is its X, CAD Y is minus its Z and CAD Z is its Y."""

    @staticmethod
    def place(tracks, i, point):
        values = {channel: v for _, channel, _, v, _ in tracks}
        turned = rotate(values["rotation"][i], point)
        return tuple(a + b for a, b in zip(turned, values.get("translation", [(0, 0, 0)] * (i + 1))[i]))

    def test_a_planet_turns_on_itself_and_rides_its_carrier(self):
        def about(x, degrees, **kw):
            return Spin("planet", x, (1, 0, 0), 0, angles=((0.0, 0.0), (1.0, degrees)), **kw)

        planet = about((0, 0, 10), -180.0, carrier=about((0, 0, 0), 90.0))
        tracks = list(operating_tracks(Accessory("m", "t", 0, "", spins=(planet,)), {"planet": 0}, 4))
        middle, rim = (self.place(tracks, 4, (0, r, 0)) for r in (0.010, 0.012))
        for got, want in ((middle, (0, 0, 0.010)), (rim, (0, 0, 0.008))):  # a quarter turn about X carries Z to minus Y; half a turn back points it inward
            for a, b in zip(got, want):
                self.assertAlmostEqual(a, b)

    def test_an_unscrewing_part_turns_until_it_is_free(self):
        move = path("bolt", (0.0, (0, 0, 0)), (0.5, (-20, 0, 0)), (1.0, (-20, 0, -5)))
        move = type(move)(move.pattern, move.vector, move.start, move.end, move.via, lead=40.0, free=10.0)
        turns = next(v for _, channel, _, v, _ in explode_tracks(Accessory("m", "t", 0, "", explode=(move,)), {"bolt": 0}) if channel == "rotation")
        self.assertAlmostEqual(turns[-1][0], -math.sin(math.pi / 4))  # 10 mm at 40 mm a turn

    def test_starter_gears_keep_their_ratios(self):
        import explore_accessories.kelly_erz_8011 as starter
        end = {k: v[-1][1] for k, v in starter.SIM.items()}
        self.assertAlmostEqual(end["motor"] / end["shaft"], 3.6, 4)
        # Where planet and fixed track touch, the planet stands still: carrier and own turn cancel.
        self.assertAlmostEqual(end["shaft"] * starter.TRACK + end["planet"] * starter.PLANET, 0.0, 2)
        self.assertEqual((starter.SIM["travel"][0][1], end["travel"], end["lift"]), (0.0, 0.0, 0.0))


class Lessons(unittest.TestCase):
    def test_stages_and_flows_cover_the_clip(self):
        for model, accessory in ACCESSORIES.items():
            story = accessory.story
            if story is None:
                continue
            with self.subTest(model):
                starts = [stage.progress for stage in story.stages]
                self.assertEqual(starts[0], 0)
                self.assertTrue(all(a < b for a, b in zip(starts, starts[1:])) and starts[-1] < 100)
                for stream in story.streams:
                    at = [t for t, _ in stream.rate]
                    self.assertEqual((at[0], at[-1]), (0.0, 1.0), stream.name)
                    self.assertEqual(at, sorted(at), stream.name)
                    self.assertTrue(all(0 <= rate <= 1 for _, rate in stream.rate), stream.name)
                    self.assertTrue(all(a != b for a, b in zip(stream.points, stream.points[1:])), stream.name)

    def test_no_flow_is_cut_away_with_the_model(self):
        """The viewer removes what stands in front of the cut, flows too, unless the story says they run there on purpose."""
        for model, accessory in ACCESSORIES.items():
            story = accessory.story
            if story is None or story.in_front:
                continue
            axis, at, lower = story.cut
            self.assertEqual((axis, lower), ("z", True), model)
            for stream in story.streams:
                with self.subTest(f"{model}: {stream.name}"):
                    self.assertTrue(any(-y <= at for _, y, _ in stream.points))  # glTF z is minus CAD y

    def test_carburetor_is_built_whole_and_opens_its_lesson_in_section(self):
        carburetor = ACCESSORIES["bendix-psh5bd-carburetor"]
        self.assertEqual(len(carburetor.story.stages), 9)
        self.assertEqual(carburetor.kwargs, {"sectioned": False})
        self.assertEqual(carburetor.story.cut, ("z", 0.0, True))
        whole = re.compile(carburetor.story.whole)
        self.assertTrue(whole.search("throttle_plate") and not whole.search("throttle_body"))

    def test_fuel_pump_teaches_six_stages_cut_at_its_centre_plane(self):
        story = ACCESSORIES["lycoming-lw15472-fuel-pump"].story
        self.assertEqual(len(story.stages), 6)
        self.assertEqual(story.cut, ("z", 0.0, True))
        self.assertNotIn("lycoming-lw15472-fuel-pump-parts", ACCESSORIES)

    def test_slick_magnetos_teach_the_impulse_coupling_and_the_plain_drive(self):
        impulse, plain = ACCESSORIES["slick-4251-magneto"], ACCESSORIES["slick-4250-magneto"]
        self.assertEqual((len(impulse.story.stages), len(plain.story.stages)), (7, 5))
        self.assertEqual(impulse.story.cut, ("z", 0.0, True))
        self.assertEqual(impulse.kwargs, {"model": "4251"})
        self.assertGreater(impulse.samples, 240)  # a long lesson with the rotor turning fast
        self.assertTrue(any(s.pattern.startswith(r"^impulse_pawl") for s in impulse.slides))
        self.assertFalse(plain.slides)

    def test_the_six_lead_slick_sparks_once_at_each_tower(self):
        """In two turns of the crankshaft (three of the rotor) at running speed, towers 1 to 6 fire once each."""
        keys, _ = simulate((("", "", 10, "run", 1080.0, ""),), 35.0, 6, 1 / 3)
        for tower in range(1, 7):
            level = [v for _, v in keys[f"spark_{tower}"]]
            self.assertEqual(sum(b > a for a, b in zip(level, level[1:])), 1, f"tower {tower}")


if __name__ == "__main__":
    unittest.main()
