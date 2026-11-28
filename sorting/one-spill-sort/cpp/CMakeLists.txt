cmake_minimum_required(VERSION 3.16)
project(one_spill_sort LANGUAGES CXX)

add_library(one_spill_sort INTERFACE)
add_library(algorithms::one_spill_sort ALIAS one_spill_sort)
target_compile_features(one_spill_sort INTERFACE cxx_std_20)
target_include_directories(one_spill_sort INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(one_spill_sort_test test.cpp)
  target_link_libraries(one_spill_sort_test PRIVATE algorithms::one_spill_sort)
  add_test(NAME one_spill_sort.differential COMMAND one_spill_sort_test)
endif()
