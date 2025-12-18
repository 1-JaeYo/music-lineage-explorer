import json
import os
import tkinter as tk
from tkinter import ttk, messagebox

DATA_FILE = "songs.json"


# ----------------------------
# Data layer (reused logic)
# ----------------------------
def load_songs():
    if not os.path.exists(DATA_FILE):
        return []

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            return []

    # normalize
    for song in data:
        song.setdefault("title", "")
        song.setdefault("artist", "Unknown")
        song.setdefault("sampled_from", [])
        song.setdefault("sampled_in", [])
        if song["sampled_from"] is None:
            song["sampled_from"] = []
        if song["sampled_in"] is None:
            song["sampled_in"] = []
    return data


def save_songs(songs):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(songs, f, indent=2, ensure_ascii=False)


def normalize_title(s: str) -> str:
    return s.strip().lower()


def find_exact_song(songs, title):
    t = normalize_title(title)
    for song in songs:
        if normalize_title(song.get("title", "")) == t:
            return song
    return None


def find_partial_songs(songs, query):
    q = normalize_title(query)
    if not q:
        return []
    out = []
    for song in songs:
        if q in normalize_title(song.get("title", "")):
            out.append(song)
    return out


def format_song_line(song) -> str:
    return f"{song.get('title', 'Untitled')} ({song.get('artist', 'Unknown')})"


def build_stats_text(songs) -> str:
    total = len(songs)
    if total == 0:
        return "No songs in the dataset."

    sampled_from_count = sum(1 for s in songs if s.get("sampled_from"))
    sampled_in_count = sum(1 for s in songs if s.get("sampled_in"))
    highly_sampled = [s for s in songs if len(s.get("sampled_in", [])) >= 2]

    lines = []
    lines.append("Dataset statistics")
    lines.append(f"- Total songs: {total}")
    lines.append(f"- Songs that sample something: {sampled_from_count}")
    lines.append(f"- Songs that have been sampled: {sampled_in_count}")

    if highly_sampled:
        lines.append("- Highly sampled songs (sampled in 2 or more others):")
        for s in highly_sampled:
            lines.append(f"  * {s.get('title','Untitled')} ({len(s.get('sampled_in', []))} times in this dataset)")
    else:
        lines.append("- No highly sampled songs in this dataset.")

    return "\n".join(lines)


def build_lineage_text(songs, title) -> str:
    song = find_exact_song(songs, title)
    if not song:
        candidates = find_partial_songs(songs, title)
        msg = [f"No exact match found for '{title}'."]
        if candidates:
            msg.append("")
            msg.append("Closest matches:")
            for c in candidates[:15]:
                msg.append(f"- {format_song_line(c)}")
        return "\n".join(msg)

    lines = []
    lines.append("Song")
    lines.append(f"- {format_song_line(song)}")
    lines.append("")

    sampled_from = song.get("sampled_from", [])
    sampled_in = song.get("sampled_in", [])

    lines.append("Sampled from")
    if sampled_from:
        for src in sampled_from:
            src_song = find_exact_song(songs, src)
            if src_song:
                lines.append(f"- {format_song_line(src_song)}")
            else:
                lines.append(f"- {src} (not in local dataset)")
    else:
        lines.append("- none in this dataset")

    lines.append("")
    lines.append("Sampled in")
    if sampled_in:
        for dst in sampled_in:
            dst_song = find_exact_song(songs, dst)
            if dst_song:
                lines.append(f"- {format_song_line(dst_song)}")
            else:
                lines.append(f"- {dst} (not in local dataset)")
    else:
        lines.append("- none in this dataset")

    return "\n".join(lines)


# ----------------------------
# GUI
# ----------------------------
class MusicLineageGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Music Lineage Explorer")
        self.geometry("900x620")
        self.minsize(850, 580)

        self.songs = []
        self._build_ui()
        self._load_or_warn()

    def _build_ui(self):
        # Top banner
        header = ttk.Frame(self, padding=(12, 12))
        header.pack(fill="x")

        ttk.Label(header, text="Music Lineage Explorer", font=("Helvetica", 18, "bold")).pack(anchor="w")
        ttk.Label(
            header,
            text="Explore sampling relationships using a small local JSON dataset.",
        ).pack(anchor="w", pady=(4, 0))

        # Main layout: left controls, right output
        main = ttk.Frame(self, padding=(12, 8))
        main.pack(fill="both", expand=True)

        self.left = ttk.Frame(main)
        self.left.pack(side="left", fill="y", padx=(0, 12))

        self.right = ttk.Frame(main)
        self.right.pack(side="right", fill="both", expand=True)

        # Left: search controls
        search_box = ttk.LabelFrame(self.left, text="Search", padding=(10, 10))
        search_box.pack(fill="x", pady=(0, 10))

        ttk.Label(search_box, text="Title (exact or partial):").pack(anchor="w")
        self.title_var = tk.StringVar()
        self.title_entry = ttk.Entry(search_box, textvariable=self.title_var, width=34)
        self.title_entry.pack(fill="x", pady=(6, 8))
        self.title_entry.bind("<Return>", lambda e: self.on_exact_search())

        btn_row = ttk.Frame(search_box)
        btn_row.pack(fill="x")

        ttk.Button(btn_row, text="Exact Search", command=self.on_exact_search).pack(side="left", expand=True, fill="x")
        ttk.Button(btn_row, text="Find (Partial)", command=self.on_partial_find).pack(side="left", expand=True, fill="x", padx=(8, 0))

        # Left: listboxes
        lists_box = ttk.LabelFrame(self.left, text="Results / Dataset", padding=(10, 10))
        lists_box.pack(fill="both", expand=True, pady=(0, 10))

        ttk.Label(lists_box, text="Matches (click to load):").pack(anchor="w")
        self.matches_list = tk.Listbox(lists_box, height=8)
        self.matches_list.pack(fill="x", pady=(6, 10))
        self.matches_list.bind("<<ListboxSelect>>", self.on_match_click)

        ttk.Label(lists_box, text="All songs (click to load):").pack(anchor="w")
        self.all_list = tk.Listbox(lists_box, height=10)
        self.all_list.pack(fill="both", expand=True, pady=(6, 0))
        self.all_list.bind("<<ListboxSelect>>", self.on_all_click)

        # Left: actions
        actions = ttk.LabelFrame(self.left, text="Actions", padding=(10, 10))
        actions.pack(fill="x")

        ttk.Button(actions, text="List All Songs", command=self.on_list_all).pack(fill="x")
        ttk.Button(actions, text="Show Stats", command=self.on_show_stats).pack(fill="x", pady=(6, 0))
        ttk.Button(actions, text="Add Song", command=self.open_add_dialog).pack(fill="x", pady=(6, 0))
        ttk.Button(actions, text="Reload JSON", command=self._load_or_warn).pack(fill="x", pady=(6, 0))

        # Right: output panel
        out_box = ttk.LabelFrame(self.right, text="Output", padding=(10, 10))
        out_box.pack(fill="both", expand=True)

        self.output = tk.Text(out_box, wrap="word")
        self.output.pack(fill="both", expand=True)
        self.output.configure(state="disabled")

        # Status bar
        self.status = tk.StringVar(value="Ready.")
        status_bar = ttk.Label(self, textvariable=self.status, anchor="w", padding=(10, 6))
        status_bar.pack(fill="x")

    def _set_output(self, text: str):
        self.output.configure(state="normal")
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text)
        self.output.configure(state="disabled")

    def _load_or_warn(self):
        if not os.path.exists(DATA_FILE):
            self.songs = []
            self._refresh_all_list()
            self._set_output(f"Could not find {DATA_FILE}.\n\nPut songs.json in the same folder as main_gui.py, then click Reload JSON.")
            self.status.set("Missing songs.json.")
            return

        songs = load_songs()
        if songs == []:
            # Could be empty OR invalid JSON. Try to detect invalid JSON quickly.
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    json.load(f)
                # If this worked, it was just an empty list
                self.songs = []
                self._refresh_all_list()
                self._set_output("songs.json loaded, but it contains no songs.\n\nUse Add Song to populate the dataset.")
                self.status.set("Loaded empty dataset.")
            except Exception:
                self.songs = []
                self._refresh_all_list()
                self._set_output("songs.json exists but is not valid JSON.\n\nFix the JSON formatting, then click Reload JSON.")
                self.status.set("Invalid JSON.")
            return

        self.songs = songs
        self._refresh_all_list()
        self._set_output(f"Loaded {len(self.songs)} songs.\n\nType a title on the left, then use Exact Search or Find (Partial).")
        self.status.set(f"Loaded {len(self.songs)} songs.")

    def _refresh_all_list(self):
        self.all_list.delete(0, tk.END)
        for song in self.songs:
            self.all_list.insert(tk.END, format_song_line(song))

    def _refresh_matches_list(self, matches):
        self.matches_list.delete(0, tk.END)
        for song in matches:
            self.matches_list.insert(tk.END, format_song_line(song))

    # ---- Handlers ----
    def on_exact_search(self):
        title = self.title_var.get().strip()
        if not title:
            messagebox.showinfo("Missing title", "Type a song title first.")
            return
        text = build_lineage_text(self.songs, title)
        self._set_output(text)
        self.status.set("Exact search complete.")

    def on_partial_find(self):
        query = self.title_var.get().strip()
        if not query:
            messagebox.showinfo("Missing query", "Type part of a song title first.")
            return
        matches = find_partial_songs(self.songs, query)
        self._refresh_matches_list(matches)
        if not matches:
            self._set_output("No matches found.")
            self.status.set("No partial matches.")
        else:
            self._set_output("Matches loaded on the left.\n\nClick a match to view lineage, or press Exact Search if you know the full title.")
            self.status.set(f"Found {len(matches)} match(es).")

    def on_list_all(self):
        if not self.songs:
            self._set_output("No songs in the dataset.")
            self.status.set("Dataset empty.")
            return
        lines = ["All songs in dataset:"]
        for s in self.songs:
            lines.append(f"- {format_song_line(s)}")
        self._set_output("\n".join(lines))
        self.status.set("Listed all songs.")

    def on_show_stats(self):
        self._set_output(build_stats_text(self.songs))
        self.status.set("Stats displayed.")

    def on_match_click(self, event):
        sel = self.matches_list.curselection()
        if not sel:
            return
        idx = sel[0]
        label = self.matches_list.get(idx)
        title = label.split(" (")[0].strip()
        self.title_var.set(title)
        self._set_output(build_lineage_text(self.songs, title))
        self.status.set("Loaded from matches.")

    def on_all_click(self, event):
        sel = self.all_list.curselection()
        if not sel:
            return
        idx = sel[0]
        label = self.all_list.get(idx)
        title = label.split(" (")[0].strip()
        self.title_var.set(title)
        self._set_output(build_lineage_text(self.songs, title))
        self.status.set("Loaded from dataset list.")

    # ---- Add Song Dialog ----
    def open_add_dialog(self):
        if not os.path.exists(DATA_FILE):
            messagebox.showerror("Missing songs.json", "Create songs.json first (or put it in the same folder), then try again.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Add Song")
        dialog.geometry("520x360")
        dialog.transient(self)
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=(12, 12))
        frame.pack(fill="both", expand=True)

        title_var = tk.StringVar()
        artist_var = tk.StringVar()

        ttk.Label(frame, text="Title (required):").grid(row=0, column=0, sticky="w")
        ttk.Entry(frame, textvariable=title_var, width=48).grid(row=0, column=1, sticky="we", pady=4)

        ttk.Label(frame, text="Artist (optional):").grid(row=1, column=0, sticky="w")
        ttk.Entry(frame, textvariable=artist_var, width=48).grid(row=1, column=1, sticky="we", pady=4)

        ttk.Label(frame, text="Sampled from (comma-separated titles):").grid(row=2, column=0, sticky="w", pady=(10, 0))
        sampled_from_text = tk.Text(frame, height=3, wrap="word")
        sampled_from_text.grid(row=2, column=1, sticky="we", pady=(10, 0))

        ttk.Label(frame, text="Sampled in (comma-separated titles):").grid(row=3, column=0, sticky="w", pady=(10, 0))
        sampled_in_text = tk.Text(frame, height=3, wrap="word")
        sampled_in_text.grid(row=3, column=1, sticky="we", pady=(10, 0))

        frame.columnconfigure(1, weight=1)

        btns = ttk.Frame(frame)
        btns.grid(row=4, column=0, columnspan=2, sticky="e", pady=(14, 0))

        def parse_csv(text_widget: tk.Text):
            raw = text_widget.get("1.0", tk.END).strip()
            if not raw:
                return []
            parts = [p.strip() for p in raw.split(",")]
            return [p for p in parts if p]

        def on_save():
            title = title_var.get().strip()
            if not title:
                messagebox.showerror("Missing title", "Title cannot be empty.")
                return

            if find_exact_song(self.songs, title):
                messagebox.showerror("Duplicate title", "A song with that exact title already exists.")
                return

            artist = artist_var.get().strip() or "Unknown"
            sampled_from = parse_csv(sampled_from_text)
            sampled_in = parse_csv(sampled_in_text)

            new_song = {
                "title": title,
                "artist": artist,
                "sampled_from": sampled_from,
                "sampled_in": sampled_in,
            }
            self.songs.append(new_song)
            try:
                save_songs(self.songs)
            except Exception as e:
                messagebox.showerror("Save failed", f"Could not write to songs.json.\n\n{e}")
                return

            self._refresh_all_list()
            self.title_var.set(title)
            self._set_output(build_lineage_text(self.songs, title))
            self.status.set("Song added and saved.")
            dialog.destroy()

        ttk.Button(btns, text="Cancel", command=dialog.destroy).pack(side="right")
        ttk.Button(btns, text="Save Song", command=on_save).pack(side="right", padx=(0, 8))

        ttk.Label(
            frame,
            text="Tip: You can reference titles that are not in the dataset yet.\nThey will show as '(not in local dataset)' until added.",
            foreground="gray",
        ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(12, 0))


if __name__ == "__main__":
    app = MusicLineageGUI()
    print("Starting Music Lineage Explorer GUI...")
    print("Started. Close the window to exit.")
    app.mainloop()
    print("Exiting Music Lineage Explorer.")