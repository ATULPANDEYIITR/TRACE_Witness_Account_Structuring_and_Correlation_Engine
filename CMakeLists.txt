cmake_minimum_required(VERSION 3.20)

project(TRACE_Witness_Account_Structuring_and_Correlation_Engine VERSION 1.2.0 LANGUAGES CXX)

add_executable(trace_cpp main.cpp)
target_compile_features(trace_cpp PRIVATE cxx_std_17)
set_target_properties(trace_cpp PROPERTIES CXX_EXTENSIONS OFF)

if(MSVC)
    target_compile_options(trace_cpp PRIVATE /W4 /WX)
else()
    target_compile_options(trace_cpp PRIVATE -Wall -Wextra -Wpedantic -Werror)
endif()

include(CTest)
if(BUILD_TESTING)
    add_test(NAME trace_cpp_version COMMAND trace_cpp --version)
endif()
