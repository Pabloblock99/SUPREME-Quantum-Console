#!/usr/bin/env python3
"""
FreedomCoin Package Setup
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="freedomcoin",
    version="1.0.0",
    author="FreedomCoin Team",
    author_email="team@freedomcoin.dev",
    description="Financial Freedom in 24 Hours - A high-performance cryptocurrency",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/freedomcoin/freedomcoin",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business :: Financial",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: System :: Networking",
    ],
    python_requires=">=3.9",
    install_requires=[
        "cryptography>=41.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "black>=23.0.0",
            "pylint>=3.0.0",
            "bandit>=1.7.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "freedomcoin=freedomcoin.cli:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)