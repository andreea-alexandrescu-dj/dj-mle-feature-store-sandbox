from setuptools import find_packages, setup


setup(
    name="snow-uploader",
    version="1.0.0",
    description="Reusable Snowflake YAML uploader for CI and local use",
    packages=find_packages(),
    install_requires=["snowflake-connector-python", "cryptography"],
    entry_points={
        "console_scripts": [
            "upload-yaml=snow_uploader.cli:main",
        ]
    },
)
