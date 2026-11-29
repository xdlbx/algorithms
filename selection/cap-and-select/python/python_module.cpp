#define PY_SSIZE_T_CLEAN
#include <Python.h>

// The Python wrapper uses explicit ctypes signatures for the same C ABI as the benchmark.
static PyModuleDef module = {
    PyModuleDef_HEAD_INIT,
    "_cap_and_select_native",
    "Native Cap and Select library.",
    -1,
    nullptr,
    nullptr,
    nullptr,
    nullptr,
    nullptr,
};

PyMODINIT_FUNC PyInit__cap_and_select_native() {
    return PyModule_Create(&module);
}
