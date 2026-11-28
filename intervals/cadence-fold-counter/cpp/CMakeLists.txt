cmake_minimum_required(VERSION 3.16)
project(cadence_fold_counter VERSION 0.1.0 LANGUAGES CXX)

add_library(cadence_fold_counter INTERFACE)
add_library(algorithms::cadence_fold_counter ALIAS cadence_fold_counter)
target_compile_features(cadence_fold_counter INTERFACE cxx_std_20)
target_include_directories(cadence_fold_counter INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(cadence_fold_counter_test test.cpp)
  target_link_libraries(cadence_fold_counter_test PRIVATE algorithms::cadence_fold_counter)
  add_test(NAME cadence_fold_counter.differential COMMAND cadence_fold_counter_test)
endif()
