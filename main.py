import json
import random
import tkinter as tk
from pathlib import Path
from typing import Optional
from tkinter import messagebox


QUESTION_TIME_SECONDS = 30
ARROW_KEYS = ["Left", "Up", "Right", "Down"]
ARROW_SYMBOLS = {
    "Left": "←",
    "Up": "↑",
    "Right": "→",
    "Down": "↓",
}
ARROW_SEQUENCE_LENGTH = 10


class QuizGame:
    def __init__(self, root: tk.Tk, questions_path: Path) -> None:
        self.root = root
        self.root.title("Kvíz")
        self.root.geometry("900x620")
        self.root.minsize(760, 560)

        self.questions = self._load_questions(questions_path)
        if not self.questions:
            raise ValueError("V questions.json nebyly nalezeny žádné platné otázky")

        random.shuffle(self.questions)

        self.current_index = 0
        self.score = 0
        self.remaining = 0
        self.timer_job = None

        self.current_question = None
        self.current_photo = None
        self.total_time_for_question = 0
        self.current_question_points = 0
        self.current_question_time_limit = QUESTION_TIME_SECONDS
        self.arrow_bonus_sequence = []
        self.arrow_bonus_progress = 0
        self.arrow_bonus_ready = False
        self.arrow_bonus_failed = False

        self._build_ui()
        self._bind_arrow_keys()
        self._show_question()

    def _build_ui(self) -> None:
        self.root.configure(bg="#0b1020")

        self.outer = tk.Frame(self.root, bg="#0b1020")
        self.outer.pack(fill="both", expand=True, padx=18, pady=14)

        self.shell = tk.Frame(
            self.outer,
            bg="#151b2e",
            highlightbackground="#2a3557",
            highlightthickness=2,
            padx=12,
            pady=12,
        )
        self.shell.pack(fill="both", expand=True)

        self.header = tk.Frame(self.shell, bg="#151b2e")
        self.header.pack(fill="x", padx=8, pady=(6, 8))
        self.header.grid_columnconfigure(0, weight=1)
        self.header.grid_columnconfigure(1, weight=1)
        self.header.grid_columnconfigure(2, weight=1)

        self.progress_label = tk.Label(
            self.header,
            text="Otázka 0/0",
            font=("Segoe UI", 12, "bold"),
            fg="#d7deff",
            bg="#151b2e",
        )
        self.progress_label.grid(row=0, column=0, sticky="w")

        self.score_label = tk.Label(
            self.header,
            text="Skóre: 0",
            font=("Segoe UI", 12, "bold"),
            fg="#b8f2d6",
            bg="#151b2e",
        )
        self.score_label.grid(row=0, column=1)

        self.timer_label = tk.Label(
            self.header,
            text="Čas: 0",
            font=("Segoe UI", 12, "bold"),
            fg="#ffd0c8",
            bg="#151b2e",
        )
        self.timer_label.grid(row=0, column=2, sticky="e")

        self.timer_track = tk.Frame(self.shell, bg="#1d2641", height=8)
        self.timer_track.pack(fill="x", padx=8, pady=(2, 10))
        self.timer_track.pack_propagate(False)

        self.timer_fill = tk.Frame(self.timer_track, bg="#f08a5d")
        self.timer_fill.place(x=0, y=0, relheight=1, relwidth=1.0)

        self.card = tk.Frame(self.shell, bg="#1a1f2b", highlightbackground="#2b3657", highlightthickness=1)
        self.card.pack(fill="both", expand=True, padx=8, pady=8)

        self.question_label = tk.Label(
            self.card,
            text="",
            font=("Segoe UI", 15, "bold"),
            fg="#f4f7ff",
            bg="#1a1f2b",
            wraplength=780,
            justify="left",
            anchor="w",
            padx=18,
            pady=10,
        )
        self.question_label.pack(fill="x")

        self.points_label = tk.Label(
            self.card,
            text="",
            font=("Segoe UI", 10),
            fg="#9cb3ff",
            bg="#1a1f2b",
            anchor="w",
            padx=18,
        )
        self.points_label.pack(fill="x")

        self.controls_host = tk.Frame(self.card, bg="#1a1f2b")
        self.controls_host.pack(fill="both", expand=True, padx=18, pady=(10, 6))

        self._build_standard_controls()

    def _clear_answer_frame(self) -> None:
        for child in self.answer_frame.winfo_children():
            child.destroy()
        self.current_photo = None

    def _clear_controls_host(self) -> None:
        for child in self.controls_host.winfo_children():
            child.destroy()

    def _build_standard_controls(self) -> None:
        self._clear_controls_host()

        self.answer_frame = tk.Frame(self.controls_host, bg="#1a1f2b")
        self.answer_frame.pack(fill="x")

        self.arrow_frame = tk.Frame(self.controls_host, bg="#1a1f2b")
        self.arrow_frame.pack(fill="x", pady=(4, 0))

        self.arrow_label = tk.Label(
            self.arrow_frame,
            text="Šipkový bonus: -",
            font=("Segoe UI", 10, "bold"),
            fg="#ffd28a",
            bg="#1a1f2b",
            anchor="w",
        )
        self.arrow_label.pack(fill="x")

        self.arrow_progress_label = tk.Label(
            self.arrow_frame,
            text="",
            font=("Segoe UI", 10),
            fg="#c9d4ff",
            bg="#1a1f2b",
            anchor="w",
            pady=2,
        )
        self.arrow_progress_label.pack(fill="x")

        self.arrow_sprite_frame = tk.Frame(self.controls_host, bg="#1a1f2b")
        self.arrow_sprite_frame.pack(fill="x", pady=(4, 0))

        self.feedback_label = tk.Label(
            self.controls_host,
            text="",
            font=("Segoe UI", 10, "bold"),
            fg="#f8cc8e",
            bg="#1a1f2b",
            anchor="w",
            padx=18,
            pady=8,
        )
        self.feedback_label.pack(fill="x")

    def _build_reveal_controls(self) -> None:
        self._clear_controls_host()

        split = tk.Frame(self.controls_host, bg="#1a1f2b")
        split.pack(fill="both", expand=True)
        split.grid_columnconfigure(0, weight=1)
        split.grid_columnconfigure(1, weight=1)
        split.grid_rowconfigure(0, weight=1)

        left_panel = tk.Frame(split, bg="#1a1f2b")
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        right_panel = tk.Frame(split, bg="#1a1f2b")
        right_panel.grid(row=0, column=1, sticky="nsew")

        self.reveal_canvas_host = tk.Frame(left_panel, bg="#0c1018", highlightthickness=1, highlightbackground="#2b3552")
        self.reveal_canvas_host.pack(fill="both", expand=True)

        self.answer_frame = tk.Frame(right_panel, bg="#1a1f2b")
        self.answer_frame.pack(fill="x")

        self.arrow_frame = tk.Frame(right_panel, bg="#1a1f2b")
        self.arrow_frame.pack(fill="x", pady=(4, 0))

        self.arrow_label = tk.Label(
            self.arrow_frame,
            text="Šipkový bonus: -",
            font=("Segoe UI", 10, "bold"),
            fg="#ffd28a",
            bg="#1a1f2b",
            anchor="w",
        )
        self.arrow_label.pack(fill="x")

        self.arrow_progress_label = tk.Label(
            self.arrow_frame,
            text="",
            font=("Segoe UI", 10),
            fg="#c9d4ff",
            bg="#1a1f2b",
            anchor="w",
            pady=2,
        )
        self.arrow_progress_label.pack(fill="x")

        self.arrow_sprite_frame = tk.Frame(right_panel, bg="#1a1f2b")
        self.arrow_sprite_frame.pack(fill="x", pady=(4, 0))

        self.feedback_label = tk.Label(
            right_panel,
            text="",
            font=("Segoe UI", 10, "bold"),
            fg="#f8cc8e",
            bg="#1a1f2b",
            anchor="w",
            padx=18,
            pady=8,
        )
        self.feedback_label.pack(fill="x", pady=(4, 0))

    def _clear_arrow_sprites(self) -> None:
        for child in self.arrow_sprite_frame.winfo_children():
            child.destroy()

    def _bind_arrow_keys(self) -> None:
        for key in ARROW_KEYS:
            self.root.bind_all(f"<KeyPress-{key}>", self._handle_arrow_key)

    def _arrow_sequence_text(self, sequence: list[str]) -> str:
        return " ".join(ARROW_SYMBOLS[key] for key in sequence)

    def _render_arrow_sprites(self) -> None:
        self._clear_arrow_sprites()

        for index, key in enumerate(self.arrow_bonus_sequence):
            tile = tk.Frame(
                self.arrow_sprite_frame,
                width=40,
                height=40,
                bg="#25314f",
                highlightbackground="#3f5182",
                highlightthickness=1,
            )
            tile.grid(row=index // 5, column=index % 5, padx=4, pady=4)
            tile.pack_propagate(False)

            if self.arrow_bonus_failed:
                bg = "#5c2a33"
                fg = "#ffb3bc"
            elif self.arrow_bonus_ready or index < self.arrow_bonus_progress:
                bg = "#1f4f3f"
                fg = "#a9ffd2"
            elif index == self.arrow_bonus_progress:
                bg = "#3f4f7c"
                fg = "#f4f7ff"
            else:
                bg = "#25314f"
                fg = "#d7deff"

            tile.configure(bg=bg, highlightbackground=fg)

            label = tk.Label(
                tile,
                text=ARROW_SYMBOLS[key],
                font=("Segoe UI Symbol", 18, "bold"),
                fg=fg,
                bg=bg,
            )
            label.pack(expand=True, fill="both")

    def _prepare_arrow_bonus(self) -> None:
        self.arrow_bonus_sequence = [random.choice(ARROW_KEYS) for _ in range(ARROW_SEQUENCE_LENGTH)]
        self.arrow_bonus_progress = 0
        self.arrow_bonus_ready = False
        self.arrow_bonus_failed = False
        self._update_arrow_bonus_display()

    def _update_arrow_bonus_display(self) -> None:
        sequence_text = self._arrow_sequence_text(self.arrow_bonus_sequence)
        progress_text = self._arrow_sequence_text(self.arrow_bonus_sequence[: self.arrow_bonus_progress])
        self._render_arrow_sprites()

        if self.arrow_bonus_ready:
            self.arrow_label.config(text="Šipkový bonus odemčen: x2", fg="#8ef0c2")
            self.arrow_progress_label.config(text=f"Hotovo: {sequence_text}")
        elif self.arrow_bonus_failed:
            self.arrow_label.config(text="Šipkový bonus zablokován po jedné chybě", fg="#ff9f9f")
            self.arrow_progress_label.config(text=f"Zamceno: {sequence_text}")
        else:
            self.arrow_label.config(text="Šipkový bonus: stiskni šipky ve správném pořadí pro x2", fg="#ffd28a")
            if sequence_text:
                self.arrow_progress_label.config(text=f"Krok {self.arrow_bonus_progress + 1}/10 | {progress_text or 'začátek'}")
            else:
                self.arrow_progress_label.config(text="Sekvence: -")

    def _handle_arrow_key(self, event) -> Optional[str]:
        if self.current_question is None or self.arrow_bonus_ready or self.arrow_bonus_failed:
            return None

        expected = self.arrow_bonus_sequence[self.arrow_bonus_progress]
        if event.keysym == expected:
            self.arrow_bonus_progress += 1
            if self.arrow_bonus_progress >= len(self.arrow_bonus_sequence):
                self.arrow_bonus_ready = True
            self._update_arrow_bonus_display()
        else:
            self.arrow_bonus_progress = 0
            self.arrow_bonus_ready = False
            self.arrow_bonus_failed = True
            self._update_arrow_bonus_display()

        return "break"

    def _load_questions(self, path: Path) -> list[dict]:
        if not path.exists():
            raise FileNotFoundError(f"Soubor s otázkami nebyl nalezen: {path}")

        with path.open("r", encoding="utf-8") as file:
            raw = json.load(file)

        if not isinstance(raw, list):
            raise ValueError("questions.json musí obsahovat seznam na nejvyšší úrovni")

        required_by_type = {
            "multiple_choice": {"choices", "answer"},
            "true_false": {"answer"},
            "typing": {"answer"},
            "image_reveal": {"answer"},
        }

        seen_ids = set()
        cleaned = []

        for index, item in enumerate(raw, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"Otázka #{index} není objekt")

            qid = item.get("id")
            qtype = item.get("type")

            if not qid or not isinstance(qid, str):
                raise ValueError(f"Otázce #{index} chybí textové id")
            if qid in seen_ids:
                raise ValueError(f"Nalezeno duplicitní id otázky: {qid}")
            seen_ids.add(qid)

            if qtype not in required_by_type:
                raise ValueError(f"Otázka '{qid}' má neplatný typ '{qtype}'")

            missing = [k for k in {"question", "points", *required_by_type[qtype]} if k not in item]
            if missing:
                raise ValueError(f"Otázce '{qid}' chybí pole: {', '.join(missing)}")

            points = item["points"]
            if not isinstance(points, int) or points < 0:
                raise ValueError(f"Otázka '{qid}' má neplatné body: {points}")

            if "timer" in item and (not isinstance(item["timer"], int) or item["timer"] <= 0):
                raise ValueError(f"Otázka '{qid}' má neplatný časovač: {item['timer']}")

            if qtype == "multiple_choice":
                choices = item.get("choices")
                if not isinstance(choices, list) or len(choices) < 2:
                    raise ValueError(f"Otázka '{qid}' musí mít alespoň 2 možnosti")
                if item["answer"] not in choices:
                    raise ValueError(f"Odpověď otázky '{qid}' musí být jedna z možností")

            if qtype == "true_false" and not isinstance(item["answer"], bool):
                raise ValueError(f"Odpověď otázky '{qid}' musí být pravda/nepravda")

            cleaned.append(item)

        return cleaned

    def _get_question_time_limit(self, q: dict) -> int:
        timer = q.get("timer", QUESTION_TIME_SECONDS)
        if not isinstance(timer, int) or timer <= 0:
            return QUESTION_TIME_SECONDS
        return timer

    def _get_question_points(self, q: dict) -> int:
        base_points = q["points"]
        time_limit = self._get_question_time_limit(q)
        scaled_points = round(base_points * time_limit / QUESTION_TIME_SECONDS)
        return max(1, scaled_points) if base_points > 0 else 0

    def _show_question(self) -> None:
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        if self.current_index >= len(self.questions):
            self._finish_game()
            return

        self.current_question = self.questions[self.current_index]
        q = self.current_question
        self.current_question_time_limit = self._get_question_time_limit(q)
        self.current_question_points = self._get_question_points(q)

        if q["type"] == "image_reveal":
            self._build_reveal_controls()
        else:
            self._build_standard_controls()

        self._clear_answer_frame()
        self.feedback_label.config(text="")

        self.progress_label.config(text=f"Otázka {self.current_index + 1}/{len(self.questions)}")
        self.score_label.config(text=f"Skóre: {self.score}")
        self.question_label.config(text=q["question"])
        self.points_label.config(
            text=(
                f"Odměna: {self.current_question_points} bodů  |  Základ: {q['points']}  |  Čas: {self.current_question_time_limit}s"
            )
        )

        self._prepare_arrow_bonus()

        self.remaining = self.current_question_time_limit
        self.total_time_for_question = self.current_question_time_limit
        self._update_timer_label()
        self._update_timer_bar()

        qtype = q["type"]
        if qtype == "multiple_choice":
            self._render_multiple_choice(q)
        elif qtype == "true_false":
            self._render_true_false()
        elif qtype == "typing":
            self._render_typing()
        elif qtype == "image_reveal":
            self._render_image_reveal(q)

        self._tick()

    def _render_multiple_choice(self, q: dict) -> None:
        self.answer_var = tk.StringVar(value="")
        for choice in q["choices"]:
            option = tk.Radiobutton(
                self.answer_frame,
                text=str(choice),
                value=str(choice),
                variable=self.answer_var,
                font=("Segoe UI", 12),
                bg="#1a1f2b",
                fg="#f4f7ff",
                selectcolor="#263355",
                activebackground="#1a1f2b",
                activeforeground="#f4f7ff",
                anchor="w",
                justify="left",
                padx=10,
                pady=8,
            )
            option.pack(fill="x", pady=4)

        tk.Button(
            self.answer_frame,
            text="Odeslat",
            command=lambda: self._submit_answer(self.answer_var.get()),
            font=("Segoe UI", 11, "bold"),
            bg="#3d8bfd",
            fg="#ffffff",
            activebackground="#2f73d7",
            relief="flat",
            padx=16,
            pady=10,
        ).pack(anchor="w", pady=14)

    def _render_true_false(self) -> None:
        row = tk.Frame(self.answer_frame, bg="#1a1f2b")
        row.pack(anchor="w", pady=8)

        tk.Button(
            row,
            text="Pravda",
            command=lambda: self._submit_answer(True),
            font=("Segoe UI", 12, "bold"),
            bg="#1fa37a",
            fg="#ffffff",
            relief="flat",
            padx=20,
            pady=10,
        ).pack(side="left", padx=(0, 10))

        tk.Button(
            row,
            text="Nepravda",
            command=lambda: self._submit_answer(False),
            font=("Segoe UI", 12, "bold"),
            bg="#d85252",
            fg="#ffffff",
            relief="flat",
            padx=20,
            pady=10,
        ).pack(side="left")

    def _render_typing(self) -> None:
        self.entry = tk.Entry(
            self.answer_frame,
            font=("Consolas", 14),
            bg="#0f1420",
            fg="#f4f7ff",
            insertbackground="#f4f7ff",
            relief="flat",
            width=40,
        )
        self.entry.pack(anchor="w", pady=10)
        self.entry.focus_set()
        self.entry.bind("<Return>", lambda _event: self._submit_answer(self.entry.get().strip()))

        tk.Button(
            self.answer_frame,
            text="Odeslat",
            command=lambda: self._submit_answer(self.entry.get().strip()),
            font=("Segoe UI", 11, "bold"),
            bg="#3d8bfd",
            fg="#ffffff",
            activebackground="#2f73d7",
            relief="flat",
            padx=16,
            pady=10,
        ).pack(anchor="w", pady=12)

    def _render_image_reveal(self, q: dict) -> None:
        image_path = q.get("image")

        self.canvas = tk.Canvas(
            self.reveal_canvas_host,
            width=320,
            height=220,
            bg="#0c1018",
            highlightthickness=0,
        )
        self.canvas.pack(fill="both", expand=True)

        self.reveal_target_width = 320
        self.reveal_target_height = 220

        loaded = False
        if image_path:
            path = Path(image_path)
            if not path.is_absolute():
                path = Path.cwd() / path
            if path.exists():
                try:
                    self.current_photo = tk.PhotoImage(file=str(path))
                    self.canvas.create_image(self.reveal_target_width // 2, self.reveal_target_height // 2, image=self.current_photo)
                    self.reveal_target_width = max(1, self.current_photo.width())
                    self.reveal_target_height = max(1, self.current_photo.height())
                    self.canvas.config(width=self.reveal_target_width, height=self.reveal_target_height)
                    loaded = True
                except tk.TclError:
                    loaded = False

        if not loaded:
            # Fallback visual in case image file is missing or incompatible.
            self.canvas.create_rectangle(0, 0, self.reveal_target_width, self.reveal_target_height, fill="#1e2c4f", outline="")
            self.canvas.create_text(
                self.reveal_target_width // 2,
                self.reveal_target_height // 2,
                text=q["answer"],
                font=("Segoe UI", 32, "bold"),
                fill="#e8f0ff",
            )

        self.cover = self.canvas.create_rectangle(
            0,
            0,
            self.reveal_target_width,
            self.reveal_target_height,
            fill="#0b0f18",
            outline="",
        )

        answer_row = tk.Frame(self.answer_frame, bg="#1a1f2b")
        answer_row.pack(anchor="w", pady=(0, 8))

        self.entry = tk.Entry(
            answer_row,
            font=("Consolas", 12),
            width=22,
            bg="#0f1420",
            fg="#f4f7ff",
            insertbackground="#f4f7ff",
            relief="flat",
        )
        self.entry.pack(side="left", padx=(0, 10))
        self.entry.focus_set()
        self.entry.bind("<Return>", lambda _event: self._submit_answer(self.entry.get().strip()))

        tk.Button(
            answer_row,
            text="Odeslat",
            command=lambda: self._submit_answer(self.entry.get().strip()),
            font=("Segoe UI", 10, "bold"),
            bg="#3d8bfd",
            fg="#ffffff",
            activebackground="#2f73d7",
            relief="flat",
            padx=14,
            pady=7,
        ).pack(side="left")

    def _tick(self) -> None:
        self._update_reveal_overlay()
        self._update_timer_bar()

        if self.remaining <= 0:
            self._handle_timeout()
            return

        self.timer_label.config(text=f"Čas: {self.remaining}s")
        self.remaining -= 1
        self.timer_job = self.root.after(1000, self._tick)

    def _update_reveal_overlay(self) -> None:
        if self.current_question and self.current_question.get("type") == "image_reveal" and hasattr(self, "canvas"):
            elapsed = self.total_time_for_question - self.remaining
            progress = min(1.0, max(0.0, elapsed / max(1, self.total_time_for_question)))
            cover_width = int(self.reveal_target_width * (1.0 - progress))
            self.canvas.coords(
                self.cover,
                0,
                0,
                cover_width,
                self.reveal_target_height,
            )

    def _update_timer_label(self) -> None:
        self.timer_label.config(text=f"Čas: {self.remaining}s")

    def _update_timer_bar(self) -> None:
        ratio = min(1.0, max(0.0, self.remaining / max(1, self.total_time_for_question)))
        self.timer_fill.place_configure(relwidth=ratio)

    def _normalize(self, value) -> str:
        if isinstance(value, bool):
            return str(value).strip().lower()
        return str(value).strip().lower()

    def _get_arrow_score_multiplier(self, is_correct: bool) -> float:
        if self.arrow_bonus_ready:
            return 2.0
        if self.arrow_bonus_failed:
            return 0.5
        return 1.0

    def _submit_answer(self, user_answer) -> None:
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        correct = self.current_question["answer"]
        is_correct = self._normalize(user_answer) == self._normalize(correct)
        multiplier = self._get_arrow_score_multiplier(is_correct)
        score_change = max(0, round(self.current_question_points * multiplier))
        arrow_note = " půl bodu" if multiplier == 0.5 else " x2" if multiplier == 2.0 else ""

        if is_correct:
            self.score += score_change
            self.feedback_label.config(
                text=f"Správně! +{score_change} bodů{arrow_note}",
                fg="#8ef0c2",
            )
        else:
            self.score = max(0, self.score - score_change)
            self.feedback_label.config(
                text=f"Špatně. -{score_change} bodů{arrow_note}. Správná odpověď: {correct}",
                fg="#ff9f9f",
            )

        self.score_label.config(text=f"Skóre: {self.score}")
        self.root.after(1200, self._next_question)

    def _handle_timeout(self) -> None:
        multiplier = self._get_arrow_score_multiplier(False)
        score_change = max(0, round(self.current_question_points * multiplier))
        self.score = max(0, self.score - score_change)
        arrow_note = " půl bodu" if multiplier == 0.5 else " x2" if multiplier == 2.0 else ""
        self.score_label.config(text=f"Skóre: {self.score}")
        self.feedback_label.config(
            text=f"Čas vypršel! -{score_change} bodů{arrow_note}. Správná odpověď: {self.current_question['answer']}",
            fg="#ffb27d",
        )
        self.root.after(1400, self._next_question)

    def _next_question(self) -> None:
        self.current_index += 1
        self._show_question()

    def _finish_game(self) -> None:
        if self.timer_job is not None:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None

        total_possible = sum(self._get_question_points(q) for q in self.questions)
        messagebox.showinfo(
            "Kvíz dokončený",
            f"Konečné skóre: {self.score} / {total_possible}",
        )
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    questions_path = Path(__file__).with_name("questions.json")
    QuizGame(root, questions_path)
    root.mainloop()


if __name__ == "__main__":
    main()
