# pymusic - Gemini Music Improviser

A lightweight Python application that improvises music algorithmically. It uses a GUI to allow users to control various musical parameters in real-time.

## Features

- **Algorithmic Improvisation**: Generates music based on selected scales and random patterns.
- **Real-time Control**: Adjust Tempo (BPM), Note Density, and Musical Scale while the music plays.
- **Multiple Scales**: Supports Major, Minor, Pentatonic, and Chromatic scales.
- **Modern Interface**: A sleek, dark-themed GUI built with `tkinter`.
- **Flexible Audio**: Supports `sounddevice` or `simpleaudio` backends.

## Installation

### Prerequisites

- Python 3.x
- `numpy`
- `tkinter` (usually bundled with Python)

### Optional Dependencies (for Audio)

To enable audio playback, install one of the following libraries:

```bash
pip install sounddevice
# OR
pip install simpleaudio
```

> [!NOTE]
> `sounddevice` is recommended for better stability and direct numpy array support.

### Setup

1.  Clone the repository:
    ```bash
    git clone [repository-url]
    cd pymusic
    ```

2.  Install dependencies:
    ```bash
    pip install numpy sounddevice
    ```

## Usage

Run the main script:

```bash
python pymusic.py
```

1.  **Select a Scale**: Choose from Major, Minor, Pentatonic, or Chromatic.
2.  **Adjust BPM**: Control the speed of the improvisation.
3.  **Adjust Density**: Control how often notes are played.
4.  **Start/Stop**: Press **START MUSIC** to begin and **STOP MUSIC** to end.

## License

This project is licensed under the MIT License. See [LICENSE.md](LICENSE.md) for details.
