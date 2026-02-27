"""AEMON - Advanced Engine for Mathematical Object Networks

Setup configuration for Python packaging.
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

# Read requirements
requirements_file = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_file.exists():
    with open(requirements_file, 'r', encoding='utf-8') as f:
        requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]

setup(
    name="aemon",
    version="2.0.1-alpha.1",
    author="Michael Maloney",
    author_email="michael@aemon.dev",
    description="Advanced Engine for Mathematical Object Networks - Autonomous 3D animation pipeline",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/aemon",
    project_urls={
        "Bug Tracker": "https://github.com/yourusername/aemon/issues",
        "Documentation": "https://github.com/yourusername/aemon/blob/main/README.md",
        "Source Code": "https://github.com/yourusername/aemon",
    },
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Topic :: Multimedia :: Graphics :: 3D Rendering",
        "Topic :: Scientific/Engineering :: Visualization",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
        "Environment :: Console",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.10.0",
            "flake8>=5.0.0",
            "black>=22.0.0",
            "mypy>=0.990",
            "isort>=5.11.0",
        ],
        "docs": [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "aemon=aemon.main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "aemon": [
            "assets/**/*",
            "*.json",
        ],
    },
    zip_safe=False,
    keywords=[
        "blender",
        "3d animation",
        "procedural generation",
        "visualization",
        "mathematics",
        "automation",
        "pipeline",
        "rendering",
    ],
)

