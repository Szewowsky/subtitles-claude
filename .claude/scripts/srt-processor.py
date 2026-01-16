#!/usr/bin/env python3
"""
SRT Processor for WhisperKit output
- Groups words into readable subtitle lines (max 6 words or punctuation break)
- Generates grouped SRT
- Generates FCPXML for Final Cut Pro (subtitles as editable Titles)

Usage:
    python srt-processor.py input.json --output-dir ~/Downloads
    python srt-processor.py input.json --format srt
    python srt-processor.py input.json --format fcpxml
    python srt-processor.py input.json --format both
    python srt-processor.py input.json --words-per-line 4
"""

import json
import argparse
import os
import subprocess
import re
from pathlib import Path
from datetime import timedelta
import uuid


def align_timestamps_to_speech(words: list[dict], audio_path: str) -> list[dict]:
    """Align word timestamps to actual speech start detected via silence detection.

    WhisperKit sometimes misaligns timestamps, starting from 0 even when there's
    initial silence. This function detects actual speech start and shifts timestamps.
    """
    if not words or not audio_path:
        return words

    silence_info = detect_silence(audio_path)
    speech_start = silence_info['start_silence_end']

    if speech_start <= 0.1:
        # No significant initial silence detected
        return words

    # Check if WhisperKit timestamps need correction
    first_word_start = words[0]['start']

    if first_word_start < speech_start - 0.3:
        # WhisperKit started too early - calculate offset
        offset = speech_start - first_word_start - 0.05  # Small buffer before speech

        print(f"Aligning timestamps: speech starts at {speech_start:.2f}s, shifting by +{offset:.2f}s")

        for word in words:
            word['start'] += offset
            word['end'] += offset

    return words


def detect_silence(audio_path: str, noise_db: int = -30, min_duration: float = 0.3) -> dict:
    """Detect silence at start and end of audio using ffmpeg.

    Returns:
        dict with 'start_silence_end' and 'end_silence_start' in seconds
    """
    try:
        cmd = [
            'ffmpeg', '-i', audio_path,
            '-af', f'silencedetect=noise={noise_db}dB:d={min_duration}',
            '-f', 'null', '-'
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        output = result.stderr

        silence_info = {'start_silence_end': 0.0, 'end_silence_start': None}

        # Parse silence_end entries (marks where speech starts)
        silence_ends = re.findall(r'silence_end: ([\d.]+)', output)
        if silence_ends:
            # First silence_end = where speech starts (after initial silence)
            silence_info['start_silence_end'] = float(silence_ends[0])

        # Parse silence_start entries (marks where silence begins)
        silence_starts = re.findall(r'silence_start: ([\d.]+)', output)
        if len(silence_starts) > 1:
            # Last silence_start (excluding initial 0) = where trailing silence begins
            silence_info['end_silence_start'] = float(silence_starts[-1])

        return silence_info
    except Exception as e:
        print(f"Warning: Could not detect silence: {e}")
        return {'start_silence_end': 0.0, 'end_silence_start': None}


def parse_whisperkit_json(json_path: str, audio_duration: float = None) -> list[dict]:
    """Parse WhisperKit JSON and extract words with timestamps.

    Args:
        json_path: Path to WhisperKit JSON file
        audio_duration: Optional audio duration in seconds for timestamp validation
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Get audio duration from timings if not provided
    if audio_duration is None:
        audio_duration = data.get('timings', {}).get('inputAudioSeconds')

    words = []
    for segment in data.get('segments', []):
        for word in segment.get('words', []):
            words.append({
                'text': word['word'].strip(),
                'start': word['start'],
                'end': word['end'],
                'probability': word.get('probability', 1.0)
            })

    # Validate and fix timestamps that exceed audio duration (WhisperKit bug)
    if audio_duration and words:
        fixed_count = 0
        for i, word in enumerate(words):
            if word['start'] > audio_duration:
                # Find previous valid end time
                prev_end = words[i-1]['end'] if i > 0 else audio_duration - 1.0
                # Place this word right after previous, with reasonable duration
                word['start'] = prev_end + 0.1
                word['end'] = min(word['start'] + 0.5, audio_duration)
                fixed_count += 1
            elif word['end'] > audio_duration:
                word['end'] = audio_duration
                fixed_count += 1

        if fixed_count > 0:
            print(f"Fixed {fixed_count} timestamp(s) that exceeded audio duration ({audio_duration:.2f}s)")

    return words


def group_words(words: list[dict], max_words: int = 6) -> list[dict]:
    """Group words into subtitle lines."""
    groups = []
    current_group = []

    for word in words:
        current_group.append(word)

        # Break on punctuation or max words
        is_sentence_end = word['text'].rstrip().endswith(('.', '!', '?', '...'))
        is_clause_end = word['text'].rstrip().endswith((',', ';', ':'))

        should_break = (
            len(current_group) >= max_words or
            is_sentence_end or
            (is_clause_end and len(current_group) >= 3)
        )

        if should_break and current_group:
            groups.append({
                'text': ' '.join(w['text'] for w in current_group),
                'start': current_group[0]['start'],
                'end': current_group[-1]['end']
            })
            current_group = []

    # Don't forget remaining words
    if current_group:
        groups.append({
            'text': ' '.join(w['text'] for w in current_group),
            'start': current_group[0]['start'],
            'end': current_group[-1]['end']
        })

    return groups


def format_srt_time(seconds: float) -> str:
    """Convert seconds to SRT timestamp format (HH:MM:SS,mmm)."""
    td = timedelta(seconds=seconds)
    hours, remainder = divmod(td.seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    milliseconds = int(td.microseconds / 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def generate_srt(groups: list[dict]) -> str:
    """Generate SRT content from grouped subtitles."""
    lines = []
    for i, group in enumerate(groups, 1):
        lines.append(str(i))
        lines.append(f"{format_srt_time(group['start'])} --> {format_srt_time(group['end'])}")
        lines.append(group['text'])
        lines.append('')
    return '\n'.join(lines)


def seconds_to_fcpxml_time(seconds: float, fps: int = 30) -> str:
    """Convert seconds to FCPXML rational time format."""
    # FCPXML uses rational time: frames/framerate s
    frames = int(seconds * fps)
    return f"{frames}/{fps}s"


def get_style_config(style: str) -> dict:
    """Get font and styling configuration for subtitle style."""
    styles = {
        'youtube': {
            'font': 'Helvetica Neue',
            'fontFace': 'Bold',
            'fontSize': 80,
            'fontColor': '1 1 1 1',  # white
            'position_y': -420,
            'uppercase': True,
            'words_per_line': 3,
        },
    }
    return styles.get(style, styles['youtube'])


def generate_fcpxml(groups: list[dict], video_name: str = "Subtitles", fps: int = 30, style: str = "youtube") -> str:
    """Generate FCPXML with subtitles as Basic Title clips - YouTube/MrBeast style."""

    # Get style configuration
    cfg = get_style_config(style)

    # Calculate total duration
    total_duration = groups[-1]['end'] if groups else 0
    duration_frames = int(total_duration * fps) + fps  # Add 1 second buffer

    # Generate unique IDs
    project_id = f"r{uuid.uuid4().hex[:8]}"

    # Start FCPXML
    fcpxml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.11">
    <resources>
        <format id="r1" name="FFVideoFormat1080p{fps}" frameDuration="1/{fps}s" width="1920" height="1080"/>
        <effect id="r2" name="Basic Title" uid=".../Titles.localized/Bumper:Opener.localized/Basic Title.localized/Basic Title.moti"/>
    </resources>
    <library>
        <event name="{video_name} Subtitles">
            <project name="{video_name}">
                <sequence format="r1" duration="{duration_frames}/{fps}s" tcStart="0s" tcFormat="NDF">
                    <spine>
'''

    # Add each subtitle as a title clip
    for i, group in enumerate(groups):
        start_time = seconds_to_fcpxml_time(group['start'], fps)
        duration = group['end'] - group['start']
        duration_time = seconds_to_fcpxml_time(max(duration, 0.5), fps)  # Min 0.5s

        # Escape XML special characters
        text = group['text']
        if cfg['uppercase']:
            text = text.upper()
        text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

        # Generate styled title - simple white text, positioned at bottom
        fcpxml += f'''                        <title ref="r2" offset="{start_time}" name="Subtitle {i+1}" duration="{duration_time}">
                            <param name="Position" key="9999/999166631/999166633/1/100/101" value="0 {cfg['position_y']}"/>
                            <text>
                                <text-style ref="ts{i+1}">{text}</text-style>
                            </text>
                            <text-style-def id="ts{i+1}">
                                <text-style font="{cfg['font']}" fontSize="{cfg['fontSize']}" fontFace="{cfg['fontFace']}" fontColor="{cfg['fontColor']}" alignment="center"/>
                            </text-style-def>
                        </title>
'''

    # Close FCPXML
    fcpxml += '''                    </spine>
                </sequence>
            </project>
        </event>
    </library>
</fcpxml>'''

    return fcpxml


def main():
    parser = argparse.ArgumentParser(description='Process WhisperKit JSON to grouped SRT/FCPXML')
    parser.add_argument('input', help='Path to WhisperKit JSON file')
    parser.add_argument('--output-dir', '-o', default=None, help='Output directory (default: same as input)')
    parser.add_argument('--format', '-f', choices=['srt', 'fcpxml', 'both'], default='both', help='Output format')
    parser.add_argument('--words-per-line', '-w', type=int, default=None, help='Max words per subtitle line (auto from style if not set)')
    parser.add_argument('--fps', type=int, default=30, help='Frames per second for FCPXML')
    parser.add_argument('--style', '-s', choices=['youtube', 'mrbeast'], default='youtube',
                        help='Subtitle style: youtube (clean, professional) or mrbeast (bold, impactful)')
    parser.add_argument('--audio-path', '-a', default=None,
                        help='Path to audio/video file for silence detection and timestamp alignment')

    args = parser.parse_args()

    # Get style config first to determine words_per_line
    style_cfg = get_style_config(args.style)
    words_per_line = args.words_per_line if args.words_per_line else style_cfg.get('words_per_line', 5)

    # Parse input
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: File not found: {input_path}")
        return 1

    # Determine output directory
    output_dir = Path(args.output_dir) if args.output_dir else input_path.parent
    output_dir = Path(os.path.expanduser(str(output_dir)))
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get base name
    base_name = input_path.stem

    # Parse and group
    print(f"Processing: {input_path} (style: {args.style}, words per line: {words_per_line})")
    words = parse_whisperkit_json(str(input_path))
    print(f"Found {len(words)} words")

    # Align timestamps to actual speech if audio path provided
    if args.audio_path:
        audio_path = os.path.expanduser(args.audio_path)
        words = align_timestamps_to_speech(words, audio_path)

    groups = group_words(words, words_per_line)
    print(f"Created {len(groups)} subtitle groups")

    # Generate outputs
    if args.format in ['srt', 'both']:
        srt_path = output_dir / f"{base_name}_grouped.srt"
        srt_content = generate_srt(groups)
        with open(srt_path, 'w', encoding='utf-8') as f:
            f.write(srt_content)
        print(f"SRT saved: {srt_path}")

    if args.format in ['fcpxml', 'both']:
        fcpxml_path = output_dir / f"{base_name}.fcpxml"
        fcpxml_content = generate_fcpxml(groups, base_name, args.fps, args.style)
        with open(fcpxml_path, 'w', encoding='utf-8') as f:
            f.write(fcpxml_content)
        print(f"FCPXML saved: {fcpxml_path} (style: {args.style})")

    return 0


if __name__ == '__main__':
    exit(main())
