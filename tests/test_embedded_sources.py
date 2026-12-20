"""Properties of the embedded C sources that the README states, checked on the source text."""

from pathlib import Path
import re
import unittest


EMBEDDED = Path(__file__).resolve().parents[1] / "embedded"
ALLOCATION = re.compile(r"\b(malloc|calloc|realloc|free|aligned_alloc|alloca|strdup)\s*\(")
INPUT_OUTPUT = re.compile(r"#\s*include\s*<(stdio|stdlib)\.h>")


def sources(*folders):
    return [path for folder in folders for path in sorted((EMBEDDED / folder).rglob("*.[ch]"))]


class EmbeddedSourceTests(unittest.TestCase):
    def test_no_source_allocates_memory(self):
        files = sources("core", "display", "link", "host", "firmware/main")
        self.assertGreaterEqual(len(files), 12)
        calls = [f"{path.relative_to(EMBEDDED).as_posix()}: {match.group(1)}"
                 for path in files for match in ALLOCATION.finditer(path.read_text(encoding="utf-8"))]
        self.assertEqual(calls, [])

    def test_core_and_display_do_no_input_or_output(self):
        files = sources("core", "display")
        self.assertGreaterEqual(len(files), 8)
        self.assertEqual([path.name for path in files if INPUT_OUTPUT.search(path.read_text(encoding="utf-8"))], [])

    def test_no_variable_length_arrays_in_the_firmware_build(self):
        """The firmware's component is compiled with -Werror=vla, so a variable-length array cannot build."""
        text = (EMBEDDED / "firmware/main/CMakeLists.txt").read_text(encoding="utf-8")
        self.assertIn("-Werror=vla", text)


if __name__ == "__main__":
    unittest.main()
