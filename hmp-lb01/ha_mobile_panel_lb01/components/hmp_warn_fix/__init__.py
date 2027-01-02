"""Silence upstream -Wmaybe-uninitialized warnings from esphome__micro-opus.

ESPHome's bundled ``esphome__micro-opus`` component (Opus SILK
``opus-staged/silk/NLSF2A.c``) emits ``-Wmaybe-uninitialized`` for
``cos_LSF_QA`` under ESP-IDF 5.5.6 / GCC optimization: the array is fully
populated via the ``ordering16`` / ``ordering10`` permutation table before
``silk_NLSF2A_find_poly`` reads it, but GCC cannot prove the permuted indices
cover every element after inlining.

``add_src_cmake`` emits the snippet into the generated ``src/CMakeLists.txt``
right after ``idf_component_register``. ``cmake_language(DEFER ...)`` waits
until all IDF component targets exist, then appends
``-Wno-maybe-uninitialized`` to ``__idf_esphome__micro-opus`` only -- never
globally, so genuine ``-Wuninitialized`` diagnostics in our own code remain
enabled.
"""

import esphome.config_validation as cv
from esphome.components.esp32 import add_src_cmake

CONFIG_SCHEMA = cv.Schema({})


async def to_code(config):
    add_src_cmake(
        """
# hmp_warn_fix: silence GCC false-positive -Wmaybe-uninitialized in upstream
# esphome__micro-opus (silk/NLSF2A.c cos_LSF_QA), scoped to that IDF target.
function(_hmp_silence_micro_opus_maybe_uninit)
  if(TARGET __idf_esphome__micro-opus)
    target_compile_options(__idf_esphome__micro-opus PRIVATE -Wno-maybe-uninitialized)
  endif()
endfunction()
if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.19)
  cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL _hmp_silence_micro_opus_maybe_uninit)
else()
  _hmp_silence_micro_opus_maybe_uninit()
endif()
"""
    )
