"""Run a single sealed candidate against an evaluator-owned unittest module."""
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path


class Recorder(unittest.TextTestResult):
    def __init__(self, *args):
        super().__init__(*args)
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id().split(".")[-1])


def main():
    work, checks = map(Path, sys.argv[1:])
    sys.path.insert(0, str(work))
    spec = importlib.util.spec_from_file_location("frozen_acceptance", checks)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=Recorder).run(suite)
    errors = [(str(test), detail) for test, detail in result.errors + result.failures]
    print(json.dumps(dict(run=result.testsRun, passed=result.passed, problems=errors,
                          skipped=[str(x[0]) for x in result.skipped])))


if __name__ == "__main__":
    main()
