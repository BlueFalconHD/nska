#!/usr/bin/env python3
"""Setup script for NSKeyedArchiver Decoder (nska)."""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

# Read requirements
requirements = []
requirements_file = this_directory / "requirements.txt"
if requirements_file.exists():
    requirements = requirements_file.read_text().strip().split('\n')

setup(
    name="nska",
    version="1.0.0",
    description="A modern Python tool for decoding NSKeyedArchiver plist files with beautiful colored output",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Developer",
    author_email="developer@example.com",
    url="https://github.com/example/nska",
    packages=find_packages(),
    py_modules=["main", "nskeyedunarchiver", "coredata_visualizer", "coredata_dumper"],
    python_requires=">=3.7",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "nska=main:main",
            "coredata-viz=coredata_visualizer:main",
            "coredata-dump=coredata_dumper:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: System :: Archiving",
        "Topic :: Utilities",
    ],
    keywords="plist nskeyed archiver decoder macos ios",
    project_urls={
        "Bug Reports": "https://github.com/example/nska/issues",
        "Source": "https://github.com/example/nska",
    },
)
