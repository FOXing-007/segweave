# Contributing to Segweave

Thanks for helping make AI-video segment assembly less fiddly. Segweave is a
small tool with a narrow job: local, model-agnostic post-processing for short
generated clips. Contributions that keep it small, predictable, and well tested
are especially welcome.

## Development setup

You need Python 3.10+ and FFmpeg/ffprobe with `libx264` on your `PATH`.

```bash
git clone https://github.com/FOXing-007/segweave.git
cd segweave
python -m pip install -e ".[dev]"
pytest
ruff check .
```

## Reporting bugs

Please include:

- your operating system and Python version;
- `ffmpeg -version` (first line is enough);
- the exact Segweave command;
- `segweave probe` output for each input segment;
- what you expected and what happened.

Do not attach private footage, API keys, account credentials, or copyrighted
material you do not have rights to share. A tiny synthetic clip that reproduces
the problem is ideal.

## Pull requests

- Keep changes focused; one behavior change per pull request.
- Add or update tests. Tests must generate their own synthetic media with
  FFmpeg — do not commit video files or model outputs.
- Run `pytest` and `ruff check .` before opening the pull request.
- Update README/CHANGELOG when user-facing behavior changes.
- Do not add model-provider SDKs, telemetry, uploads, or bundled binaries
  without discussing it in an issue first.

## Design principles

1. **Local first.** Footage never leaves the user's machine.
2. **Model-agnostic.** Segweave works on files, not provider accounts.
3. **No surprises.** Never overwrite outputs silently; fail with a readable error.
4. **Quality by default.** Do not downscale or over-compress unless asked.
5. **Small surface.** Prefer one clear command over a pile of flags.
