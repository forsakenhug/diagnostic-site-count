import unittest
from diagnostic_count import parse


class CountTests(unittest.TestCase):
    def test_multiline_expression_is_one_site(self):
        log = "src/Alpha.cs:8:9: Make(\n    options) in an argument of Run\nsrc/Beta.cs:4:2: Other() in an argument of Run\nNested calls: 2 found\n"
        result = parse(log, (".cs",), True)
        self.assertEqual(result["count"], result["declared"])
        self.assertEqual([x["log_line"] for x in result["sites"]], [1, 3])

    def test_windows_drive_and_spaces(self):
        result = parse("D:\\A path\\abc.cs:3:12: diagnostic\r\n", (".cs",))
        self.assertEqual(result["sites"][0]["path"], "D:\\A path\\abc.cs")
        self.assertEqual(result["sites"][0]["column"], 12)

    def test_zero_and_missing_are_distinct(self):
        self.assertEqual(parse("Nested calls: none\n", (), True)["count"], 0)
        with self.assertRaises(ValueError):
            parse("No output here.\n", (), True)

    def test_mismatch_is_visible(self):
        result = parse("two lines of noise\nNested calls: 2 found\n", (), True)
        self.assertNotEqual(result["count"], result["declared"])

    def test_ignore_lookalike(self):
        result = parse("  src/Foo.cs:1:1: continuation\nfoo.txt:1:2: not selected\nsrc/Bar.cs:0:2: invalid\n", (".cs",))
        self.assertEqual(result["count"], 0)

    def test_duplicate_or_misplaced_summary(self):
        for log in ("Nested calls: none\nNested calls: none", "Nested calls: none\nfoo.cs:1:2: issue"):
            with self.subTest(log=log), self.assertRaises(ValueError):
                parse(log, (), True)


if __name__ == "__main__":
    unittest.main()
