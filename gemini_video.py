from __future__ import annotations

import mimetypes
import os
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from google import genai


# NOTE: As of v1beta, Gemini 3 is exposed as preview model IDs.
# MVP: モデルは固定（選択不可）
DEFAULT_MODEL = "gemini-3-flash-preview"


@dataclass(frozen=True)
class GeminiVideoResult:
    text: str


class GeminiVideoError(RuntimeError):
    pass


def create_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise GeminiVideoError("GEMINI_API_KEY が設定されていません（.envrc で export してください）")

    return genai.Client(api_key=api_key)


def _suggest_models(client: genai.Client, limit: int = 12) -> list[str]:
    suggestions: list[str] = []
    try:
        for m in client.models.list():
            name = getattr(m, "name", None)
            if not isinstance(name, str):
                continue
            # Prefer Gemini text models that are likely to support generateContent.
            if any(
                key in name
                for key in (
                    "models/gemini-3",
                    "models/gemini-2.5",
                    "models/gemini-2.0",
                    "models/gemini-flash-latest",
                    "models/gemini-pro-latest",
                )
            ):
                suggestions.append(name.replace("models/", ""))
            if len(suggestions) >= limit:
                break
    except Exception:
        return []

    return suggestions


def _guess_video_mime_type(video_path: str) -> str:
    mime_type, _ = mimetypes.guess_type(video_path)
    return mime_type or "video/mp4"


def _make_ascii_safe_copy_if_needed(path: Path) -> tuple[Path, Optional[tempfile.TemporaryDirectory]]:
    path_str = str(path)
    if path_str.isascii():
        return path, None

    tmpdir = tempfile.TemporaryDirectory(prefix="gvu-")
    dst = Path(tmpdir.name) / ("video" + path.suffix)
    shutil.copy2(path, dst)
    return dst, tmpdir


def _wait_until_file_ready(client: genai.Client, uploaded_file, timeout_sec: int = 300) -> None:
    start = time.time()

    def _state_name(file_obj) -> Optional[str]:
        state = getattr(file_obj, "state", None)
        if state is None:
            return None
        name = getattr(state, "name", None)
        if isinstance(name, str):
            return name
        if isinstance(state, str):
            return state
        return str(state)

    while True:
        state = _state_name(uploaded_file)
        if state is None:
            return

        if state.upper() in {"ACTIVE", "READY", "SUCCEEDED"}:
            return
        if state.upper() in {"FAILED", "ERROR"}:
            raise GeminiVideoError("動画ファイルのアップロード後処理に失敗しました")

        if time.time() - start > timeout_sec:
            raise GeminiVideoError("動画ファイルの準備がタイムアウトしました")

        time.sleep(1)
        file_name = getattr(uploaded_file, "name", None)
        if file_name:
            uploaded_file = client.files.get(name=file_name)
        else:
            return


def _extract_text(response) -> str:
    text = getattr(response, "text", None)
    if isinstance(text, str) and text.strip():
        return text

    candidates = getattr(response, "candidates", None)
    if candidates:
        try:
            content = candidates[0].content
            parts = getattr(content, "parts", None) or []
            collected: list[str] = []
            for part in parts:
                t = getattr(part, "text", None)
                if isinstance(t, str) and t:
                    collected.append(t)
            joined = "\n".join(collected).strip()
            if joined:
                return joined
        except Exception:
            pass

    return ""


def understand_video(
    video_path: str,
    prompt: str,
) -> GeminiVideoResult:
    path = Path(video_path)
    if not path.exists():
        raise GeminiVideoError(f"動画ファイルが見つかりません: {video_path}")
    if not path.is_file():
        raise GeminiVideoError(f"動画パスがファイルではありません: {video_path}")

    mime_type = _guess_video_mime_type(video_path)
    client = create_client()
    model = DEFAULT_MODEL

    upload_path, tmpdir = _make_ascii_safe_copy_if_needed(path)
    try:
        try:
            uploaded = client.files.upload(file=str(upload_path))
        except TypeError:
            uploaded = client.files.upload(path=str(upload_path))
    except Exception as e:
        raise GeminiVideoError(f"動画のアップロードに失敗しました: {e}") from e
    finally:
        if tmpdir is not None:
            tmpdir.cleanup()

    _wait_until_file_ready(client, uploaded)

    try:
        response = client.models.generate_content(
            model=model,
            contents=[uploaded, prompt],
        )
    except Exception as e:
        msg = str(e)
        if "NOT_FOUND" in msg or "is not found" in msg or "ListModels" in msg:
            suggested = _suggest_models(client)
            hint = ""
            if suggested:
                hint = "\n利用可能なモデル例: " + ", ".join(suggested)
            raise GeminiVideoError(
                f"モデル '{model}' が見つからない/未対応です。利用可能なモデルに切り替えてください。{hint}"
            ) from e

        file_uri = getattr(uploaded, "uri", None) or getattr(uploaded, "file_uri", None)
        if not file_uri:
            raise
        from google.genai import types

        response = client.models.generate_content(
            model=model,
            contents=[types.Part.from_uri(file_uri=file_uri, mime_type=mime_type), prompt],
        )

    text = _extract_text(response)
    if not text:
        raise GeminiVideoError("モデルの応答テキストを取得できませんでした")

    return GeminiVideoResult(text=text)
