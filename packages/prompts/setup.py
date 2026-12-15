"""Setup file for sonasetu_prompts package."""
from setuptools import setup, find_packages

setup(
    name="sonasetu_prompts",
    version="2026.12.13.1",
    description="SonaSetu prompts and message templates",
    author="SonaSetu Team",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        "sonasetu_prompts": [
            "agents/*.md",
            "messages/*.yaml",
        ],
    },
    python_requires=">=3.11",
    install_requires=[
        "PyYAML>=6.0",
    ],
)
