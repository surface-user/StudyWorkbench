cmake_minimum_required(VERSION 3.14)
project(runner LANGUAGES CXX)

# Define the application target. To change its name, change BINARY_NAME in the
# top-level CMakeLists.txt, not the value here, or `flutter run` will no longer
# work.
#
# Any new source files that you add to the application should be added here.
add_executable(${BINARY_NAME} WIN32
  "flutter_window.cpp"
  "resource_drop_target.cpp"
  "main.cpp"
  "utils.cpp"
  "win32_window.cpp"
  "${FLUTTER_MANAGED_DIR}/generated_plugin_registrant.cc"
  "Runner.rc"
  "runner.exe.manifest"
)

# Apply the standard set of build settings. This can be removed for applications
# that need different build settings.
apply_standard_settings(${BINARY_NAME})
target_compile_options(${BINARY_NAME} PRIVATE /utf-8)

# Add preprocessor definitions for the build version.
set(RELEASE_PUBSPEC "${CMAKE_CURRENT_SOURCE_DIR}/../../../../pubspec.yaml")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${RELEASE_PUBSPEC}")
file(STRINGS "${RELEASE_PUBSPEC}" RELEASE_VERSION_LINE REGEX "^version:")
if(NOT RELEASE_VERSION_LINE MATCHES "^version: +([1-9][0-9]*|0)[.]([1-9][0-9]*|0)[.]([1-9][0-9]*|0)[+]([1-9][0-9]*) *$")
  message(FATAL_ERROR "Set exactly one version: MAJOR.MINOR.PATCH+BUILD in the root pubspec.yaml")
endif()
set(FLUTTER_VERSION_MAJOR "${CMAKE_MATCH_1}")
set(FLUTTER_VERSION_MINOR "${CMAKE_MATCH_2}")
set(FLUTTER_VERSION_PATCH "${CMAKE_MATCH_3}")
set(FLUTTER_VERSION_BUILD "${CMAKE_MATCH_4}")
set(FLUTTER_VERSION "${FLUTTER_VERSION_MAJOR}.${FLUTTER_VERSION_MINOR}.${FLUTTER_VERSION_PATCH}+${FLUTTER_VERSION_BUILD}")
foreach(VERSION_PART IN ITEMS FLUTTER_VERSION_MAJOR FLUTTER_VERSION_MINOR FLUTTER_VERSION_PATCH FLUTTER_VERSION_BUILD)
  if(${VERSION_PART} GREATER 65535)
    message(FATAL_ERROR "Windows executable version fields must fit in 16 bits")
  endif()
endforeach()
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION=\"${FLUTTER_VERSION}\"")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_MAJOR=${FLUTTER_VERSION_MAJOR}")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_MINOR=${FLUTTER_VERSION_MINOR}")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_PATCH=${FLUTTER_VERSION_PATCH}")
target_compile_definitions(${BINARY_NAME} PRIVATE "FLUTTER_VERSION_BUILD=${FLUTTER_VERSION_BUILD}")

# Disable Windows macros that collide with C++ standard library functions.
target_compile_definitions(${BINARY_NAME} PRIVATE "NOMINMAX")

# Add dependency libraries and include directories. Add any application-specific
# dependencies here.
target_link_libraries(${BINARY_NAME} PRIVATE flutter flutter_wrapper_app)
target_link_libraries(${BINARY_NAME} PRIVATE "dwmapi.lib")
target_link_libraries(${BINARY_NAME} PRIVATE "shell32.lib" "ole32.lib" "uuid.lib" "advapi32.lib")
target_include_directories(${BINARY_NAME} PRIVATE "${CMAKE_SOURCE_DIR}")

# Run the Flutter tool portions of the build. This must not be removed.
add_dependencies(${BINARY_NAME} flutter_assemble)

# Explicit native boundary check; excluded from normal application builds and packaging.
add_executable(resource_drop_check EXCLUDE_FROM_ALL
  "../../../../tools/check_resource_drop.cpp" "resource_drop_target.cpp" "utils.cpp")
apply_standard_settings(resource_drop_check)
target_compile_options(resource_drop_check PRIVATE /utf-8)
target_compile_definitions(resource_drop_check PRIVATE NOMINMAX)
target_link_libraries(resource_drop_check PRIVATE flutter flutter_wrapper_app shell32.lib ole32.lib uuid.lib)
