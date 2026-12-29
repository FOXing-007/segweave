# Changelog

All notable changes to Segweave are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-30

### Added

- `probe` command for segment metadata as JSON.
- `last-frame` and `first-frame` extraction for continuation workflows.
- `concat` hard-cut joining with resolution, fps, and audio normalization.
- `stitch` joining with short video/audio crossfades.
- `seams` contact sheets around known join timestamps.
- `scenes` scene-change timestamp listing via FFmpeg scene scores.
- `deliver` phone-friendly H.264/AAC encoding without default downscaling.
- Synthetic-media test suite covering mismatched segment specs and missing audio.
