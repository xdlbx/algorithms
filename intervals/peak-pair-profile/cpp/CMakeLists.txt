cmake_minimum_required(VERSION 3.16)
project(peak_pair_profile VERSION 0.1.0 LANGUAGES CXX)

add_library(peak_pair_profile INTERFACE)
add_library(algorithms::peak_pair_profile ALIAS peak_pair_profile)
target_compile_features(peak_pair_profile INTERFACE cxx_std_20)
target_include_directories(peak_pair_profile INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(peak_pair_profile_test test.cpp)
  target_link_libraries(peak_pair_profile_test PRIVATE algorithms::peak_pair_profile)
  add_test(NAME peak_pair_profile.differential COMMAND peak_pair_profile_test)
endif()
