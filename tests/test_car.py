import re
import unittest

from cruise import car


def colours(svg):
    return set(re.findall(r"#[0-9A-F]{6}\b", svg))


class Paint(unittest.TestCase):
    def test_names_and_codes(self):
        self.assertEqual(car.paint("red"), car.RED)
        self.assertEqual(car.paint(" Blue "), car.COLOURS["blue"])
        self.assertEqual(car.paint("#3fb950"), "#3FB950")
        self.assertEqual(car.paint("3FB950"), "#3FB950")
        self.assertEqual(car.paint("#0af"), "#00AAFF")

    def test_a_code_without_quotes_is_a_comment_in_yaml_and_comes_out_empty(self):
        self.assertEqual(car.paint(""), car.RED)

    def test_anything_else_lists_what_there_is(self):
        for wrong in ("crimson", "#12345", "url(#x)", "red;"):
            with self.subTest(wrong), self.assertRaisesRegex(ValueError, "blue.*white"):
                car.paint(wrong)


class Shades(unittest.TestCase):
    def test_red_is_the_paint_it_was_drawn_in(self):
        self.assertEqual(car.shade("#8E1322", car.RED), "#8E1322")
        self.assertIn("#F2604A", car.defs(car.RED))

    def test_a_shade_keeps_its_place_between_dark_and_light(self):
        for name, colour in car.COLOURS.items():
            light = [sum(int(car.shade(c, colour)[i:i + 2], 16) for i in (1, 3, 5)) for c in ("#1B040C", "#3A0813", "#7A101E", "#D5302F", "#FFA183")]
            self.assertEqual(light, sorted(light), name)

    def test_the_lights_stay_the_lights(self):
        red, blue = (car.defs(c) + car.car(c) for c in (car.RED, car.COLOURS["blue"]))
        for light in ("#FF3527", "#FF6A55", "#EAF1FF", "#E8942E"):              # tail lamps, headlamp, brake
            self.assertIn(light, red)
            self.assertIn(light, blue)
        self.assertNotIn("#D5302F", colours(blue))


if __name__ == "__main__":
    unittest.main()
