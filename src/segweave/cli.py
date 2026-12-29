"""Command-line interface for Segweave."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__
from .core import SegweaveError, concat, deliver, extract_frame, probe, scenes, seam_sheet, stitch


def _add_force(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--force", action="store_true", help="overwrite the output file if it exists"
    )


def _add_encode_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--crf", type=int, default=19, help="x264 CRF quality (lower is better; default: 19)"
    )
    parser.add_argument("--preset", default="medium", help="x264 preset (default: medium)")
    _add_force(parser)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="segweave",
        description="Weave short AI-generated video segments into one deliverable.",
    )
    parser.add_argument("--version", action="version", version=f"segweave {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    probe_parser = subparsers.add_parser(
        "probe", help="show resolution, fps, duration, and audio presence"
    )
    probe_parser.add_argument("video")

    last_parser = subparsers.add_parser(
        "last-frame", help="extract the last frame for next-segment continuation"
    )
    last_parser.add_argument("video")
    last_parser.add_argument("output")
    _add_force(last_parser)

    first_parser = subparsers.add_parser("first-frame", help="extract the first frame")
    first_parser.add_argument("video")
    first_parser.add_argument("output")
    _add_force(first_parser)

    concat_parser = subparsers.add_parser(
        "concat", help="hard-cut join normalized segments (best for last-frame continuation)"
    )
    concat_parser.add_argument("output")
    concat_parser.add_argument("inputs", nargs="+")
    _add_encode_options(concat_parser)

    stitch_parser = subparsers.add_parser(
        "stitch", help="join segments with a short crossfade at every seam"
    )
    stitch_parser.add_argument("output")
    stitch_parser.add_argument("inputs", nargs="+")
    stitch_parser.add_argument(
        "--fade", type=float, default=0.35, help="crossfade seconds (default: 0.35)"
    )
    _add_encode_options(stitch_parser)

    scenes_parser = subparsers.add_parser("scenes", help="list likely scene-change timestamps")
    scenes_parser.add_argument("video")
    scenes_parser.add_argument(
        "--threshold",
        type=float,
        default=0.4,
        help="scene score threshold from 0 to 1 (default: 0.4)",
    )

    seams_parser = subparsers.add_parser(
        "seams", help="make a contact sheet around known seam timestamps"
    )
    seams_parser.add_argument("video")
    seams_parser.add_argument("output")
    seams_parser.add_argument(
        "--at",
        required=True,
        help="comma-separated seam times in seconds, for example --at 8,16,24",
    )
    _add_force(seams_parser)

    deliver_parser = subparsers.add_parser(
        "deliver", help="encode a clear, phone-friendly delivery MP4"
    )
    deliver_parser.add_argument("input")
    deliver_parser.add_argument("output")
    deliver_parser.add_argument(
        "--crf", type=int, default=20, help="x264 CRF quality (default: 20)"
    )
    deliver_parser.add_argument(
        "--fps", type=int, default=30, help="output frame rate; use 0 to keep the source rate"
    )
    deliver_parser.add_argument("--preset", default="medium", help="x264 preset (default: medium)")
    deliver_parser.add_argument(
        "--audio-bitrate", default="128k", help="AAC bitrate (default: 128k)"
    )
    _add_force(deliver_parser)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "probe":
            print(json.dumps(probe(args.video).to_dict(), indent=2))
        elif args.command == "last-frame":
            print(extract_frame(args.video, args.output, which="last", force=args.force))
        elif args.command == "first-frame":
            print(extract_frame(args.video, args.output, which="first", force=args.force))
        elif args.command == "concat":
            output = concat(
                args.output,
                args.inputs,
                crf=args.crf,
                preset=args.preset,
                force=args.force,
            )
            print(json.dumps(probe(output).to_dict(), indent=2))
        elif args.command == "stitch":
            output = stitch(
                args.output,
                args.inputs,
                fade=args.fade,
                crf=args.crf,
                preset=args.preset,
                force=args.force,
            )
            print(json.dumps(probe(output).to_dict(), indent=2))
        elif args.command == "scenes":
            timestamps = scenes(args.video, threshold=args.threshold)
            print(json.dumps({"scene_changes_seconds": timestamps}, indent=2))
        elif args.command == "seams":
            try:
                seam_times = [float(value) for value in args.at.split(",") if value.strip()]
            except ValueError as exc:
                raise SegweaveError(
                    "--at must be comma-separated numbers, for example --at 8,16"
                ) from exc
            print(seam_sheet(args.video, args.output, at=seam_times, force=args.force))
        elif args.command == "deliver":
            output = deliver(
                args.input,
                args.output,
                crf=args.crf,
                fps=None if args.fps == 0 else args.fps,
                preset=args.preset,
                audio_bitrate=args.audio_bitrate,
                force=args.force,
            )
            print(json.dumps(probe(output).to_dict(), indent=2))
        else:  # pragma: no cover - argparse enforces the command set
            raise SegweaveError(f"Unknown command: {args.command}")
    except SegweaveError as exc:
        print(f"segweave: error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
