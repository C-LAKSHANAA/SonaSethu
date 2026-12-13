"""Setup configuration for finegold package."""

from setuptools import setup, find_packages

setup(
    name="finegold",
    version="1.0.0",
    description="Pure Python integer gold accounting library for job-work settlements",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="Person A (Ledger & Integrity Lead)",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[],  # No dependencies; pure Python
    extras_require={
        "dev": ["pytest>=7.0"],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: Other/Proprietary License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
