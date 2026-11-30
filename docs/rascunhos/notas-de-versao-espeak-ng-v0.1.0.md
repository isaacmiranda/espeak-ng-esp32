<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Release notes: espeak-ng v0.1.0 (draft, not published)

**State:** draft by the assistant for the responsible person to review. Nothing here has been published. The tag is
`espeak-ng-v0.1.0` (FR-REL-01); the version is the manifest's (`idf_component.yml`, FR-REL-02). Every number below is in
the repository (`testing/test-plan.yaml`, the README's capacity table); re-check them against the commit that is tagged.

## What it is

eSpeak NG **1.52.0** as a native ESP-IDF component, for ESP32 chips with PSRAM. The engine's sources are the upstream's,
unmodified. The speech data of every language ships in the package; the languages in your image are chosen at build
time.

## What has been verified

- On the reference board (Waveshare ESP32-S3-RLCD-4.2) the component runs, and its PCM is bit-identical to the
  upstream eSpeak NG on the host for the verification corpus (100 of 100 items, same script, same order).
- Builds for esp32, esp32s2, esp32s3 and esp32p4 with ESP-IDF 5.5.5 (and `hello` with 6.1.1). **Only the ESP32-S3 has
  been run on hardware.**
- Asynchronous layer with a queue and cancellation, volume, errors, data in its own flash partition with a checksummed
  header, and a capacity report at build time.
- Memory with `pt-br` and `en`: data image 904,477 B; PSRAM peak 827,224 B; about 341 KB of internal RAM left after boot.

## What has not been verified

- **Intelligibility.** No listening study has been done. An automatic speech-recognition estimate exists as a report of
  the release job; it is "an estimate by automatic recognition, not a measure of intelligibility with listeners".
- Chips other than the ESP32-S3 on hardware; coexistence with Wi-Fi, BLE and a display as a published measurement.

## Requirements and limits

- PSRAM is required. `espk_synth()` needs at least 48 KB of stack; from `app_main()` use `espk_say()`.
- One synthesiser per process. The engine keeps state between utterances: the PCM of a text depends on what was
  spoken before (the upstream's behaviour).
- The component hands out PCM by callback; playing it (I2S, codec) is yours.
- **Known issue:** `espk_deinit()` followed by `espk_init()` loses about 1.35 KB of internal heap per cycle (a leak in the
  upstream engine, FR-SYN-11). It does not appear if you never call `espk_deinit()`.

## Origin and licence

GPL-3.0-or-later. Origin of the engine and what the component adds: `ORIGIN.md`. The accented-letter fix is the
upstream's own `src/include/compat` on the include path of the engine's units only.
