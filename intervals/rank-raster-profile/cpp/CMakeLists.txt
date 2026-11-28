cmake_minimum_required(VERSION 3.16)
project(rank_raster_profile VERSION 0.1.0 LANGUAGES CXX)

add_library(rank_raster_profile INTERFACE)
add_library(algorithms::rank_raster_profile ALIAS rank_raster_profile)
target_compile_features(rank_raster_profile INTERFACE cxx_std_20)
target_include_directories(rank_raster_profile INTERFACE "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}>")

include(CTest)
if(BUILD_TESTING)
  add_executable(rank_raster_profile_test test.cpp)
  target_link_libraries(rank_raster_profile_test PRIVATE algorithms::rank_raster_profile)
  add_test(NAME rank_raster_profile.differential COMMAND rank_raster_profile_test)
endif()
