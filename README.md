# Subtitles Generator for Claude Code

Generuj napisy do filmów (SRT + FCPXML dla Final Cut Pro) używając lokalnego modelu WhisperKit i Claude Code.

## Wymagania

- **macOS z Apple Silicon** (M1/M2/M3/M4) - WhisperKit używa Apple Neural Engine
- **Claude Code** - [instalacja](https://docs.anthropic.com/en/docs/claude-code)
- **Homebrew** - do instalacji zależności

## Instalacja

### 1. Zainstaluj zależności systemowe

```bash
brew install whisperkit-cli ffmpeg
```

> Przy pierwszym użyciu WhisperKit pobierze model `large-v3` (~1.5GB)

### 2. Sklonuj repo

```bash
git clone https://github.com/TWOJ-USERNAME/subtitles-claude.git
cd subtitles-claude
```

### 3. Gotowe!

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

1. WhisperKit transkrybuje audio lokalnie (na Apple Neural Engine)
2. Skrypt Python grupuje słowa w czytelne napisy
3. Generuje FCPXML kompatybilny z Final Cut Pro

Wszystko działa offline - żadne dane nie są wysyłane do chmury.

## Troubleshooting

**"whisperkit-cli: command not found"**
```bash
brew install whisperkit-cli
```

**"ffmpeg: command not found"**
```bash
brew install ffmpeg
```

**Napisy są przesunięte w czasie**
Skrypt automatycznie wykrywa ciszę na początku/końcu i koryguje timestampy. Jeśli problem się powtarza - otwórz issue.

## Licencja

MIT
