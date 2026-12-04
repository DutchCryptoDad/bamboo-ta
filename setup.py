from pathlib import Path
import os
import re

from setuptools import Extension, find_packages, setup
from setuptools.command.build_py import build_py

ROOT_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = ROOT_DIR / "bamboo_ta"

# Toggle compiled/Cython build mode for release wheels.
# Example:
#   BAMBOO_TA_BUILD_COMPILED=1 python -m build --wheel
BUILD_COMPILED = os.getenv("BAMBOO_TA_BUILD_COMPILED", "0") == "1"

# Optional packaging root for pre-compiled/Nuitka layouts.
NUITKA_DIST_SRC = os.getenv("NUITKA_DIST_SRC")

EXCLUDED_MODULE_FILES = {
    "start_here.py",
    "test_indicators.py",
    "test_all_indicators.py",
    "testing.py",
}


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


def get_packages_and_dir():
    if NUITKA_DIST_SRC:
        print(f"Using Nuitka compiled directory: {NUITKA_DIST_SRC}")
        return find_packages(
            where=NUITKA_DIST_SRC,
            exclude=("tests", "tests.*"),
        ), {"": NUITKA_DIST_SRC}
    return find_packages(exclude=("tests", "tests.*")), {"": "."}


def get_extension_modules():
    extensions = []
    for py_file in PACKAGE_DIR.rglob("*.py"):
        if py_file.name in {"__init__.py", "__version__.py"}:
            continue
        if py_file.name in EXCLUDED_MODULE_FILES:
            continue
        relative_path = py_file.relative_to(ROOT_DIR)
        module_name = str(relative_path.with_suffix("")).replace(os.sep, ".")
        extensions.append(
            Extension(
                module_name,
                [str(relative_path)],
                extra_compile_args=["-O3"],
            )
        )
    return extensions


class build_py_exclude_source(build_py):
    def find_package_modules(self, package, package_dir):
        modules = super().find_package_modules(package, package_dir)
        return [
            (pkg, mod, file)
            for (pkg, mod, file) in modules
            if mod in ("__init__", "__version__")
            or not any(ext.name == f"{pkg}.{mod}" for ext in self.distribution.ext_modules or [])
        ]


packages, package_dir = get_packages_and_dir()
ext_modules = []
cmdclass = {}

if BUILD_COMPILED:
    try:
        from Cython.Build import cythonize
    except ImportError as exc:
        raise RuntimeError(
            "Compiled build requested but Cython is not installed. "
            "Install build deps and rerun with BAMBOO_TA_BUILD_COMPILED=1."
        ) from exc

    compiler_directives = {
        "language_level": "3",
        "embedsignature": True,
        "boundscheck": False,
        "wraparound": False,
        "cdivision": True,
        "initializedcheck": False,
        "binding": True,
        "always_allow_keywords": True,
    }
    extensions = get_extension_modules()
    print(f"Compiled build mode enabled. Cythonizing {len(extensions)} modules.")
    ext_modules = cythonize(
        extensions,
        compiler_directives=compiler_directives,
        build_dir="build_cython",
    )
    cmdclass = {"build_py": build_py_exclude_source}
else:
    print("Pure Python build mode enabled (no Cython extensions).")

VERSION = read_version()
DESCRIPTION = "TA library for Pandas"
LONG_DESCRIPTION = (ROOT_DIR / "README.md").read_text(encoding="utf-8")

setup(
    name="bamboo-ta",
    version=VERSION,
    author="DutchCryptoDad (DCD)",
    url="https://www.patreon.com/c/dutchalgotrading",
    description=DESCRIPTION,
    long_description=LONG_DESCRIPTION,
    long_description_content_type="text/markdown",
    packages=packages,
    package_dir=package_dir,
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
    ext_modules=ext_modules,
    cmdclass=cmdclass,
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
            "Cython",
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
