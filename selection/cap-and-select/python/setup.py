"""Build the same native kernel used by the research benchmark."""

from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext


class BuildNative(build_ext):
    def build_extensions(self):
        flags = (["/O2", "/std:c++17"] if self.compiler.compiler_type == "msvc"
                 else ["-O3", "-std=c++17"])
        for extension in self.extensions:
            extension.extra_compile_args = flags
        super().build_extensions()


setup(
    cmdclass={"build_ext": BuildNative},
    ext_modules=[
        Extension(
            "_cap_and_select_native",
            sources=["native.cpp", "python_module.cpp"],
            language="c++",
            export_symbols=["quantile_striped", "quantile_scalar", "quantile_nth", "quantile_radix"],
        ),
    ],
)
