from setuptools import find_packages, setup


setup(
    name="sili-flow-music-ocr",
    version="0.1.0",
    description="SiliconFlow image recognition and audio transcription utilities.",
    packages=find_packages(exclude=("tests", "tests.*")),
    package_data={"siliconflow_ocr": ["assets/*.png"]},
    python_requires=">=3.10",
    install_requires=[
        "Pillow",
        "PyQt5",
    ],
    entry_points={
        "console_scripts": [
            "ocr=siliconflow_ocr.cli:main",
            "ocr-gui=siliconflow_ocr.ocr_gui:main",
        ],
    },
)
