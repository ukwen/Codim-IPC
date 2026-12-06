find_package(Git REQUIRED)
include(DownloadProject)
include(ExternalProject)

find_package(CUDA QUIET)
if(CUDA_FOUND)
  set(CUDA_NVCC_FLAGS ${CUDA_NVCC_FLAGS};${GENCODE};-lineinfo;--expt-extended-lambda;--expt-relaxed-constexpr;--default-stream per-thread PARENT_SCOPE)
  set(CUDA_SEPARABLE_COMPILATION ON PARENT_SCOPE)
endif()

# Pin header-only dependencies to tested revisions; never follow moving HEADs.
download_project(
  PROJ amgcl
  GIT_REPOSITORY https://github.com/ddemidov/amgcl.git
  GIT_TAG 2744c382d6ca586d0c6bda3fa57f9031d254489a
  UPDATE_DISCONNECTED 1
)
add_library(amgcl INTERFACE)
target_include_directories(amgcl SYSTEM INTERFACE ${amgcl_SOURCE_DIR})

find_package(OpenMP REQUIRED COMPONENTS CXX)
target_link_libraries(amgcl INTERFACE OpenMP::OpenMP_CXX)

if(ENABLE_AMGCL_CUDA)
  download_project(
    PROJ VexCL
    GIT_REPOSITORY https://github.com/ddemidov/vexcl
    UPDATE_DISCONNECTED 1
  )
  add_subdirectory(${VexCL_SOURCE_DIR} ${VexCL_BINARY_DIR})
endif()

download_project(
  PROJ Kokkos
  GIT_REPOSITORY https://github.com/kokkos/kokkos.git
  GIT_TAG 3.1.01
  UPDATE_DISCONNECTED 1
)
set(Kokkos_ENABLE_SERIAL On CACHE INTERNAL "")
set(Kokkos_ENABLE_OPENMP On CACHE INTERNAL "")
add_subdirectory(${Kokkos_SOURCE_DIR} ${Kokkos_BINARY_DIR})

set(Kokkos_DEVICES SERIAL OPENMP)

download_project(
  PROJ Cabana
  GIT_REPOSITORY https://github.com/Liby99/Cabana
  GIT_TAG c33c8a00b42560129e9953eac0d0f4109624c90d
  UPDATE_DISCONNECTED 1
)
add_subdirectory(${Cabana_SOURCE_DIR} ${Cabana_BINARY_DIR})

download_project(
  PROJ Kokkos_kernels
  GIT_REPOSITORY https://github.com/kokkos/kokkos-kernels
  GIT_TAG 3.1.01
  UPDATE_DISCONNECTED 1
)
add_subdirectory(${Kokkos_kernels_SOURCE_DIR} ${Kokkos_kernels_BINARY_DIR})
set(CUDA_FOUND ${CUDA_FOUND} PARENT_SCOPE)
