from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from segweave.cli import main
from segweave.core import (
    SegweaveError,
    concat,
    deliver,
    extract_frame,
    probe,
    scenes,
    seam_sheet,
    stitch,
)

pytestmark = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="ffmpeg and ffprobe are required",
)


def make_clip(
    path: Path,
    *,
    color: str,
    duration: float = 1.0,
    size: str = "160x90",
    fps: int = 24,
    audio: bool = False,
) -> Path:
    command = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"color=c={color}:s={size}:r={fps}:d={duration}",
    ]
    if audio:
        command.extend(["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:d={duration}"])
    command.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-t", str(duration)])
    if audio:
        command.extend(["-c:a", "aac", "-shortest"])
    command.append(str(path))
    subprocess.run(command, check=True)
    return path


@pytest.fixture()
def clips(tmp_path: Path) -> tuple[Path, Path]:
    first = make_clip(tmp_path / "seg1.mp4", color="red", duration=1.0, audio=True)
    # Deliberately different size/fps and no audio: the exact mismatch AI
    # generators produce between segments and models.
    second = make_clip(
        tmp_path / "seg2.mp4", color="blue", duration=1.0, size="120x90", fps=30, audio=False
    )
    return first, second


def test_probe(clips: tuple[Path, Path]) -> None:
    info = probe(clips[0])
    assert info.width == 160
    assert info.height == 90
    assert info.fps == pytest.approx(24)
    assert info.duration == pytest.approx(1.0, abs=0.1)
    assert info.has_audio is True


def test_last_frame(clips: tuple[Path, Path], tmp_path: Path) -> None:
    output = extract_frame(clips[0], tmp_path / "last.png", which="last")
    assert output.is_file()
    assert output.stat().st_size > 0


def test_concat_normalizes_mismatched_segments(clips: tuple[Path, Path], tmp_path: Path) -> None:
    output = concat(tmp_path / "joined.mp4", clips, preset="ultrafast")
    info = probe(output)
    assert info.width == 160
    assert info.height == 90
    assert info.duration == pytest.approx(2.0, abs=0.15)
    assert info.has_audio is True


def test_stitch_crossfade_shortens_total(clips: tuple[Path, Path], tmp_path: Path) -> None:
    output = stitch(tmp_path / "stitched.mp4", clips, fade=0.25, preset="ultrafast")
    info = probe(output)
    assert info.duration == pytest.approx(1.75, abs=0.15)
    assert info.has_audio is True


def test_deliver_keeps_resolution_and_sets_fps(clips: tuple[Path, Path], tmp_path: Path) -> None:
    joined = concat(tmp_path / "joined.mp4", clips, preset="ultrafast")
    output = deliver(joined, tmp_path / "delivery.mp4", fps=30, preset="ultrafast")
    info = probe(output)
    assert (info.width, info.height) == (160, 90)
    assert info.fps == pytest.approx(30)
    assert info.video_codec == "h264"


def test_scenes_and_seam_sheet(clips: tuple[Path, Path], tmp_path: Path) -> None:
    joined = concat(tmp_path / "joined.mp4", clips, preset="ultrafast")
    changes = scenes(joined, threshold=0.2)
    assert any(abs(timestamp - 1.0) < 0.2 for timestamp in changes)

    sheet = seam_sheet(joined, tmp_path / "seams.png", at=[1.0])
    assert sheet.is_file()
    assert sheet.stat().st_size > 0


def test_cli_probe_and_refuses_overwrite(clips: tuple[Path, Path], tmp_path: Path, capsys) -> None:
    assert main(["probe", str(clips[0])]) == 0
    assert '"width": 160' in capsys.readouterr().out

    existing = tmp_path / "last.png"
    existing.write_bytes(b"keep me")
    assert main(["last-frame", str(clips[0]), str(existing)]) == 2
    assert existing.read_bytes() == b"keep me"


def test_concat_requires_two_inputs(clips: tuple[Path, Path], tmp_path: Path) -> None:
    with pytest.raises(SegweaveError, match="At least two"):
        concat(tmp_path / "joined.mp4", [clips[0]])
