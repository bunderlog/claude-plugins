"""A test waits for a state, never for a time (louie's principles): one that sleeps or reads a
stopwatch passes or fails by how loaded the machine is. testkit.until is the one place that polls
for a state; a line that measures a time budget on purpose says so with `# timed:` and why. The
Workflows' tests in JavaScript are left out: their timers only order the steps of one event loop."""

import os
import re
import unittest

TESTS = os.path.dirname(os.path.realpath(__file__))
# A sleep, or a clock read to time something.
WAITS = re.compile(r"\btime\.(?:sleep|monotonic|perf_counter)\(")


class Waits(unittest.TestCase):
    def test_no_test_sleeps_or_times_itself(self):
        found = []
        for folder, dirs, files in os.walk(TESTS):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(files):
                path = os.path.join(folder, name)
                if not name.endswith(".py") or path == os.path.join(TESTS, "testkit.py"):
                    continue
                with open(path, encoding="utf-8") as f:
                    for n, line in enumerate(f, 1):
                        if WAITS.search(line) and "# timed:" not in line:
                            found.append(f"{os.path.relpath(path, TESTS)}:{n}: {line.strip()}")
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
