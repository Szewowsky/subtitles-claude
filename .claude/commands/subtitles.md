# Subtitles Command

Generuje napisy do filmów (SRT + FCPXML dla Final Cut Pro) używając lokalnego modelu WhisperKit.

## Wymagania

- `whisperkit-cli` (brew install whisperkit-cli)
- Python 3.x (dla procesora SRT)

## Workflow:

1. **Zapytaj użytkownika o dane:**
   - Ścieżka do pliku wideo/audio (użytkownik może przeciągnąć plik)
   - Język (domyślnie: `pl`)
   - Folder zapisu (domyślnie: `~/Downloads/`)

2. **Wyciągnij audio (jeśli wideo):**
   - Dla plików wideo (.mp4, .mov, .mkv) wyciągnij najpierw audio:
   ```bash
   ffmpeg -i [input] -vn -acodec pcm_s16le -ar 16000 -ac 1 /tmp/audio_temp.wav
   ```

3. **Uruchom transkrypcję (do /tmp/):**
   ```bash
   whisperkit-cli transcribe \
     --model large-v3 \
     --audio-path [ścieżka_audio] \
     --language [język] \
     --word-timestamps \
     --report \
     --report-path /tmp/
   ```
   - Timeout: 300000ms (5 minut)
   - Model `large-v3` zostanie pobrany przy pierwszym użyciu (~1.5GB)

4. **Przetwórz na zgrupowane napisy (do ~/Downloads/):**
   ```bash
   python3 .claude/scripts/srt-processor.py /tmp/[nazwa].json \
     --output-dir ~/Downloads \
     --format both \
     --audio-path [oryginalne_wideo]
   ```
   - `--audio-path` wykrywa ciszę na początku/końcu i koryguje timestampy (WhisperKit bug fix)

5. **Cleanup i pokaż wynik:**
   - Usuń tymczasowe pliki: `rm /tmp/[nazwa].json /tmp/[nazwa].srt /tmp/[nazwa_audio].wav`
   - Pokaż tylko finalne pliki w ~/Downloads/
   - Instrukcja importu do Final Cut Pro

## Parametry whisperkit-cli:

- `--model large-v3` - model Whisper (możliwe: tiny, base, small, medium, large-v3)
- `--language pl` - język audio (pl, en, de, etc.)
- `--word-timestamps` - timestampy dla każdego słowa
- `--report` - generuje JSON z pełnymi danymi
- `--report-path` - folder na plik JSON i SRT

## Pliki wyjściowe (w ~/Downloads/):

1. **[nazwa].fcpxml** - **FCPXML dla Final Cut Pro** (napisy jako edytowalne Titles) ← GŁÓWNY
2. **[nazwa]_grouped.srt** - **zgrupowany SRT** (5-6 słów na linię) ← backup

## Import do Final Cut Pro:

### Opcja 1: SRT (napisy zamknięte)
1. File → Import → Captions
2. Wybierz plik `*_grouped.srt`
3. Napisy pojawią się w timeline jako Captions

### Opcja 2: FCPXML (edytowalne Titles) - ZALECANE
1. File → Import → XML
2. Wybierz plik `*.fcpxml`
3. Każdy napis to osobny Title clip - możesz edytować font, kolor, animacje

## Po wygenerowaniu ZAWSZE pokaż:

```
## Gotowe!

**Pliki zapisane w ~/Downloads/:**
- [nazwa].fcpxml ← do Final Cut Pro
- [nazwa]_grouped.srt ← backup

**Import do Final Cut Pro:**
1. Otwórz FCP → File → Import → XML
2. Wybierz plik: ~/Downloads/[nazwa].fcpxml
3. Napisy pojawią się jako osobne Title clips
4. Przeciągnij je na warstwę nad wideo
5. Możesz edytować font, kolor, pozycję każdego napisu
```

## Przykład użycia:

```
User: Zrób napisy do intro mojego filmu
Assistant:
1. Pyta o ścieżkę do pliku (przeciągnij plik)
2. Wyciąga audio jeśli to wideo
3. Uruchamia whisperkit-cli z --word-timestamps (do /tmp/)
4. Przetwarza JSON na zgrupowany SRT i FCPXML (do ~/Downloads/)
5. Usuwa pliki tymczasowe z /tmp/
6. Pokazuje lokalizację plików + instrukcję importu FCP
```

## Opcje zaawansowane:

Można zapytać użytkownika o:
- `--words-per-line` - ile słów na linię (domyślnie 3)
- `--fps` - klatki na sekundę dla FCPXML (domyślnie 30)
- `--model` - mniejszy/szybszy model (tiny, base, small)

## Styl napisów:

- **Font:** Helvetica Neue Bold 80pt
- **Format:** ALL CAPS, biały tekst
- **Pozycja:** dół ekranu
- **Tip:** Outline/shadow dodaj ręcznie w FCP (Select All → Inspector → Text → Outline)

## Uwagi:

- Pierwsze uruchomienie pobiera model (~1.5GB dla large-v3)
- WhisperKit wykorzystuje Apple Neural Engine - bardzo szybkie na M1/M2/M3
- Pliki FCPXML pozwalają na pełną personalizację fontów w FCP
- Dla długich filmów rozważ mniejszy model (medium/small) dla szybszości
- **Korekcja timestampów:** Skrypt automatycznie naprawia 2 znane bugi WhisperKit:
  1. Cisza na początku - napisy zaczynają się gdy pada pierwsze słowo
  2. Błędne timestampy na końcu - naprawia gdy timestamp > długość audio
