cmake_minimum_required(VERSION 3.16)
project(cpp_smoke_demo LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

enable_testing()

add_library(smoke_base src/index.cpp)
target_include_directories(smoke_base PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
target_compile_options(smoke_base PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_executable(smoke_test tests/smoke_test.cpp)
target_link_libraries(smoke_test PRIVATE smoke_base)
add_test(NAME smoke_test COMMAND smoke_test)

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/src/mod_a/text.cpp" AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/tests/mod_a_test.cpp")
  add_library(mod_a src/mod_a/text.cpp)
  target_include_directories(mod_a PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
  target_compile_options(mod_a PRIVATE -Wall -Wextra -Wpedantic -Werror)

  add_executable(mod_a_test tests/mod_a_test.cpp)
  target_link_libraries(mod_a_test PRIVATE mod_a)
  add_test(NAME mod_a_test COMMAND mod_a_test)
endif()

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/src/mod_b/math.cpp" AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/tests/mod_b_test.cpp")
  add_library(mod_b src/mod_b/math.cpp)
  target_include_directories(mod_b PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/src)
  target_compile_options(mod_b PRIVATE -Wall -Wextra -Wpedantic -Werror)

  add_executable(mod_b_test tests/mod_b_test.cpp)
  target_link_libraries(mod_b_test PRIVATE mod_b)
  add_test(NAME mod_b_test COMMAND mod_b_test)
endif()
