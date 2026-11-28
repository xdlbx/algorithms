cmake_minimum_required(VERSION 3.16)
project(mean_width_pair_sort LANGUAGES CXX)

add_library(mean_width_pair_sort INTERFACE)
add_library(algorithms::mean_width_pair_sort ALIAS mean_width_pair_sort)
target_compile_features(mean_width_pair_sort INTERFACE cxx_std_20)
target_include_directories(mean_width_pair_sort INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(mean_width_pair_sort_test test.cpp)
  target_link_libraries(mean_width_pair_sort_test PRIVATE algorithms::mean_width_pair_sort)
  add_test(NAME mean_width_pair_sort.differential COMMAND mean_width_pair_sort_test)
endif()
