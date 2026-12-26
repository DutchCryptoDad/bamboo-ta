from pathlib import Path
import re

from setuptools import find_packages, setup
from setuptools.command.build_py import build_py

ROOT_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = ROOT_DIR / "bamboo_ta"


class BuildWithChangelog(build_py):
    """Ship the repository changelog for bamboo_ta.changes() in wheels."""

    def run(self):
        super().run()
        # Editable installs already read the checkout's changelog.
        if not self.editable_mode:
            self.copy_file("CHANGELOG.md", str(Path(self.build_lib) / "bamboo_ta" / "CHANGELOG.md"))


def read_version() -> str:
    version_file = PACKAGE_DIR / "__version__.py"
    with version_file.open(encoding="utf-8") as f:
        match = re.search(r'__version__\s*=\s*[\'"](.+?)[\'"]', f.read())
        if match:
            return match.group(1)
    raise RuntimeError("Version string not found!")


def read_requirements(path: Path) -> list[str]:
    """Read non-comment requirement lines from the authoritative file."""
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


VERSION = read_version()
DESCRIPTION = "TA library for Pandas"
# PyPI has no checkout against which to resolve repository links.
REPOSITORY = "https://github.com/DutchCryptoDad/bamboo-ta"
LONG_DESCRIPTION = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
LONG_DESCRIPTION = re.sub(
    r"\]\((?!https?://|#)([^)\s]+)\)",
    lambda match: f"]({REPOSITORY}/blob/main/{match[1].removeprefix('./')})",
    LONG_DESCRIPTION,
).replace(f"{REPOSITORY}/blob/main/bamboo_ta/images/bamboo.png",
          "https://raw.githubusercontent.com/DutchCryptoDad/bamboo-ta/main/bamboo_ta/images/bamboo.png")

setup(
    name="bamboo-ta",
    cmdclass={"build_py": BuildWithChangelog},
    version=VERSION,
    author="DutchCryptoDad (DCD)",
    url="https://www.patreon.com/c/dutchalgotrading",
    description=DESCRIPTION,
    long_description=LONG_DESCRIPTION,
    long_description_content_type="text/markdown",
    packages=find_packages(include=("bamboo_ta", "bamboo_ta.*")),
    include_package_data=True,
    package_data={
        "bamboo_ta": [
            "py.typed",
            "*.pyi",
            "*/*.pyi",
            "data/*.json",
            "data/*.md",
            "images/*",
        ]
    },
    keywords=[
        "python",
        "pandas",
        "numpy",
        "trading",
        "indicator",
        "technical analysis",
    ],
    classifiers=[
        "Development Status :: 2 - Pre-Alpha",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Operating System :: Unix",
        "Operating System :: MacOS :: MacOS X",
        "Operating System :: Microsoft :: Windows",
    ],
    install_requires=read_requirements(ROOT_DIR / "requirements-runtime.txt"),
    extras_require={
        "data": ["ccxt>=4.5,<5"],
        "dev": [
            "pytest>=8",
            "hypothesis>=6.100",
            "mypy>=1.11",
            "psutil>=5.9",
            "twine",
            "build",
        ],
    },
    entry_points={
        "console_scripts": [
            "bta-start-here=bamboo_ta.start_here:main",
            "start-here=bamboo_ta.start_here:main",
            "bta-test-indicators=bamboo_ta.test_indicators:main",
            "bta-test-all-indicators=bamboo_ta.test_all_indicators:main",
        ],
    },
    python_requires=">=3.10",
    zip_safe=False,
)
