# Music Lineage Explorer

Music Lineage Explorer is a Python application with a graphical user interface (GUI) that allows users to explore and manage the sampling relationships between different songs. It helps visualize how songs are connected through sampling—showing which songs a track sampled and which tracks have sampled it.

## Features

- **Search Songs:** Find songs by exact title or partial match.
- **View Lineage:** See the "Sampled from" and "Sampled in" relationships for any selected song.
- **Dataset Statistics:** View overall statistics about the dataset, including total songs and highly sampled tracks.
- **Manage Data:** Add new songs with their artist and sampling relationships directly through the GUI.
- **Data Persistence:** All data is stored locally in a `songs.json` file.

## Prerequisites

- **Python 3.x**: The application is written in Python.
- **Tkinter**: The GUI is built using `tkinter`, which is included with most standard Python installations.

## Installation

1. Clone the repository or download the source code.
2. Ensure you have `main.py` and `songs.json` in the same directory.

## Usage

1. Open your terminal or command prompt.
2. Navigate to the project directory.
3. Run the application:

   ```bash
   python main.py
   ```

4. The application window will open.
   - Use the **Search** panel on the left to find songs.
   - Click **List All Songs** to see the full dataset.
   - Select a song to view its details in the **Output** panel.
   - Use **Add Song** to contribute new entries to the dataset.

## File Structure

- `main.py`: The main entry point containing the application logic and GUI code.
- `songs.json`: A JSON file acting as the database for storing song information and relationships.

## Data Format

The `songs.json` file stores an array of song objects with the following structure:

```json
{
  "title": "Song Title",
  "artist": "Artist Name",
  "sampled_from": ["Source Song 1", "Source Song 2"],
  "sampled_in": ["Derivative Song 1"]
}
```
