<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# espeak-ng (ESP-IDF component)

eSpeak NG **1.52.0** as a native ESP-IDF component: text to speech for ESP32 chips **with PSRAM**
(ESP32, ESP32-S2, ESP32-S3, ESP32-P4; ESP-IDF 5.5 or later, built with 5.5.5 and 6.1.1). The engine's sources are the upstream's, unmodified.

> **Not released yet.** No tagged version exists, and nothing here is a statement about intelligibility: that needs a
> listening study with people. Project, specification and tests: <https://github.com/isaacmiranda/espeak-ng-esp32>.

## What you get

- `espk_init()`, then `espk_say()` (asynchronous, with `espk_cancel()`) or `espk_synth()` (on your own stack).
  PCM is 16-bit signed mono, delivered by callback; playing it (I2S, codec) is yours. See `include/espk.h`.
- Voice and dictionary data in their own flash partition (label `CONFIG_ESPK_PARTITION_LABEL`, default `espeak`),
  with a checksummed header, read through a small read-only VFS. The languages in the image are picked at build
  time (`CONFIG_ESPK_LANGUAGES`), and a capacity report checks the image size, the partition and the PSRAM budget.
- The engine's `.bss` in PSRAM by default (`CONFIG_ESPK_BSS_IN_PSRAM`), so internal RAM stays free.

## Using it

Add the component, give the data to the build, and add a data partition. A working project is
[`examples/hello`](https://github.com/isaacmiranda/espeak-ng-esp32/tree/main/examples/hello): it synthesises one
sentence and logs a hash of the PCM without playing it.

- The build needs the compiled upstream data. The published package ships it (`espeak-ng-data/` next to this file) and
  uses it when nothing else is said, so a project that fetched the component needs no setup. Otherwise:
  `ESPK_DATA_DIR=<espeak-ng-data>` (the component builds the image and checks its capacity; it wins over the
  shipped data) **or** `ESPK_IMAGE=<ready image>`.
- Step by step, for short pt-BR alerts: the
  [user manual](https://github.com/isaacmiranda/espeak-ng-esp32/blob/main/docs/UserDocumentation/User-Manual.md).
- `espk_synth()` needs at least **48 KB** of stack. From `app_main` use `espk_say()`, which runs on the component's
  own task (`CONFIG_ESPK_TASK_STACK`).
- One synthesiser per process: the upstream engine keeps global state.

## Accented letters (`CONFIG_ESPK_UCD_WRAP`)

The ESP32 libc knows no letter beyond ASCII, so without help accented text is spelled out letter by letter (upstream
issue espeak-ng#1611). With the option on (the default), the upstream's own `src/include/compat` is put first on the
include path **of the engine's compilation units only**: its `wctype.h` maps the `isw*` calls to `ucd-tools`. The
rest of your application keeps the libc it had. The option's name is historical (an earlier version redirected the
calls at link time). Turn it off for the upstream's behaviour on the ESP32 libc as it is.

## Licence and origin

GPL-3.0-or-later, as eSpeak NG. Where each file comes from is in [`ORIGIN.md`](ORIGIN.md).
