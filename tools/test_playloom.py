r"""Run every Playloom skill test. No arguments or test selection.

After reviewing test additions or renames, regenerate the inventory from the root:
    python3 -B -c 'from tools.test_playloom import discover; print(*sorted(discover()), sep="\n")' > tools/playloom-tests.txt
Review the inventory diff and run this script again. Protected CI can additionally
pin PLAYLOOM_TEST_IDS_SHA256 and PLAYLOOM_TEST_SOURCE_SHA256 after independent review.
"""
import ast
from functools import partial
import hashlib
import importlib
import os
from pathlib import Path
import shutil
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / 'tools' / 'playloom-tests.txt'


def placeholder(method):
    """Catch empty or constant-only test bodies before unittest can report success."""
    def constant(expression):
        return not any(isinstance(node, (ast.Name, ast.Call, ast.Attribute))
                       for node in ast.walk(expression))

    for statement in method.body:
        if isinstance(statement, ast.Return):
            return True
        if isinstance(statement, ast.Pass):
            continue
        if isinstance(statement, ast.Assert) and constant(statement.test):
            continue
        if isinstance(statement, ast.Expr):
            value = statement.value
            if isinstance(value, ast.Constant):
                continue
            if (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
                    and value.func.attr.startswith('assert') and value.args
                    and all(constant(arg) for arg in value.args)):
                continue
        return False
    return True


def check_source(path):
    # Python silently replaces duplicate definitions during import.
    tree = ast.parse(path.read_bytes(), filename=str(path))
    seen = set()
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        for method in cls.body:
            if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) or not method.name.startswith('test'):
                continue
            name = f'{cls.name}.{method.name}'
            if name in seen:
                raise ValueError(f'duplicate test definition: {path}:{method.lineno} {name}')
            seen.add(name)
            if placeholder(method):
                raise ValueError(f'placeholder test: {path}:{method.lineno} {name}')


def suite_digest(modules):
    digest = hashlib.sha256()
    for path in modules:
        digest.update(path.relative_to(ROOT).as_posix().encode() + b'\0')
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def discover():
    """Load all skill modules, retaining unittest's module and class ordering."""
    cases = {}
    loader = unittest.TestLoader()
    modules = sorted(ROOT.glob('skills/*/scripts/test*.py'))
    modules.extend(sorted(path for path in ROOT.glob('tools/test*.py') if path != Path(__file__).resolve()))
    digest = suite_digest(modules)
    print(f'Test source SHA-256: {digest}', file=sys.stderr)
    if os.environ.get('PLAYLOOM_TEST_SOURCE_SHA256', digest) != digest:
        raise ValueError('test sources differ from PLAYLOOM_TEST_SOURCE_SHA256')
    for path in modules:
        check_source(path)
        sys.path.insert(0, str(path.parent))
        module = importlib.import_module(path.stem)
        if Path(module.__file__).resolve() != path:
            raise ValueError(f'conflicting test module: {path}')
        if hasattr(module, 'load_tests'):
            raise ValueError(f'test selection via load_tests is forbidden: {path}')
        suite = loader.loadTestsFromModule(module)
        if not suite.countTestCases():
            raise ValueError(f'empty test module: {path}')
        for group in suite:
            for case in group:
                if case.id() in cases:
                    raise ValueError(f'duplicate test ID: {case.id()}')
                cases[case.id()] = case
    if not cases:
        raise ValueError('no skill tests discovered')
    return cases


def verify_inventory(cases):
    expected = INVENTORY.read_text(encoding='utf-8').splitlines()
    if expected != sorted(set(expected)) or not expected:
        raise ValueError('test inventory must be nonempty, sorted and unique')
    if sorted(cases) != expected:
        missing = sorted(set(expected) - cases.keys())
        added = sorted(cases.keys() - set(expected))
        raise ValueError(f'test inventory mismatch: missing={missing}, added={added}')
    digest = hashlib.sha256(('\n'.join(expected) + '\n').encode()).hexdigest()
    print(f'Discovered {len(cases)} tests. Test IDs SHA-256: {digest}', file=sys.stderr)
    if os.environ.get('PLAYLOOM_TEST_IDS_SHA256', digest) != digest:
        raise ValueError('test inventory differs from PLAYLOOM_TEST_IDS_SHA256')


class StrictResult(unittest.TextTestResult):
    """Make skips and expected failures fatal, including inside fixtures and subtests."""

    def __init__(self, *args, expected, **kwargs):
        super().__init__(*args, **kwargs)
        self.pending = set(expected)

    def addSuccess(self, test):
        self.pending.remove(test.id())
        super().addSuccess(test)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.stop()

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.stop()

    def wasSuccessful(self):
        return super().wasSuccessful() and not (self.pending or self.skipped or self.expectedFailures)


def main():
    if len(sys.argv) != 1:
        raise ValueError('usage: python3 tools/test_playloom.py (no filters or arguments)')
    if not __debug__:
        raise ValueError('run Python with assertions enabled')
    for tool in ('ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            raise ValueError(f'{tool} is required on PATH')
    cases = discover()
    verify_inventory(cases)
    runner = unittest.TextTestRunner(resultclass=partial(StrictResult, expected=cases),
                                     verbosity=2, failfast=True)
    result = runner.run(unittest.TestSuite(cases.values()))
    if not result.shouldStop and (result.pending or result.testsRun != len(cases)):
        raise ValueError(f'incomplete run: executed {result.testsRun} of {len(cases)} tests')
    return result.wasSuccessful()


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    try:
        passed = main()
    except (OSError, ValueError, unittest.SkipTest, SystemExit) as error:
        sys.exit(f'Playloom tests blocked: {error}')
    sys.exit(0 if passed else 1)
