"""Run the 42 mapped synthetic cases while denying project data/model reads."""
from pathlib import Path
import argparse
import hashlib
import importlib
import importlib.metadata
import json
import os
import platform
import sys
import unittest


ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if not output.is_relative_to(ROOT / "results/rf_benign_density_coverage_v42/revisions") or output.exists():
        raise ValueError("Exclusive output must be inside a new42 document revision")
    runtime_tmp = ROOT / "tools/_runtime/rf42_synthetic"
    runtime_tmp.mkdir(parents=True, exist_ok=True)
    os.environ["RF42_SYNTHETIC_TMP"] = str(runtime_tmp)
    blocked = []
    suite_finished = False
    forbidden_suffixes = {".npz", ".npy", ".joblib", ".pkl", ".csv", ".pcap", ".pcapng", ".cap"}

    def deny_real_read(event, arguments):
        if event != "open" or not isinstance(arguments[0], (str, bytes, os.PathLike)):
            return
        path = Path(os.fsdecode(arguments[0])).resolve()
        mode = arguments[1]
        flags = arguments[2]
        writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or bool(flags & (os.O_WRONLY | os.O_RDWR))
        if writing:
            # Tests can write synthetic fixtures only under the designated workspace.
            if path.is_relative_to(ROOT) and not path.is_relative_to(runtime_tmp) and not (suite_finished and path == output):
                raise PermissionError("Synthetic suite cannot write project artifacts")
            return
        if (path.is_relative_to(ROOT) and (path.suffix.lower() in forbidden_suffixes
                or path.is_relative_to(ROOT / "DatasetsIoTBotnet")
                or path.is_relative_to(ROOT / "results/new_dataset_recheck_v1/extracted_dataset"))):
            blocked.append(str(path.relative_to(ROOT)))
            raise PermissionError("Synthetic suite cannot read real data/models")

    # Import libraries first, then guard project numerical data during all test execution.
    import numpy
    sys.addaudithook(deny_real_read)
    module = importlib.import_module("tests.experiments.rf_benign_density_coverage_v42.test_methods")
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    identifiers = [t.id() for group in suite for t in group]

    class Recording(unittest.TextTestResult):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.cases = []

        def addSuccess(self, test):
            super().addSuccess(test)
            self.cases.append(dict(test=test.id(), status="passed"))

    result = unittest.TextTestRunner(verbosity=2, resultclass=Recording).run(suite)
    report = dict(status="passed" if result.wasSuccessful() else "failed", tests_run=result.testsRun,
                  failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped),
                  test_identifiers=identifiers, passed_cases=result.cases,
                  failure_details=[dict(test=t.id(), traceback=trace) for t, trace in result.failures + result.errors],
                  synthetic_only=True, real_numeric_file_reads=0, real_data_writes=0,
                  blocked_real_read_attempts=blocked, real_FIT_CAL_EVAL_opened=False,
                  new_models=0, new_cuts=0, new_predictions_on_real_data=0,
                  runtime=dict(python=platform.python_version(), numpy=numpy.__version__,
                               packages={name: importlib.metadata.version(name) for name in
                                         ("scikit-learn", "joblib", "scipy", "threadpoolctl")}))
    source_files = [*sorted((ROOT / "src/experiments/rf_benign_density_coverage_v42").glob("*.py")),
                    *sorted((ROOT / "tests/experiments/rf_benign_density_coverage_v42").glob("*.py"))]
    report["source_and_test_hashes"] = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                      for p in source_files}
    suite_finished = True
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
    print(json.dumps({k: report[k] for k in ("status", "tests_run", "failures", "errors", "skipped")}))
    return 0 if result.wasSuccessful() and result.testsRun == 42 and not result.skipped else 1


if __name__ == "__main__":
    raise SystemExit(main())
