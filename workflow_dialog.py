import tkinter as tk
from tkinter import ttk

from data import TASK_LABELS
from models import GameState, Task
from processes import build_process


class WorkflowDialog(tk.Toplevel):
    def __init__(self, parent, state: GameState, task: Task):
        super().__init__(parent)
        self.task = task
        self.steps = build_process(state, task)
        self.answers = {}
        self.index = 0
        self.result = None
        self.title(TASK_LABELS[task.kind])
        self.configure(bg="#111e31")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.progress = tk.Label(self, fg="#35e0c1", bg="#111e31", font=("Segoe UI", 10, "bold"))
        self.progress.pack(anchor="w", padx=22, pady=(20, 5))
        self.heading = tk.Label(self, fg="#edf5f7", bg="#111e31", font=("Segoe UI", 19, "bold"))
        self.heading.pack(anchor="w", padx=22)
        self.help = tk.Label(self, fg="#aab9ca", bg="#111e31", wraplength=420, justify="left")
        self.help.pack(anchor="w", padx=22, pady=12)
        self.input_frame = tk.Frame(self, bg="#111e31")
        self.input_frame.pack(fill="x", padx=22, pady=10)
        self.error = tk.Label(self, fg="#ff6b6b", bg="#111e31", wraplength=420, justify="left")
        self.error.pack(anchor="w", padx=22)
        self._buttons()
        self._render()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_window(self)

    def _buttons(self):
        row = tk.Frame(self, bg="#111e31")
        row.pack(fill="x", padx=22, pady=(16, 20))
        tk.Button(row, text="Abbrechen", command=self.destroy).pack(side="left")
        self.back = tk.Button(row, text="Zurück", command=self._back)
        self.back.pack(side="right", padx=(8, 0))
        self.next = tk.Button(row, text="Weiter", command=self._next, bg="#35e0c1", fg="#0b1526")
        self.next.pack(side="right")

    def _render(self):
        step = self.steps[self.index]
        self.progress.configure(text=f"SCHRITT {self.index + 1} / {len(self.steps)}")
        self.heading.configure(text=step.title)
        self.help.configure(text=step.help_text)
        self.error.configure(text="")
        self.back.configure(state="normal" if self.index else "disabled")
        self.next.configure(text="Auftrag abschließen" if self.index == len(self.steps) - 1 else "Weiter")
        for child in self.input_frame.winfo_children():
            child.destroy()

        if step.kind == "confirm":
            self.value = tk.BooleanVar()
            ttk.Checkbutton(self.input_frame, text="Prüfschritt durchgeführt", variable=self.value).pack(anchor="w")
        elif step.kind == "select":
            self.value = tk.StringVar()
            select = ttk.Combobox(self.input_frame, textvariable=self.value, state="readonly")
            select["values"] = [label for _, label in step.options]
            select.pack(fill="x")
            self.option_values = [value for value, _ in step.options]
        else:
            self.value = tk.StringVar()
            entry = ttk.Entry(self.input_frame, textvariable=self.value)
            entry.pack(fill="x")
            entry.focus_set()

        saved = self.answers.get(step.key)
        if saved is not None and step.kind != "confirm":
            if step.kind == "select":
                self.value.set(next((label for value, label in step.options if value == saved), ""))
            else:
                self.value.set(str(saved))

    def _read(self):
        step = self.steps[self.index]
        value = self.value.get()
        if step.kind == "confirm":
            return (True, True) if value else (False, "Bitte bestätige den Prüfschritt.")
        if step.kind == "select":
            labels = [label for _, label in step.options]
            if value not in labels:
                return False, "Bitte wähle einen Eintrag aus."
            selected = self.option_values[labels.index(value)]
            if step.expected is not None and selected != step.expected:
                return False, "Der Lagerplatz stimmt nicht mit dem angezeigten Platz überein."
            return True, selected
        if not value.strip():
            return False, "Bitte fülle dieses Feld aus."
        if step.kind == "text":
            if value.strip().upper() != str(step.expected).upper():
                return False, "Der Scan stimmt nicht mit dem erwarteten Code überein."
            return True, value.strip()
        try:
            number = int(value)
        except ValueError:
            return False, "Bitte eine ganze Zahl eingeben."
        if not step.minimum <= number <= step.maximum:
            return False, f"Wert muss zwischen {step.minimum} und {step.maximum} liegen."
        if step.expected is not None and number != step.expected:
            return False, f"Die Menge muss {step.expected} betragen."
        return True, number

    def _next(self):
        step = self.steps[self.index]
        valid, value = self._read()
        if not valid:
            self.error.configure(text=value)
            return
        self.answers[step.key] = value
        if self.index < len(self.steps) - 1:
            self.index += 1
            self._render()
        else:
            self.result = self.answers
            self.destroy()

    def _back(self):
        if self.index > 0:
            self.index -= 1
            self._render()
