cmake_minimum_required(VERSION 3.16)
project(any_spacing_pair_sort LANGUAGES CXX)

add_library(any_spacing_pair_sort INTERFACE)
add_library(algorithms::any_spacing_pair_sort ALIAS any_spacing_pair_sort)
target_compile_features(any_spacing_pair_sort INTERFACE cxx_std_20)
target_include_directories(any_spacing_pair_sort INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(any_spacing_pair_sort_test test.cpp)
  target_link_libraries(any_spacing_pair_sort_test PRIVATE algorithms::any_spacing_pair_sort)
  add_test(NAME any_spacing_pair_sort.differential COMMAND any_spacing_pair_sort_test)
endif()
