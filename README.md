# Codimensional Incremental Potential Contact (C-IPC)

Source implementation for Minchen Li, Danny M. Kaufman and Chenfanfu Jiang, [Codimensional Incremental Potential Contact](https://ipc-sim.github.io/C-IPC/), ACM Transactions on Graphics (SIGGRAPH 2021).

## Build prerequisites

CMake 3.21+, a C++17 compiler, Python 3.10 development headers, pybind11 2.10.4, Eigen 3, Boost headers, FreeGLUT and OpenMP are required. AMGCL, Kokkos 3.1.01, Cabana and Kokkos-kernels are fetched at pinned revisions by CMake.

The portable default is the EIGEN linear solver. CHOLMOD is optional and has separate SuiteSparse/MKL dependency and licensing considerations. GPL-2+ CHOLMOD supernodal modules are disabled by default; enable them only when the distribution is intentionally GPL-compatible.

## Linux / macOS

Install the system development dependencies for Eigen, Boost, FreeGLUT, OpenMP, Python 3.10 and CMake. Then run:

    python3 -m pip install pybind11==2.10.4
    python3 build.py --solver EIGEN --config Release --parallel 2

## Windows x64 (Visual Studio 2022)

Install Visual Studio 2022 with the Desktop development with C++ workload, CMake, Git and Python 3.10 x64. The repository includes a pinned vcpkg manifest for Eigen, Boost and FreeGLUT:

    git clone https://github.com/microsoft/vcpkg.git $env:VCPKG_ROOT
    git -C $env:VCPKG_ROOT checkout b2cb0da531c2f1f740045bfe7c4dac59f0b2b69c
    & "$env:VCPKG_ROOT\bootstrap-vcpkg.bat" -disableMetrics
    & "$env:VCPKG_ROOT\vcpkg.exe" install --triplet x64-windows
    python -m pip install pybind11==2.10.4
    python build.py --solver EIGEN --generator "Visual Studio 17 2022" --architecture x64 --toolchain-file "$env:VCPKG_ROOT\scripts\buildsystems\vcpkg.cmake"

The Windows CI workflow builds the actual Python 3.10 .pyd, imports JGSL and Drivers, runs the moving-boundary smoke test and executes an upstream garment example. The artifact is a development runtime, not a production acceptance claim.

## Run paper examples

    cd Projects/FEMShell
    python batch.py

## Solver and licensing notes

The C-IPC source repository is Apache-2.0. The EIGEN build avoids SuiteSparse/CHOLMOD. A CHOLMOD build must retain its applicable SuiteSparse, BLAS/LAPACK, MKL and other third-party notices. The default SuiteSparse supernodal module is GPL-2+; do not distribute a binary containing it in a non-GPL product. See the GarmentFit Studio dependency audit before packaging any native runtime.
