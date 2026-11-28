cmake_minimum_required(VERSION 3.16)
project(exact_slot_sort LANGUAGES CXX)

add_library(exact_slot_sort INTERFACE)
add_library(algorithms::exact_slot_sort ALIAS exact_slot_sort)
target_compile_features(exact_slot_sort INTERFACE cxx_std_20)
target_include_directories(exact_slot_sort INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(exact_slot_sort_test test.cpp)
  target_link_libraries(exact_slot_sort_test PRIVATE algorithms::exact_slot_sort)
  add_test(NAME exact_slot_sort.differential COMMAND exact_slot_sort_test)
endif()
