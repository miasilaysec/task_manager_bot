"""Bütün testleri çalıştırır: python run_tests.py"""

import sys
from pathlib import Path

import pytest

if __name__ == "__main__":
    project_dir = Path(__file__).parent
    sys.exit(pytest.main(["-v", "--rootdir", str(project_dir), str(project_dir / "tests")]))
