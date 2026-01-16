# CLAUDE.md

Subtitle generator using WhisperKit for local transcription.

## Available Command

- `/subtitles` - Generate subtitles (SRT + FCPXML) from video/audio files

## Requirements

- macOS with Apple Silicon (M1/M2/M3/M4)
- `whisperkit-cli` (brew install whisperkit-cli)
- `ffmpeg` (brew install ffmpeg)

## Project Structure

```
.claude/
├── commands/
│   └── subtitles.md    # Main command
└── scripts/
    └── srt-processor.py # SRT/FCPXML generator
```

## Notes

- First run downloads ~1.5GB model (large-v3)
- All processing is local (Apple Neural Engine)
- Output goes to ~/Downloads/ by default
