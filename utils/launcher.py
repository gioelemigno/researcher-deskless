import tkinter as tk
import subprocess
import threading
import json
import os
import signal

APPS_DIR = "/opt/launcher/apps"


def load_apps():
    apps = []
    if not os.path.exists(APPS_DIR):
        return apps
    # APPS holds the apps of the profile being run; each app registers as <app>.json
    enabled = os.environ["APPS"].split() if "APPS" in os.environ else None
    for f in sorted(os.listdir(APPS_DIR)):
        if f.endswith(".json") and (enabled is None or f[:-len(".json")] in enabled):
            with open(os.path.join(APPS_DIR, f)) as fh:
                apps.append(json.load(fh))
    return apps


class LogWindow(tk.Toplevel):
    """A terminal-style output window for a single app.

    It is created on demand (when the user clicks "Logs") and populated
    from the in-memory buffer held by the Launcher.  If the user closes
    it and reopens it, the same buffer is replayed from scratch so no
    output is ever lost.
    """

    def __init__(self, parent, app_name, app_color):
        super().__init__(parent)
        self.title(f"{app_name} — output")
        self.configure(bg="#1e1e2e")
        self.geometry("720x420")
        self.resizable(True, True)
        self._build_ui(app_name, app_color)

    def _build_ui(self, app_name, app_color):
        # Header bar
        header = tk.Frame(self, bg="#181825", pady=8, padx=14)
        header.pack(fill=tk.X)

        tk.Label(header, text="●", bg="#181825", fg=app_color,
                 font=("monospace", 10)).pack(side=tk.LEFT)

        tk.Label(header, text=f"  {app_name}", bg="#181825", fg="#cdd6f4",
                 font=("monospace", 10, "bold")).pack(side=tk.LEFT)

        tk.Button(
            header, text="Clear", bg="#313244", fg="#6c7086",
            font=("monospace", 8), relief=tk.FLAT, padx=8, pady=2,
            cursor="hand2", command=self.clear,
        ).pack(side=tk.RIGHT)

        # Terminal text area
        text_frame = tk.Frame(self, bg="#1e1e2e")
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(6, 10))

        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.text = tk.Text(
            text_frame,
            bg="#11111b",
            fg="#cdd6f4",
            font=("monospace", 10),
            relief=tk.FLAT,
            wrap=tk.WORD,
            state=tk.DISABLED,
            yscrollcommand=scrollbar.set,
            insertbackground="#cdd6f4",
            selectbackground="#45475a",
            padx=8,
            pady=6,
            spacing1=1,
        )
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.text.yview)

        # Color tags
        self.text.tag_config("stderr", foreground="#f38ba8")
        self.text.tag_config("stdout", foreground="#cdd6f4")
        self.text.tag_config("meta",   foreground="#6c7086", font=("monospace", 9))

    def append(self, line, stream="stdout"):
        """Append one line; must be called from the main thread."""
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, line, stream)
        self.text.see(tk.END)
        self.text.config(state=tk.DISABLED)

    def load_buffer(self, buffer):
        """Bulk-insert all buffered (line, stream) entries at once."""
        self.text.config(state=tk.NORMAL)
        for line, stream in buffer:
            self.text.insert(tk.END, line, stream)
        self.text.see(tk.END)
        self.text.config(state=tk.DISABLED)

    def clear(self):
        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.config(state=tk.DISABLED)


class Launcher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("researcher-deskless")
        self.resizable(False, False)
        self.configure(bg="#1e1e2e")
        self.processes   = {}   # name -> Popen
        self.log_buffers = {}   # name -> list[(line, stream)]  ← source of truth
        self.log_windows = {}   # name -> LogWindow | None (display only)
        self.app_menus   = {}   # name -> tk.Menu (popup attached to ≡ button)
        self.apps = load_apps()
        self._build_ui()

    def _build_ui(self):
        tk.Label(
            self,
            text="researcher-deskless",
            bg="#1e1e2e",
            fg="#cdd6f4",
            font=("sans-serif", 14, "bold"),
            pady=16,
        ).pack()

        tk.Label(
            self,
            text="Launch your research tools",
            bg="#1e1e2e",
            fg="#6c7086",
            font=("sans-serif", 9),
        ).pack()

        btn_frame = tk.Frame(self, bg="#1e1e2e", pady=20, padx=30)
        btn_frame.pack()

        self.buttons       = {}
        self.status_labels = {}

        for app in self.apps:
            name = app["name"]

            # Each app starts with an empty buffer
            self.log_buffers[name] = []

            frame = tk.Frame(btn_frame, bg="#313244", padx=16, pady=16)
            frame.pack(side=tk.LEFT, padx=10)

            tk.Label(
                frame,
                text=name,
                bg="#313244",
                fg="#cdd6f4",
                font=("sans-serif", 11, "bold"),
            ).pack()

            status = tk.Label(
                frame,
                text="not running",
                bg="#313244",
                fg="#6c7086",
                font=("sans-serif", 8),
            )
            status.pack(pady=(4, 8))
            self.status_labels[name] = status

            launch_btn = tk.Button(
                frame,
                text="Launch",
                bg=app["color"],
                fg="white",
                font=("sans-serif", 9, "bold"),
                relief=tk.FLAT,
                padx=12,
                pady=6,
                cursor="hand2",
                command=lambda a=app: self._launch(a),
            )
            launch_btn.pack()
            self.buttons[name] = launch_btn

            # ≡ menu button — opens a popup with Logs / Stop / Kill.
            # Using tk.Menu + post() gives a native dropdown that auto-dismisses.
            menu = tk.Menu(
                self,
                tearoff=0,
                bg="#313244",
                fg="#cdd6f4",
                activebackground="#45475a",
                activeforeground="#cdd6f4",
                relief=tk.FLAT,
                bd=0,
            )
            menu.add_command(
                label="  Logs",
                command=lambda a=app: self._open_logs(a),
            )
            menu.add_separator()
            menu.add_command(
                label="  Stop",
                foreground="#f9e2af",
                activeforeground="#f9e2af",
                command=lambda a=app: self._stop(a),
            )
            menu.add_command(
                label="  Kill",
                foreground="#f38ba8",
                activeforeground="#f38ba8",
                command=lambda a=app: self._kill(a),
            )
            # Refresh the enabled/disabled state of Stop and Kill just before
            # the menu becomes visible, so they always reflect the live state.
            menu.config(postcommand=lambda n=name: self._update_menu(n))
            self.app_menus[name] = menu

            menu_btn = tk.Button(
                frame,
                text="≡",
                bg="#45475a",
                fg="#cdd6f4",
                font=("sans-serif", 11),
                relief=tk.FLAT,
                padx=8,
                pady=2,
                cursor="hand2",
            )
            menu_btn.pack(pady=(6, 0))
            menu_btn.bind("<Button-1>", lambda e, m=menu: self._popup_menu_event(m, e))

        tk.Label(
            self,
            text="Close this window to exit all apps",
            bg="#1e1e2e",
            fg="#45475a",
            font=("sans-serif", 8),
            pady=12,
        ).pack()

    # ------------------------------------------------------------------
    # Log window management
    # ------------------------------------------------------------------

    def _open_logs(self, app):
        """Open (or focus) the log window for this app.

        The window is created fresh each time the user requests it.
        All past output is replayed from the in-memory buffer, so
        nothing is ever lost even if the window was closed before.
        """
        name = app["name"]
        win  = self.log_windows.get(name)

        # If the window is already open, just bring it forward
        if win is not None:
            try:
                win.lift()
                win.focus_force()
                return
            except tk.TclError:
                pass  # window was destroyed by the user — recreate it below

        # Create a fresh window and populate it from the buffer
        win = LogWindow(self, name, app["color"])
        win.load_buffer(self.log_buffers[name])
        self.log_windows[name] = win

    def _live_append(self, app, line, stream):
        """Push one new line into the buffer and, if the window is open, into it too."""
        name = app["name"]

        # The buffer is the persistent record — always append here
        self.log_buffers[name].append((line, stream))

        # Forward to the window only if it currently exists
        win = self.log_windows.get(name)
        if win is not None:
            try:
                win.append(line, stream)
            except tk.TclError:
                # Window was closed between the check and the write — that's fine
                self.log_windows[name] = None

    # ------------------------------------------------------------------
    # Launch / process management
    # ------------------------------------------------------------------

    def _launch(self, app):
        name = app["name"]
        if name in self.processes and self.processes[name].poll() is None:
            self._set_status(name, "already running", "#f9e2af")
            return

        self._set_status(name, "starting...", "#89b4fa")
        self._set_controls(name, running=True)

        # Note: we deliberately do NOT open the log window here.
        # Output is collected silently in the buffer; the user can
        # open the log window whenever they want.

        def run():
            try:
                env = os.environ.copy()
                env.update(app.get("env", {}))

                proc = subprocess.Popen(
                    app["cmd"],
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,  # line-buffered so output arrives promptly
                    # A process group of its own, so that Stop and Kill also
                    # reach the processes the app starts
                    start_new_session=True,
                )
                self.processes[name] = proc
                self.after(0, lambda: self._set_status(name, "running", "#a6e3a1"))
                self.after(0, lambda: self._set_controls(name, running=True))

                # Two threads drain stdout and stderr concurrently so
                # neither pipe blocks the other
                stdout_t = threading.Thread(
                    target=self._stream_pipe,
                    args=(proc.stdout, app, "stdout"),
                    daemon=True,
                )
                stderr_t = threading.Thread(
                    target=self._stream_pipe,
                    args=(proc.stderr, app, "stderr"),
                    daemon=True,
                )
                stdout_t.start()
                stderr_t.start()

                proc.wait()
                # A helper left behind can keep the pipes open forever, so only
                # wait a moment for the last lines. Later output is still logged.
                stdout_t.join(timeout=1)
                stderr_t.join(timeout=1)

                self.after(0, lambda: self._on_exit(app))

            except FileNotFoundError:
                self.after(0, lambda: self._set_status(name, "not installed", "#f38ba8"))
                self.after(0, lambda: self._set_controls(name, running=False))

        threading.Thread(target=run, daemon=True).start()

    def _stream_pipe(self, pipe, app, stream):
        """Read lines from a pipe and schedule a buffer append on the main thread."""
        try:
            for line in pipe:
                # Use after() so all UI and buffer writes happen on the main thread
                self.after(0, lambda l=line, s=stream: self._live_append(app, l, s))
        except ValueError:
            pass  # pipe already closed

    def _on_exit(self, app):
        name = app["name"]
        self._set_status(name, "not running", "#6c7086")
        self._set_controls(name, running=False)
        # Record the exit marker in the buffer so it shows up whenever
        # the user opens the log window, even after the process is gone
        self._live_append(app, "\n[process exited]\n", "meta")

    def _update_menu(self, name):
        """Called by postcommand just before the menu appears.

        Enables Stop/Kill only when a process is alive; Logs is always available.
        Menu entries are at indices: 0=Logs, 1=separator, 2=Stop, 3=Kill.
        """
        running = name in self.processes and self.processes[name].poll() is None
        state = tk.NORMAL if running else tk.DISABLED
        self.app_menus[name].entryconfig(2, state=state)  # Stop
        self.app_menus[name].entryconfig(3, state=state)  # Kill

    def _popup_menu_event(self, menu, event):
        """Post the menu directly below the button that was clicked."""
        # Cancel the normal command binding so the button's own command
        # (set to a no-op lambda) doesn't fire alongside this handler.
        try:
            menu.tk_popup(event.widget.winfo_rootx(),
                          event.widget.winfo_rooty() + event.widget.winfo_height())
        finally:
            menu.grab_release()

    def _set_controls(self, name, running: bool):
        """Enable/disable the Launch button; Stop/Kill are handled by _update_menu."""
        self.buttons[name].config(state=tk.DISABLED if running else tk.NORMAL)

    def _stop(self, app):
        """Send SIGTERM — asks the process to shut down gracefully."""
        proc = self.processes.get(app["name"])
        if proc and proc.poll() is None:
            self._set_status(app["name"], "stopping...", "#f9e2af")
            self._signal(proc, signal.SIGTERM)

    def _kill(self, app):
        """Send SIGKILL — immediately destroys the process, no cleanup."""
        proc = self.processes.get(app["name"])
        if proc and proc.poll() is None:
            self._set_status(app["name"], "killing...", "#f38ba8")
            self._signal(proc, signal.SIGKILL)

    def _signal(self, proc, sig):
        """Signal the app's whole process group."""
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            pass  # it has just exited

    def _set_status(self, name, text, color):
        self.status_labels[name].config(text=text, fg=color)

    def on_close(self):
        for proc in self.processes.values():
            if proc.poll() is None:
                self._signal(proc, signal.SIGTERM)
        self.destroy()


if __name__ == "__main__":
    app = Launcher()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()