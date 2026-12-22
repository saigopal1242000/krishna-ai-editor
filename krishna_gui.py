"""Experimental desktop interface. Run python krishna_gui.py from repository."""
import queue
import json
import tempfile
import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

CLI = Path(__file__).with_name("krishna.py")

def main():
    root = tk.Tk()
    root.title("KRISHNA AI EDITOR — Experimental prototype")
    root.geometry("760x650")
    sources = []
    preview = None
    reference = tk.StringVar(value="")
    busy = False
    events = queue.Queue()
    status = tk.StringVar(value="Import local footage to begin")
    duration = tk.StringVar(value="10")
    ttk.Label(root, text="KRISHNA AI EDITOR", font=("TkDefaultFont", 20)).pack(pady=12)
    clips = tk.Listbox(root, height=7)
    clips.pack(fill="both", padx=16)
    def invalidate(*_):
        nonlocal preview
        preview = None
        status.set("Settings changed; generate a new preview")
    def choose():
        if busy:
            return
        for path in filedialog.askopenfilenames(filetypes=[("Video", "*.mp4 *.mov *.mkv"), ("All files", "*")]):
            invalidate()
            sources.append(path)
            clips.insert(tk.END, path)
    def run(args, callback):
        nonlocal busy
        if busy:
            return
        busy = True
        status.set("Processing…")
        def worker():
            try:
                result = subprocess.run([sys.executable, str(CLI), *args], capture_output=True, text=True, timeout=1800)
                events.put((result.returncode, result.stderr[-2000:], callback))
            except Exception as exc:
                events.put((1, str(exc), callback))
        threading.Thread(target=worker, daemon=True).start()
    def poll():
        nonlocal busy
        try:
            code, error, callback = events.get_nowait()
            busy = False
            if code:
                status.set("Operation failed")
                messagebox.showerror("Krishna", error or "Command failed")
            else:
                callback()
        except queue.Empty:
            pass
        root.after(150, poll)
    def save_project():
        if busy:
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Krishna project", "*.json")])
        if not path:
            return
        try:
            target = Path(path)
            if target.exists():
                raise ValueError("Choose a new project filename to preserve existing versions")
            with tempfile.TemporaryDirectory(dir=target.parent) as directory:
                staged = Path(directory) / "project.json"
                staged.write_text(json.dumps({"version":1,"sources":sources,"reference":reference.get(),"duration":duration.get()},indent=2),encoding="utf-8")
                os.link(staged,target)
            status.set("Project saved: " + path)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Krishna",str(exc))
    def load_project():
        nonlocal preview
        if busy:
            return
        path = filedialog.askopenfilename(filetypes=[("Krishna project","*.json")])
        if not path:
            return
        try:
            if Path(path).stat().st_size > 1024*1024:
                raise ValueError("Project file too large")
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(data,dict) or data.get("version") != 1:
                raise ValueError("Unsupported project format")
            items, ref, seconds = data.get("sources"), data.get("reference"), data.get("duration")
            if not isinstance(items,list) or not all(isinstance(q,str) and Path(q).is_absolute() and Path(q).is_file() for q in items):
                raise ValueError("Project contains missing or invalid footage")
            if not isinstance(ref,str) or (ref and not (Path(ref).is_absolute() and Path(ref).is_file())):
                raise ValueError("Missing or invalid reference")
            if not isinstance(seconds,str) or not 0 < float(seconds) <= 3600:
                raise ValueError("Invalid duration")
            sources[:] = items
            clips.delete(0,tk.END)
            for item in items:
                clips.insert(tk.END,item)
            reference.set(ref)
            duration.set(seconds)
            preview = None
            status.set("Project loaded; generate a new preview")
        except (OSError, ValueError, TypeError) as exc:
            messagebox.showerror("Krishna",str(exc))
    def choose_reference():
        if not busy:
            path = filedialog.askopenfilename(filetypes=[("Video", "*.mp4 *.mov *.mkv"), ("All files", "*")])
            if path:
                reference.set(path)
    def play():
        if busy or not preview:
            return
        try:
            if sys.platform == "win32":
                os.startfile(preview)
            else:
                launcher = "open" if sys.platform == "darwin" else "xdg-open"
                if not shutil.which(launcher):
                    raise RuntimeError("No supported local video player launcher")
                subprocess.Popen([launcher, preview])
        except (OSError, RuntimeError) as exc:
            messagebox.showerror("Krishna", str(exc))
    def generate():
        nonlocal preview
        if busy or not sources:
            return
        output = filedialog.asksaveasfilename(defaultextension=".mp4")
        if not output:
            return
        preview = None
        settings = (tuple(sources), reference.get(), duration.get())
        def done():
            nonlocal preview
            if settings != (tuple(sources), reference.get(), duration.get()):
                status.set("Settings changed during rendering; generate a new preview")
                return
            preview = output
            status.set("Preview ready: " + output)
        args = ["auto-preview", output, *sources, "--duration", duration.get(), "--quality-aware"]
        if reference.get():
            args.extend(["--reference", reference.get()])
        run(args, done)
    def approve():
        if busy or not preview:
            return
        if messagebox.askyesno("Explicit approval", "Have you watched and approved this exact preview?\n" + preview):
            run(["approve", preview, "--confirm", "APPROVE"], lambda: status.set("Preview approved"))
    def export():
        if busy or not preview:
            return
        output = filedialog.asksaveasfilename(defaultextension=".mp4")
        if output:
            run(["export", preview, output], lambda: status.set("Export complete: " + output))
    project_bar = ttk.Frame(root)
    project_bar.pack()
    ttk.Button(project_bar,text="Save project",command=save_project).pack(side="left")
    ttk.Button(project_bar,text="Open project",command=load_project).pack(side="left")
    ttk.Button(root, text="Import footage", command=choose).pack(pady=6)
    ttk.Button(root, text="Import reference video", command=choose_reference).pack()
    ttk.Label(root, textvariable=reference, wraplength=680).pack()
    ttk.Button(root, text="Clear reference", command=lambda: reference.set("") if not busy else None).pack()
    ttk.Label(root, text="Preview duration (seconds)").pack()
    ttk.Entry(root, textvariable=duration).pack()
    ttk.Button(root, text="Generate preview", command=generate).pack(pady=6)
    ttk.Button(root, text="Watch preview in local player", command=play).pack()
    ttk.Label(root, text="Watch the generated MP4 before approving.").pack()
    ttk.Button(root, text="Approve exact preview", command=approve).pack(pady=6)
    ttk.Button(root, text="Export approved preview", command=export).pack()
    ttk.Label(root, textvariable=status, wraplength=680).pack(pady=12)
    reference.trace_add("write", invalidate)
    duration.trace_add("write", invalidate)
    root.after(150, poll)
    root.mainloop()

if __name__ == "__main__":
    main()
