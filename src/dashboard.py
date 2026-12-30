"""Offline exercise launcher and workout history. No camera access until Start."""
from datetime import date, timedelta
from pathlib import Path
import sys

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError as error:
    raise RuntimeError("Install Tk for Python 3.12 or use python -m src curl, push-up or squat.") from error

from .common.csv_logger import EXERCISES, export_summary, read_history

BG, PANEL, FIELD, EDGE = "#0c131f", "#141f2e", "#1c2a3c", "#2b3b51"
TEXT, MUTED, MINT, SELECT = "#eef4fc", "#a9bbcf", "#57e7bc", "#143836"
FONT = {"win32": "Segoe UI", "darwin": "Helvetica"}.get(sys.platform, "DejaVu Sans")
GUIDES = {
    "curl": "Show one arm from shoulder to wrist.",
    "push-up": "Show your full body from the side.",
    "squat": "Stand side-on for calibration.",
}


def font(size, bold=False):
    return (FONT, -size, "bold" if bold else "normal")


def label(parent, text, size=14, color=TEXT, bold=False, **options):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color, font=font(size, bold),
                    anchor="w", padx=0, pady=0, **options)


def button(parent, text, command, primary=False):
    return tk.Button(parent, text=text, command=command, font=font(15 if primary else 13, True),
                     relief="flat", bd=0, padx=14, pady=11 if primary else 8, cursor="hand2",
                     bg=MINT if primary else FIELD, fg=BG if primary else TEXT, disabledforeground=MUTED,
                     activebackground="#90f3d4" if primary else EDGE, activeforeground=BG if primary else TEXT,
                     highlightthickness=1, highlightbackground=parent["bg"], highlightcolor=MINT)


def card(parent):
    return tk.Frame(parent, bg=PANEL, highlightbackground=EDGE, highlightthickness=1, padx=21, pady=18)


def exercise_icon(canvas, mode):
    """Small line diagrams of the exercise choices."""
    head, lines = {
        "curl": ((18, 8), [(18, 16, 18, 38), (18, 17, 26, 30, 35, 17), (30, 14, 40, 19)]),
        "push-up": ((8, 14), [(16, 19, 41, 31, 37, 35), (16, 19, 23, 25, 16, 35), (5, 36, 42, 36)]),
        "squat": ((27, 7), [(24, 15, 12, 26, 30, 25, 24, 39, 33, 39), (24, 15, 42, 15)]),
    }[mode]
    x, y = head
    canvas.create_oval(x-4, y-4, x+4, y+4, fill=MINT, outline="")
    for line in lines:
        canvas.create_line(*line, width=3, fill=MINT, joinstyle="round", capstyle="round")


class Dashboard:
    def __init__(self, root, runner, camera=0, goal=10, save=True):
        self.root, self.runner = root, runner
        self.mode = "curl"
        self.camera, self.goal = tk.StringVar(value=str(camera)), tk.StringVar(value=str(goal))
        self.save, self.record = tk.BooleanVar(value=save), tk.BooleanVar(value=False)
        self.filtered = []
        self.options = {}
        root.title("FitVision AI  |  Workout dashboard")
        root.configure(bg=BG)
        root.minsize(960, 650)
        root.geometry(f"{min(1150, root.winfo_screenwidth()-40)}x{min(740, root.winfo_screenheight()-80)}")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        header = tk.Frame(root, bg=BG)
        header.grid(row=0, column=0, padx=28, pady=(19, 16), sticky="ew")
        logo = tk.Canvas(header, width=38, height=38, bg=MINT, highlightthickness=0)
        logo.pack(side="left", padx=(0, 11))
        logo.create_line(5, 20, 12, 20, 16, 10, 22, 28, 26, 17, 33, 17, fill=BG, width=3, joinstyle="round")
        label(header, "FitVision", 24, bold=True).pack(side="left")
        label(header, " AI", 24, MINT, True).pack(side="left")
        label(header, "   /   Workout dashboard", 14, MUTED).pack(side="left")
        label(header, date.today().strftime("%a, %d %b %Y"), 14, MUTED).pack(side="right")

        content = tk.Frame(root, bg=BG)
        content.grid(row=1, column=0, padx=28, sticky="nsew")
        content.columnconfigure(1, weight=1)
        content.rowconfigure(1, weight=1)
        setup = card(content)
        setup.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 18))
        setup.columnconfigure(0, minsize=334, weight=1)
        self.build_setup(setup)
        self.build_history(content)
        self.status = label(root, "", 13, MUTED)
        self.status.grid(row=2, column=0, sticky="ew", padx=28, pady=(11, 14))
        self.select("curl")
        self.refresh()

    def build_setup(self, setup):
        label(setup, "New workout", 21, bold=True).grid(row=0, column=0, sticky="w")
        label(setup, "Choose an exercise", 14, MUTED).grid(row=1, column=0, sticky="w", pady=(4, 9))
        for index, (mode, name) in enumerate(EXERCISES.items()):
            tile = tk.Frame(setup, bg=FIELD, highlightthickness=1, highlightcolor=MINT,
                            highlightbackground=EDGE, takefocus=1, cursor="hand2", pady=8)
            tile.grid(row=index+2, column=0, sticky="ew", pady=4)
            sketch = tk.Canvas(tile, width=46, height=44, bg=FIELD, highlightthickness=0)
            sketch.grid(row=0, column=0, rowspan=2, padx=9)
            exercise_icon(sketch, mode)
            label(tile, name, 16, bold=True).grid(row=0, column=1, sticky="sw")
            label(tile, GUIDES[mode], 12, MUTED).grid(row=1, column=1, sticky="nw", pady=(2, 0))
            tile.columnconfigure(1, weight=1)
            indicator = tk.Canvas(tile, width=20, height=20, bg=FIELD, highlightthickness=0)
            indicator.grid(row=0, column=2, rowspan=2, padx=(4, 10))
            for widget in [tile, *tile.winfo_children()]:
                widget.bind("<Button-1>", lambda _, m=mode: self.select(m))
            for key in ("<Return>", "<space>"):
                tile.bind(key, lambda _, m=mode: self.select(m))
            self.options[mode] = (tile, indicator)

        counters = tk.Frame(setup, bg=PANEL)
        counters.grid(row=5, column=0, sticky="ew", pady=(14, 8))
        for col, (name, variable) in enumerate([("Rep target", self.goal), ("Camera index", self.camera)]):
            counters.columnconfigure(col, weight=1, uniform="inputs")
            pad = (0, 8) if not col else (8, 0)
            label(counters, name, 13, MUTED, True).grid(row=0, column=col, sticky="w", padx=pad)
            control = tk.Spinbox(counters, from_=0, to=999, width=7, textvariable=variable, font=font(17, True),
                                 bg=FIELD, fg=TEXT, buttonbackground=EDGE, relief="flat", bd=6,
                                 insertbackground=TEXT, highlightcolor=MINT, highlightthickness=1,
                                 highlightbackground=EDGE)
            control.grid(row=1, column=col, sticky="ew", padx=pad, pady=(5, 0))
        label(setup, "Use 0 for no target or the default camera.", 12, MUTED).grid(row=6, column=0, sticky="w")
        for row, (title, variable) in enumerate([("Save rep history locally", self.save),
                                                 ("Record squat video", self.record)], 7):
            box = tk.Checkbutton(setup, text=title, variable=variable, font=font(14), fg=TEXT, bg=PANEL,
                                 selectcolor=FIELD, activebackground=PANEL, activeforeground=MINT,
                                 disabledforeground="#8496aa", highlightthickness=0, cursor="hand2")
            box.grid(row=row, column=0, sticky="w", pady=(12 if row == 7 else 2, 0))
            if variable is self.record:
                self.video = box
        setup.rowconfigure(9, weight=1)
        self.start_button = button(setup, "Start workout", self.start, primary=True)
        self.start_button.grid(row=10, column=0, sticky="ew", pady=(8, 9))
        label(setup, "Space to pause    /    Q to finish", 13, MUTED).grid(row=11, column=0)

    def select(self, exercise):
        self.mode = exercise
        for mode, (tile, dot) in self.options.items():
            selected = mode == exercise
            background = SELECT if selected else FIELD
            for widget in [tile, *tile.winfo_children()]:
                widget.configure(bg=background)
            tile.configure(highlightbackground=MINT if selected else EDGE)
            dot.delete("all")
            dot.create_oval(2, 2, 17, 17, outline=MINT if selected else MUTED, width=2)
            if selected:
                dot.create_oval(6, 6, 13, 13, outline="", fill=MINT)
        if exercise != "squat":
            self.record.set(False)
        self.video.configure(state="normal" if exercise == "squat" else "disabled")

    def build_history(self, parent):
        summary = card(parent)
        summary.grid(row=0, column=1, sticky="ew", pady=(0, 16))
        top = tk.Frame(summary, bg=PANEL)
        top.pack(fill="x")
        label(top, "Last 7 days", 19, bold=True).pack(side="left")
        self.totals = label(top, "", 15, MINT, True)
        self.totals.pack(side="right")
        self.chart = tk.Canvas(summary, bg=PANEL, height=144, width=100, highlightthickness=0)
        self.chart.pack(fill="x", pady=(6, 0))
        self.chart.bind("<Configure>", lambda _: self.plot())

        history = card(parent)
        history.grid(row=1, column=1, sticky="nsew")
        history.columnconfigure(0, weight=1)
        history.rowconfigure(1, weight=1)
        bar = tk.Frame(history, bg=PANEL)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        self.heading = label(bar, "Saved sets", 19, bold=True)
        self.heading.pack(side="left")
        self.report = button(bar, "Export CSV", self.export)
        self.report.pack(side="right")
        self.filter = ttk.Combobox(bar, values=("All exercises", *EXERCISES.values()), width=13,
                                   state="readonly", font=font(13))
        self.filter.current(0)
        self.filter.pack(side="right", padx=10)
        self.filter.bind("<<ComboboxSelected>>", lambda _: self.refresh())
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=FIELD, foreground=TEXT, arrowcolor=MINT,
                        background=FIELD, bordercolor=EDGE, lightcolor=EDGE, darkcolor=EDGE, padding=6)
        style.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", TEXT)],
                  selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", TEXT)])
        style.configure("Treeview", lightcolor=PANEL, darkcolor=PANEL, bordercolor=PANEL, font=font(13), background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                        rowheight=35, borderwidth=0, relief="flat")
        style.configure("Treeview.Heading", font=font(12, True), background=FIELD, foreground=MUTED,
                        borderwidth=0, padding=(2, 7))
        style.map("Treeview.Heading", background=[("active", FIELD)])
        style.map("Treeview", background=[("selected", SELECT)], foreground=[("selected", MINT)])
        style.configure("Vertical.TScrollbar", troughcolor=PANEL, background=EDGE, arrowcolor=TEXT,
                        bordercolor=PANEL, darkcolor=EDGE, lightcolor=EDGE, width=13)
        columns = {"Started": 142, "Exercise": 94, "Reps": 48, "Goal": 44, "To last rep": 85}
        style.map("Vertical.TScrollbar", background=[("disabled", PANEL), ("active", MUTED)])
        self.table = ttk.Treeview(history, columns=list(columns), show="headings", height=3)
        for key, width in columns.items():
            self.table.heading(key, text=key, anchor="center")
            self.table.column(key, width=width, minwidth=width, anchor="center")
        scroll = ttk.Scrollbar(history, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.grid(row=1, column=0, sticky="nsew")
        scroll.grid(row=1, column=1, sticky="ns")
        self.blank = label(history, "", 14, MUTED, justify="center")
        self.note = label(history, "", 12, MUTED)
        self.note.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(9, 0))

    def refresh(self):
        history, skipped = read_history()
        selected = self.filter.get()
        self.filtered = [s for s in history if selected in ("All exercises", EXERCISES[s.exercise])]
        self.heading.configure(text=f"Saved sets  ({len(self.filtered)})")
        self.table.delete(*self.table.get_children())
        for item in self.filtered:
            duration = "—" if item.seconds is None else f"{item.seconds//60:02}:{item.seconds%60:02}"
            self.table.insert("", "end", values=(item.started.strftime("%d %b %y, %H:%M"),
                              EXERCISES[item.exercise], item.reps, item.goal or "—", duration))
        self.report.configure(state="normal" if self.filtered else "disabled")
        if self.filtered:
            self.blank.place_forget()
        else:
            self.blank.configure(text="No sets for this exercise." if history else
                                 "Your first completed rep will appear here.\nFinish the workout to see its log.")
            self.blank.place(in_=self.table, relx=.5, rely=.58, anchor="center")
        self.note.configure(text="All dates  /  Time to last rep (mm:ss) excludes pauses.")
        self.status.configure(text="Local data only  /  The camera opens when you start a workout." if not skipped
                              else f"Skipped {skipped} unreadable workout file(s). Check data/workout_logs.")
        self.plot()

    def plot(self):
        canvas = self.chart
        canvas.delete("all")
        days = [date.today() - timedelta(days=i) for i in range(6, -1, -1)]
        totals = dict.fromkeys(days, 0)
        sets = 0
        for item in self.filtered:
            day = item.started.date()
            if day in totals:
                totals[day] += item.reps
                sets += 1
        reps = sum(totals.values())
        self.totals.configure(text=f"{sets} set{'s' if sets != 1 else ''}   /   {reps} rep{'s' if reps != 1 else ''}")
        peak = max(totals.values()) or 1
        spacing = canvas.winfo_width() / 7
        half = min(20, spacing * .24)
        for i, (day, count) in enumerate(totals.items()):
            x = (i + .5) * spacing
            top = 109 - 79 * count / peak
            canvas.create_rectangle(x-half, 109, x+half, 112, outline="", fill=EDGE)
            if count:
                canvas.create_rectangle(x-half, top, x+half, 112, outline="", fill=MINT if i == 6 else "#5398da")
            canvas.create_text(x, top-13, text=str(count), fill=TEXT if count else MUTED, font=font(13, True))
            canvas.create_text(x, 132, text="Today" if i == 6 else day.strftime("%a"),
                               fill=MINT if i == 6 else MUTED, font=font(12))

    def start(self):
        try:
            goal, camera = int(self.goal.get()), int(self.camera.get())
            if not 0 <= goal <= 999 or not 0 <= camera <= 999:
                raise ValueError
        except ValueError:
            messagebox.showerror("Workout settings", "Enter a whole number from 0 to 999 for both settings.", parent=self.root)
            return
        self.root.withdraw()
        self.root.update_idletasks()
        try:
            result = self.runner(self.mode, camera, goal=goal, save=self.save.get(), record=self.record.get())
        except (OSError, ImportError, RuntimeError, ValueError) as error:
            result = f"Workout stopped. {error}"
        finally:
            self.root.deiconify()
            self.record.set(False)
            if self.filter.get() not in ("All exercises", EXERCISES[self.mode]):
                self.filter.current(0)
            self.refresh()
        self.status.configure(text=result, wraplength=self.root.winfo_width()-60)

    def export(self):
        path = filedialog.asksaveasfilename(parent=self.root, title="Export visible sets", initialdir=str(Path.home()),
                                            initialfile=f"FitVision_{date.today()}.csv", defaultextension=".csv",
                                            filetypes=[("CSV", "*.csv")], confirmoverwrite=False)
        if not path:
            return
        try:
            export_summary(path, self.filtered)
        except FileExistsError:
            messagebox.showerror("Choose a new name", "That file already exists. Choose another filename.", parent=self.root)
        except OSError as error:
            messagebox.showerror("Could not export", str(error), parent=self.root)
        else:
            self.status.configure(text=f"Exported {len(self.filtered)} set(s) to {Path(path).name}.")


def launch(runner, camera=0, goal=10, save=True):
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise RuntimeError("A desktop with Python Tk support is required for the dashboard.") from error
    Dashboard(root, runner, camera, goal, save)
    root.mainloop()
