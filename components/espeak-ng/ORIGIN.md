<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Origin of the engine

This component packages **eSpeak NG** as an ESP-IDF component. The engine is not ours.

| | |
|---|---|
| Upstream | https://github.com/espeak-ng/espeak-ng |
| Version | **1.52.0** |
| Tarball | `https://github.com/espeak-ng/espeak-ng/archive/refs/tags/1.52.0.tar.gz` |
| SHA-256 | `bb4338102ff3b49a81423da8a1a158b420124b055b60fa76cfb4b18677130a23` |
| Licence | GPL-3.0-or-later, with the parts under `upstream/COPYING.APACHE`, `COPYING.BSD2`, `COPYING.UCD` |

The sources under `upstream/` are the tarball's, **unmodified** (the regeneration script, run again, leaves no
`git diff`). Where the engine needed help on the ESP32 the component works around it outside the sources, never by editing the
upstream: the upstream's own `src/include/compat` on the include path (see below) and `linker.lf`, which only moves
the engine's `.bss` to PSRAM.

The version of this component follows its own SemVer, starting at 0.1.0 (see `idf_component.yml`); the upstream
version above is the one it packages.

## Upstream contribution

The ESP32 libc knows no letter beyond ASCII, so the engine spells accented text letter by letter
(upstream issue espeak-ng#1611). The component puts the upstream's own `src/include/compat` on the engine's include path, exactly as the upstream's
CMake build does; its `wctype.h` maps the `isw*` calls to the upstream's `ucd-tools` at compile time (checked on the
board: PCM equal to the upstream's on the whole verification corpus). So there is no defect to fix upstream: the useful
contribution is documentation for anyone building the sources outside CMake, and a one-line typo fix in that shim
(`udc_toupper`). A comment with the first was posted on 2026-11-27: https://github.com/espeak-ng/espeak-ng/issues/1611#issuecomment-7216838717 . The typo fix is no longer needed: the upstream `master` (commit `690ee601`, 2026-04-23) removed the `tolower`/`toupper` defines from the shim, so the typo exists only in the 1.52.0 tag. No PR was opened.
