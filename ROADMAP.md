# Segweave Roadmap

Segweave's promise is narrow and durable: **local, model-agnostic assembly of
short AI-generated segments into one clear deliverable.** Every release should
make that workflow more reliable for real creators, not turn Segweave into a
general video editor or another model front-end.

## Release plan

### v0.1 — Core chain (current)

- Probe segment metadata.
- Extract first/last hand-off frames.
- Hard-cut `concat` and crossfade `stitch` with spec normalization.
- Seam contact sheets and scene-change listing.
- Clear delivery encoding.
- Synthetic-media tests and CI.

### v0.2 — Seam quality

- Duplicate hand-off frame detection and optional one-frame trim at joins.
- Freeze-frame detection at segment starts/ends.
- `seams` JSON report with per-seam frame-difference scores.
- Batch `last-frame` extraction for a whole segment folder.
- Better errors for variable-frame-rate and HDR inputs, with documented handling.

### v0.3 — Creator workflow

- Project manifest (`segweave.toml` / JSON) describing segment order, intended
  seam times, and delivery settings, so a chain can be rebuilt reproducibly.
- `plan` command that validates a manifest before rendering anything.
- Loudness normalization option for delivery audio.
- Subtitle burn-in / sidecar muxing for finished pieces.
- Presets for common delivery targets (vertical short, 16:9, square) that never
  silently downscale below the chosen target.

### v0.4 — Ecosystem

- PyPI release with trusted publishing.
- Homebrew formula and Windows install documentation.
- Optional, separately installed helpers for still-frame repair/upscale and
  short-section frame interpolation (external tools, never bundled binaries).
- Example recipes for Veo, Kling, Runway, Seedance, and local-model outputs,
  contributed and verified by users of those tools.

### v1.0 — Stable contract

- Frozen CLI surface with documented exit codes and JSON schemas.
- Cross-platform CI (Linux, macOS, Windows) across supported Python versions.
- Reproducible manifest builds covered by golden tests.
- Documentation site with a full last-frame-continuation tutorial.
- Clear deprecation policy for any future CLI changes.

## Maintenance rhythm

- **Issues:** first response within about a week; label bugs, questions, and
  enhancement requests so contributors can find approachable work.
- **Pull requests:** review for scope, tests, and the design principles in
  CONTRIBUTING.md; merge small, well-tested changes promptly.
- **Releases:** ship when a coherent set of fixes/features is ready — roughly
  monthly while the project is young — always with CHANGELOG entries and
  GitHub release notes.
- **Compatibility:** test against current FFmpeg releases; note any FFmpeg
  version-specific behavior in the README instead of silently depending on it.
- **Documentation:** every user-facing change updates README (English and
  Chinese) in the same pull request.

## Growing real usage — honestly

Segweave should earn its users by solving a real, recurring creator problem.
Planned, legitimate growth work:

- Publish genuinely useful workflow write-ups (last-frame chaining, seam
  inspection, delivery encoding) that stand on their own even for non-users.
- Share releases in creator/developer communities where self-promotion is
  allowed, and answer questions there.
- Make the first-run experience excellent: one install command, one example,
  readable errors.
- Invite recipe contributions from users of different generators, with credit.

Explicitly **not** planned: buying stars/downloads, fake accounts, review
swaps, engagement bait, or any other manufactured metric. If Segweave is ever
considered for maintainer-support programs, the evidence should be real.

## Evidence to accumulate for maintainer programs

Programs such as OpenAI's Codex for Open Source support maintainers of widely
used projects. There is no shortcut; the useful evidence is the natural record
of a maintained project:

- [ ] Public repository with a clear README, license, and contribution guide.
- [ ] Sustained maintenance over months: regular releases, changelog, and
      prompt issue/PR responses.
- [ ] Real users: PyPI downloads, GitHub stars/forks from genuine interest,
      and issues filed by people other than the maintainer.
- [ ] External contributions merged, with reviewers credited.
- [ ] Downstream usage: other tools, tutorials, or workflows referencing
      Segweave.
- [ ] Release history showing security/compatibility fixes, not just features.
- [ ] A short maintainer statement describing the review/release workload the
      support would actually help with.

Until that record exists, the right move is simply to keep shipping useful
releases and helping users.
