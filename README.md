# Subtitles Generator for Claude Code

Generuj napisy do filmów (SRT + FCPXML dla Final Cut Pro) używając lokalnego modelu WhisperKit i Claude Code.

**100% lokalne przetwarzanie** - żadne dane nie opuszczają Twojego komputera.

## Wymagania systemowe

| Wymaganie | Minimum | Zalecane |
|-----------|---------|----------|
| **System** | macOS 14+ (Sonoma) | macOS 15 (Sequoia) |
| **Procesor** | Apple M1 | Apple M2/M3/M4 |
| **RAM** | 8 GB | 16 GB+ |
| **Dysk** | ~3 GB wolnego miejsca | SSD |

> WhisperKit wykorzystuje **Apple Neural Engine** - dedykowany chip AI w procesorach Apple Silicon. Dlatego działa tylko na Macach z M1/M2/M3/M4.

## Wymagane oprogramowanie

- **[Claude Code](https://docs.anthropic.com/en/docs/claude-code)** - CLI od Anthropic (wymaga subskrypcji Claude Pro/Max/Team)
- **[Homebrew](https://brew.sh/)** - package manager dla macOS
- **Python 3.x** - preinstalowany na macOS

## O lokalnych modelach AI

Projekt używa **WhisperKit** - zoptymalizowanej wersji OpenAI Whisper dla Apple Silicon.

### Dostępne modele

| Model | Rozmiar | Jakość | Szybkość | Użycie |
|-------|---------|--------|----------|--------|
| `tiny` | ~75 MB | Niska | Bardzo szybki | Testy |
| `base` | ~140 MB | Podstawowa | Szybki | Drafty |
| `small` | ~460 MB | Dobra | Średni | Krótkie filmy |
| `medium` | ~1.5 GB | Bardzo dobra | Wolniejszy | Standardowe użycie |
| `large-v3` | ~3 GB | Najlepsza | Najwolniejszy | **Domyślny** - produkcja |

Model jest pobierany automatycznie przy pierwszym użyciu i cachowany w `~/.cache/whisperkit/`.

### Prywatność

- Transkrypcja działa **całkowicie offline**
- Audio nie jest wysyłane do żadnego API
- Modele działają lokalnie na Apple Neural Engine
- Jedyne połączenie z internetem: Claude Code (do interpretacji komend)

## Instalacja

### 1. Zainstaluj zależności

```bash
brew install whisperkit-cli ffmpeg
```

### 2. Sklonuj repo

```bash
git clone https://github.com/Szewowsky/subtitles-claude.git
cd subtitles-claude
```

### 3. Gotowe!

Przy pierwszym użyciu WhisperKit pobierze model `large-v3` (~3 GB).

## Użycie

Uruchom Claude Code w folderze projektu:

```bash
claude
```

Następnie użyj komendy:

```
/subtitles
```

Claude zapyta o:
- Ścieżkę do pliku wideo (możesz przeciągnąć plik do terminala)
- Język (domyślnie: `pl`)
- Folder zapisu (domyślnie: `~/Downloads/`)

## Co dostajesz

1. **`nazwa.fcpxml`** - do importu w Final Cut Pro (File → Import → XML)
2. **`nazwa_grouped.srt`** - standardowy plik napisów (backup)

Napisy są automatycznie:
- Grupowane po 3-6 słów na linię
- Formatowane jako CAPS (styl YouTube)
- Pozycjonowane na dole ekranu

## Import do Final Cut Pro

1. File → Import → XML
2. Wybierz plik `.fcpxml`
3. Napisy pojawią się jako osobne Title clips
4. Przeciągnij na warstwę nad wideo
5. Dostosuj font/kolor/animacje w Inspector

## Opcje zaawansowane

Możesz poprosić Claude o:
- Inny model (`--model small` dla szybszości)
- Więcej słów na linię (`--words-per-line 5`)
- Inny FPS (`--fps 24`)

## Jak to działa

```
Wideo → [ffmpeg] → Audio WAV → [WhisperKit] → JSON z timestampami
                                                      ↓
                                              [srt-processor.py]
                                                      ↓
                                            SRT + FCPXML output
```

1. **ffmpeg** wyciąga ścieżkę audio z wideo
2. **WhisperKit** transkrybuje lokalnie na Apple Neural Engine
3. **srt-processor.py** grupuje słowa i generuje pliki wyjściowe

## Troubleshooting

**"whisperkit-cli: command not found"**
```bash
brew install whisperkit-cli
```

**"ffmpeg: command not found"**
```bash
brew install ffmpeg
```

**Transkrypcja jest wolna**
Użyj mniejszego modelu: poproś Claude o `--model small` lub `--model medium`

**Napisy są przesunięte w czasie**
Skrypt automatycznie wykrywa ciszę na początku/końcu i koryguje timestampy. Jeśli problem się powtarza - otwórz issue.

**Model się nie pobiera**
Sprawdź połączenie z internetem. Modele są pobierane z Hugging Face.

## Licencja

MIT

## Autor

[Robert Szewczyk](https://github.com/Szewowsky) - więcej o AI i automatyzacji na moim [YouTube](https://youtube.com/@robertszewczyk).
