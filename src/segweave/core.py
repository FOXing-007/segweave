"""Core FFmpeg operations for Segweave.

The module deliberately depends only on the Python standard library plus the
``ffmpeg`` and ``ffprobe`` executables.  It does not generate video and it does
not call any model provider: creators keep using whichever generator they
prefer, and Segweave handles the repetitive local post-processing around
short generated segments.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path


class SegweaveError(RuntimeError):
    """Raised for user-facing errors such as missing tools or bad inputs."""


@dataclass(frozen=True)
class ProbeResult:
    path: str
    width: int
    height: int
    fps: float
    duration: float
    size: int
    has_audio: bool
    video_codec: str
    audio_codec: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _require_tool(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise SegweaveError(
            f"{name} was not found on PATH. Install FFmpeg first "
            "(for example: brew install ffmpeg, or sudo apt install ffmpeg)."
        )
    return found


def _run(command: Sequence[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    _require_tool(command[0])
    try:
        result = subprocess.run(
            list(command),
            check=False,
            text=True,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE,
        )
    except OSError as exc:  # pragma: no cover - exercised only on broken systems
        raise SegweaveError(f"Could not run {command[0]}: {exc}") from exc
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        tail = "\n".join(detail[-12:]) if detail else "no error output"
        raise SegweaveError(f"{command[0]} failed with exit code {result.returncode}:\n{tail}")
    return result


def _existing_file(path: str | Path) -> Path:
    candidate = Path(path).expanduser()
    if not candidate.is_file():
        raise SegweaveError(f"Input file does not exist: {candidate}")
    return candidate


def _prepare_output(path: str | Path, *, force: bool = False) -> Path:
    output = Path(path).expanduser()
    if output.exists() and not force:
        raise SegweaveError(f"Output already exists: {output}. Pass --force to overwrite it.")
    output.parent.mkdir(parents=True, exist_ok=True)
    return output


def _parse_rate(value: str | None) -> float:
    if not value:
        return 30.0
    try:
        rate = float(Fraction(value))
    except (ValueError, ZeroDivisionError):
        return 30.0
    return rate if rate > 0 else 30.0


def probe(path: str | Path) -> ProbeResult:
    """Return the stream facts Segweave needs for planning a join."""

    source = _existing_file(path)
    result = _run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate",
            "-show_entries",
            "format=duration,size",
            "-of",
            "json",
            str(source),
        ],
        capture=True,
    )
    try:
        payload = json.loads(result.stdout)
        streams = payload["streams"]
        video = next(stream for stream in streams if stream.get("codec_type") == "video")
        audio = next((stream for stream in streams if stream.get("codec_type") == "audio"), None)
        duration = float(payload["format"]["duration"])
        size = int(payload["format"].get("size") or source.stat().st_size)
    except (KeyError, StopIteration, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise SegweaveError(f"Could not read video metadata from {source}") from exc

    return ProbeResult(
        path=str(source),
        width=int(video["width"]),
        height=int(video["height"]),
        fps=_parse_rate(video.get("avg_frame_rate") or video.get("r_frame_rate")),
        duration=duration,
        size=size,
        has_audio=audio is not None,
        video_codec=str(video.get("codec_name") or "unknown"),
        audio_codec=str(audio.get("codec_name")) if audio else None,
    )


def extract_frame(
    video: str | Path,
    output: str | Path,
    *,
    which: str = "last",
    force: bool = False,
) -> Path:
    """Extract the first or last frame as an image.

    The last frame is the hand-off image for last-frame continuation: feed it
    to the next image-to-video generation as its start frame.
    """

    if which not in {"first", "last"}:
        raise SegweaveError("which must be 'first' or 'last'")
    source = _existing_file(video)
    destination = _prepare_output(output, force=force)
    info = probe(source)

    if which == "first":
        command = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(source),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(destination),
        ]
        _run(command)
    else:
        # Seek to the final frame interval.  A tiny epsilon avoids landing
        # exactly on EOF, where some containers return no frame at all.
        frame_interval = 1.0 / max(info.fps, 1.0)
        seek = max(0.0, info.duration - frame_interval - 0.001)
        command = [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-ss",
            f"{seek:.6f}",
            "-i",
            str(source),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(destination),
        ]
        try:
            _run(command)
        except SegweaveError:
            # Fall back to end-relative seeking for containers with sparse or
            # unusual timestamps.
            _run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-sseof",
                    "-0.5",
                    "-i",
                    str(source),
                    "-frames:v",
                    "1",
                    "-q:v",
                    "2",
                    str(destination),
                ]
            )
    if not destination.is_file() or destination.stat().st_size == 0:
        raise SegweaveError(f"FFmpeg did not produce a frame image: {destination}")
    return destination


def _normalization_filters(
    infos: Sequence[ProbeResult], width: int, height: int, fps: int
) -> list[str]:
    parts: list[str] = []
    for index, info in enumerate(infos):
        parts.append(
            f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
            f"fps={fps},format=yuv420p[v{index}]"
        )
        if info.has_audio:
            parts.append(
                f"[{index}:a]aresample=48000,"
                f"aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"atrim=0:{info.duration:.6f},asetpts=PTS-STARTPTS[a{index}]"
            )
        else:
            # Generated clips are inconsistent about audio.  Give silent clips
            # a matching silent track so concat/xfade never sees a missing
            # stream halfway through a chain.
            parts.append(
                "anullsrc=channel_layout=stereo:sample_rate=48000,"
                f"atrim=0:{info.duration:.6f},asetpts=PTS-STARTPTS[a{index}]"
            )
    return parts


def _join(
    output: str | Path,
    inputs: Iterable[str | Path],
    *,
    fade: float,
    crf: int,
    preset: str,
    force: bool,
) -> Path:
    sources = [_existing_file(path) for path in inputs]
    if len(sources) < 2:
        raise SegweaveError("At least two input segments are required.")
    if not 0 <= crf <= 51:
        raise SegweaveError("CRF must be between 0 and 51.")
    destination = _prepare_output(output, force=force)
    infos = [probe(source) for source in sources]
    width, height = infos[0].width, infos[0].height
    # x264 with yuv420p needs even dimensions.
    width -= width % 2
    height -= height % 2
    fps = max(1, round(infos[0].fps))
    parts = _normalization_filters(infos, width, height, fps)

    if fade > 0:
        shortest = min(info.duration for info in infos)
        if fade >= shortest:
            raise SegweaveError(
                f"Fade duration ({fade:g}s) must be shorter than "
                f"the shortest segment ({shortest:g}s)."
            )
        video_label, audio_label = "v0", "a0"
        offset = infos[0].duration - fade
        for index in range(1, len(infos)):
            next_video, next_audio = f"vx{index}", f"ax{index}"
            parts.append(
                f"[{video_label}][v{index}]xfade=transition=fade:"
                f"duration={fade:.6f}:offset={offset:.6f}[{next_video}]"
            )
            parts.append(f"[{audio_label}][a{index}]acrossfade=d={fade:.6f}[{next_audio}]")
            video_label, audio_label = next_video, next_audio
            offset += infos[index].duration - fade
    else:
        joined_inputs = "".join(f"[v{index}][a{index}]" for index in range(len(infos)))
        parts.append(f"{joined_inputs}concat=n={len(infos)}:v=1:a=1[vout][aout]")
        video_label, audio_label = "vout", "aout"

    command = ["ffmpeg", "-y", "-v", "error"]
    for source in sources:
        command.extend(["-i", str(source)])
    command.extend(
        [
            "-filter_complex",
            ";".join(parts),
            "-map",
            f"[{video_label}]",
            "-map",
            f"[{audio_label}]",
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            str(destination),
        ]
    )
    _run(command)
    return destination


def concat(
    output: str | Path,
    inputs: Iterable[str | Path],
    *,
    crf: int = 19,
    preset: str = "medium",
    force: bool = False,
) -> Path:
    """Hard-cut join segments after normalizing size, fps, and audio.

    This is the right default when segment N+1 was generated from segment
    N's last frame: the frames already match, and a crossfade would only add
    ghosting.
    """

    return _join(output, inputs, fade=0.0, crf=crf, preset=preset, force=force)


def stitch(
    output: str | Path,
    inputs: Iterable[str | Path],
    *,
    fade: float = 0.35,
    crf: int = 19,
    preset: str = "medium",
    force: bool = False,
) -> Path:
    """Join segments with a short video/audio crossfade at every seam."""

    if fade <= 0:
        raise SegweaveError("Fade duration must be greater than zero; use concat for a hard cut.")
    return _join(output, inputs, fade=fade, crf=crf, preset=preset, force=force)


def deliver(
    source: str | Path,
    output: str | Path,
    *,
    crf: int = 20,
    fps: int | None = 30,
    preset: str = "medium",
    audio_bitrate: str = "128k",
    force: bool = False,
) -> Path:
    """Encode a phone-friendly delivery file without downscaling by default."""

    input_path = _existing_file(source)
    if not 0 <= crf <= 51:
        raise SegweaveError("CRF must be between 0 and 51.")
    if fps is not None and fps <= 0:
        raise SegweaveError("FPS must be greater than zero, or omitted to keep the source rate.")
    destination = _prepare_output(output, force=force)
    info = probe(input_path)
    filters = []
    if fps is not None:
        filters.append(f"fps={fps}")
    # Keep the creator's resolution, but make odd dimensions encodable.
    filters.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")
    filters.append("format=yuv420p")

    command = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(input_path),
        "-map",
        "0:v:0",
    ]
    if info.has_audio:
        command.extend(["-map", "0:a:0"])
    command.extend(
        [
            "-vf",
            ",".join(filters),
            "-c:v",
            "libx264",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
        ]
    )
    if info.has_audio:
        command.extend(["-c:a", "aac", "-b:a", audio_bitrate, "-ar", "48000"])
    command.extend(["-movflags", "+faststart", str(destination)])
    _run(command)
    return destination


_SCENE_TIME = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")


def scenes(source: str | Path, *, threshold: float = 0.4) -> list[float]:
    """Return scene-change timestamps using FFmpeg's scene score.

    This intentionally avoids a heavyweight computer-vision dependency.  It
    is good enough to sanity-check whether a joined file contains the cuts
    you expect; raise ``threshold`` for fewer, stronger cuts.
    """

    if not 0 < threshold < 1:
        raise SegweaveError("Scene threshold must be between 0 and 1.")
    input_path = _existing_file(source)
    result = _run(
        [
            "ffmpeg",
            "-v",
            "info",
            "-i",
            str(input_path),
            "-filter:v",
            f"select='gt(scene,{threshold})',metadata=print",
            "-f",
            "null",
            "-",
        ],
        capture=True,
    )
    # metadata=print writes to stderr, which _run captures for diagnostics.
    text = f"{result.stdout or ''}\n{result.stderr or ''}"
    return [float(match) for match in _SCENE_TIME.findall(text)]


def seam_sheet(
    source: str | Path,
    output: str | Path,
    *,
    at: Sequence[float],
    force: bool = False,
) -> Path:
    """Create a contact sheet with four frames around each seam time.

    Frames are sampled shortly before and after every seam so a creator can
    spot duplicated hand-off frames, jumps, or ghosting without scrubbing the
    whole timeline.
    """

    if not at:
        raise SegweaveError("At least one seam timestamp is required.")
    input_path = _existing_file(source)
    destination = _prepare_output(output, force=force)
    info = probe(input_path)
    offsets = (-0.12, -0.04, 0.04, 0.12)
    command = ["ffmpeg", "-y", "-v", "error"]
    filters: list[str] = []
    input_index = 0
    row_labels: list[str] = []

    for seam_index, seam_time in enumerate(at):
        if seam_time <= 0 or seam_time >= info.duration:
            raise SegweaveError(
                f"Seam time {seam_time:g}s is outside the video duration ({info.duration:g}s)."
            )
        frame_labels: list[str] = []
        for offset in offsets:
            timestamp = min(max(seam_time + offset, 0.0), max(info.duration - 0.01, 0.0))
            command.extend(["-ss", f"{timestamp:.6f}", "-i", str(input_path)])
            label = f"f{input_index}"
            filters.append(f"[{input_index}:v]scale=320:-2,pad=320:ih+8:0:4:color=white[{label}]")
            frame_labels.append(label)
            input_index += 1
        row = f"row{seam_index}"
        filters.append(
            "".join(f"[{label}]" for label in frame_labels)
            + f"hstack=inputs={len(frame_labels)}[{row}]"
        )
        row_labels.append(row)

    if len(row_labels) == 1:
        filters.append(f"[{row_labels[0]}]null[out]")
    else:
        filters.append(
            "".join(f"[{label}]" for label in row_labels) + f"vstack=inputs={len(row_labels)}[out]"
        )
    command.extend(
        [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[out]",
            "-frames:v",
            "1",
            str(destination),
        ]
    )
    _run(command)
    return destination
