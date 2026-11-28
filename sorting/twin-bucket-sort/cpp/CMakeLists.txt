cmake_minimum_required(VERSION 3.16)
project(twin_bucket_sort LANGUAGES CXX)

add_library(twin_bucket_sort INTERFACE)
add_library(algorithms::twin_bucket_sort ALIAS twin_bucket_sort)
target_compile_features(twin_bucket_sort INTERFACE cxx_std_20)
target_include_directories(twin_bucket_sort INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(twin_bucket_sort_test test.cpp)
  target_link_libraries(twin_bucket_sort_test PRIVATE algorithms::twin_bucket_sort)
  add_test(NAME twin_bucket_sort.differential COMMAND twin_bucket_sort_test)
endif()
