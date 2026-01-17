from __future__ import annotations

import argparse
import sys

from gemini_video import DEFAULT_MODEL, GeminiVideoError, understand_video


DEFAULT_PROMPT = "この動画を要約して"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gemini を使って動画内容を理解（要約）し、テキストを出力します。",
    )

    parser.add_argument(
        "--video",
        required=True,
        help="入力動画ファイルのパス（例: /path/to/video.mp4）",
    )
    parser.add_argument(
        "--prompt",
        default=DEFAULT_PROMPT,
        help=f"プロンプト（省略時: {DEFAULT_PROMPT}）",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        result = understand_video(
            video_path=args.video,
            prompt=args.prompt,
        )
    except GeminiVideoError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1

    print(result.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
