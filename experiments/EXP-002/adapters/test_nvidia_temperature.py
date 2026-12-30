import unittest

from adapters.nvidia_adapter import temperature


class TemperatureTests(unittest.TestCase):

    def test_integer(self):
        self.assertEqual(temperature("58").value, 58)

    def test_decimal_guest(self):
        result = temperature("58.70")
        self.assertEqual(result.status, "known")
        self.assertEqual(result.value, 58.70)

    def test_decimal_host(self):
        result = temperature("58.75")
        self.assertEqual(result.status, "known")
        self.assertEqual(result.value, 58.75)

    def test_negative(self):
        self.assertEqual(temperature("-5.25").value, -5.25)

    def test_unsupported(self):
        self.assertEqual(temperature("N/A").status, "unsupported")

    def test_malformed(self):
        for value in ("abc", "58..75", "NaN", "inf", ""):
            result = temperature(value)
            self.assertEqual(result.status, "error")
            self.assertEqual(result.reason, "malformed-temperature")
