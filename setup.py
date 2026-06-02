"""
DesignTaste-Engine - AI-driven code design taste detection and optimization engine.

Zero external dependencies - uses only Python standard library.
"""

from setuptools import setup, find_packages

# Read version from package
about = {}
with open("design_taste/__init__.py", "r", encoding="utf-8") as f:
    exec(f.read(), about)

setup(
    name="design-taste-engine",
    version=about["__version__"],
    description=about["__description__"],
    long_description=open("README.md", "r", encoding="utf-8").read()
    if os.path.exists("README.md")
    else about["__description__"],
    long_description_content_type="text/markdown",
    author=about["__author__"],
    license="MIT",
    python_requires=">=3.7",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "design-taste=design_taste.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Quality Assurance",
        "Topic :: Utilities",
        "Typing :: Typed",
    ],
)

import os  # noqa: E402 - needed for README check above
