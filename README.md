# gemini_video_understanding

Gemini を使った video understanding（MVP）。

## 前提

- `GEMINI_API_KEY` を環境変数で設定済み（このリポジトリでは `.envrc` 想定）
- Python 3

## セットアップ

```bash
pip install -r requirements.txt
```

## 使い方

### 動画を要約（デフォルト）

```bash
python video_understanding.py --video /path/to/video.mp4
```

### プロンプトを指定

```bash
python video_understanding.py \
	--video /path/to/video.mp4 \
	--prompt "この動画の内容を箇条書きで説明して"
```

※ MVPとしてモデルは固定です（`gemini-3-flash-preview`）。

## ファイル構成（分離方針）

- `gemini_video.py`: Gemini API 呼び出し（外部API境界）
- `video_understanding.py`: CLI/タスク層（将来 whisper 等を足すならここに統合）