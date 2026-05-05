"""
Wordlist Quiz — простое десктоп-приложение (tkinter).
Сборка в один .exe без Python у получателя: см. build.bat и requirements.txt
"""

from __future__ import annotations

import random
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from wordlist_load import load_wordlist, pdfplumber_available


def app_dir() -> Path:
    """Папка с .exe (PyInstaller) или со скриптом."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def default_wordlist_path() -> Path:
    p = app_dir() / "wordlist.csv"
    return p


class WordlistQuizApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Wordlist Quiz")
        self.minsize(520, 420)
        self.geometry("640x480")

        self._container = ttk.Frame(self, padding=16)
        self._container.pack(fill="both", expand=True)

        self._setup: SetupScreen | None = None
        self._session: SessionScreen | None = None

        self.show_setup()

    def clear_container(self) -> None:
        for w in self._container.winfo_children():
            w.destroy()

    def show_setup(self) -> None:
        self.clear_container()
        self._setup = SetupScreen(self._container, app=self)
        self._setup.pack(fill="both", expand=True)

    def start_session(self, path: Path, words: list[tuple[str, str]], rolled: int, n: int) -> None:
        self.clear_container()
        self._session = SessionScreen(self._container, app=self, path=path, words=words, rolled=rolled, n=n)
        self._session.pack(fill="both", expand=True)


class SetupScreen(ttk.Frame):
    def __init__(self, parent: tk.Widget, app: WordlistQuizApp) -> None:
        super().__init__(parent)
        self.app = app

        ttk.Label(self, text="Wordlist Quiz", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(
            self,
            text="Файл: CSV (en/ru; ; или ,), Word .docx (таблица) или PDF .pdf (таблица либо строки с "
            "разделителем ; / таб / двойной пробел). Для PDF нужен пакет pdfplumber (см. requirements.txt). "
            "Случайное число задаёт, сколько разных слов спросят в каждом направлении.",
            wraplength=560,
        ).pack(anchor="w", pady=(8, 16))

        path_row = ttk.Frame(self)
        path_row.pack(fill="x", pady=(0, 8))
        ttk.Label(path_row, text="Файл вордлиста:").pack(anchor="w")
        inner = ttk.Frame(path_row)
        inner.pack(fill="x", pady=(4, 0))
        self.path_var = tk.StringVar(value=str(default_wordlist_path()))
        self.path_entry = ttk.Entry(inner, textvariable=self.path_var)
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ttk.Button(inner, text="Обзор…", command=self.browse).pack(side="right")

        ttk.Label(self, text="Диапазон для случайного числа (сколько слов максимум за сессию в каждую сторону):").pack(
            anchor="w", pady=(12, 4)
        )
        range_row = ttk.Frame(self)
        range_row.pack(anchor="w")
        ttk.Label(range_row, text="От:").pack(side="left")
        self.min_var = tk.StringVar(value="1")
        ttk.Entry(range_row, textvariable=self.min_var, width=8).pack(side="left", padx=(6, 16))
        ttk.Label(range_row, text="До:").pack(side="left")
        self.max_var = tk.StringVar(value="10")
        ttk.Entry(range_row, textvariable=self.max_var, width=8).pack(side="left", padx=(6, 0))

        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, foreground="#555").pack(anchor="w", pady=(12, 0))

        btn_row = ttk.Frame(self)
        btn_row.pack(fill="x", pady=(20, 0))
        ttk.Button(btn_row, text="Проверить файл", command=self.check_file).pack(side="left")
        ttk.Button(btn_row, text="Начать сессию", command=self.begin).pack(side="left", padx=(12, 0))

    def browse(self) -> None:
        p = filedialog.askopenfilename(
            title="Выбери вордлист",
            filetypes=[
                ("Вордлисты", "*.csv *.docx *.pdf"),
                ("PDF", "*.pdf"),
                ("Word", "*.docx"),
                ("CSV", "*.csv"),
                ("Все файлы", "*.*"),
            ],
            initialdir=str(app_dir()),
        )
        if p:
            self.path_var.set(p)

    def check_file(self) -> None:
        path = Path(self.path_var.get().strip())
        words = load_wordlist(path)
        if not path.exists():
            self.status_var.set("Файл не найден.")
            return
        if not words:
            suf = path.suffix.lower()
            if suf == ".doc":
                self.status_var.set("Старый формат .doc не поддержуется — сохрани как .docx.")
            elif suf == ".docx":
                self.status_var.set(
                    "В .docx не найдено пар слов: нужна таблица, в первой строке заголовки или две колонки EN|RU."
                )
            elif suf == ".pdf":
                if not pdfplumber_available():
                    self.status_var.set(
                        "PDF: установи зависимость — pip install pdfplumber — и пересобери exe при необходимости."
                    )
                else:
                    self.status_var.set(
                        "В PDF не найдено пар: нужна таблица или строки с ; / табом / двойным пробелом между колонками."
                    )
            else:
                self.status_var.set("В файле нет пар en/ru (проверь заголовки и разделитель ; или ,).")
            return
        max_n = len(words) // 2
        self.status_var.set(f"Ок: загружено {len(words)} пар. Максимум для сессии (уникально EN+RU): {max_n}.")

    def begin(self) -> None:
        try:
            lo = int(self.min_var.get().strip())
            hi = int(self.max_var.get().strip())
            if lo > hi or lo < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Введи корректный диапазон целых чисел (от ≤ до).")
            return

        path = Path(self.path_var.get().strip())
        if not path.exists():
            messagebox.showerror("Ошибка", "Файл не найден.")
            return

        words = load_wordlist(path)
        if len(words) < 2:
            messagebox.showerror("Ошибка", "Нужно минимум 2 пары слов в файле.")
            return

        rolled = random.randint(lo, hi)
        max_n = len(words) // 2
        n = min(rolled, max_n)

        if n < 1:
            messagebox.showerror("Ошибка", "Недостаточно слов в списке для сессии.")
            return

        if rolled > n:
            messagebox.showwarning(
                "Лимит по словарю",
                f"Выпало число {rolled}, но в словаре только {len(words)} пар — "
                f"уникально можно взять не больше {max_n} слов в каждую сторону.\n"
                f"Сессия будет по {n} слов(а) EN→RU и {n} слов(а) RU→EN (все {2 * n} слов разные).",
            )

        self.app.start_session(path, words, rolled, n)


class SessionScreen(ttk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        app: WordlistQuizApp,
        path: Path,
        words: list[tuple[str, str]],
        rolled: int,
        n: int,
    ) -> None:
        super().__init__(parent)
        self.app = app
        self.path = path
        self.rolled = rolled
        self.n = n

        indices = list(range(len(words)))
        random.shuffle(indices)
        chosen = indices[: 2 * n]
        self.en_round: list[tuple[str, str]] = [words[i] for i in chosen[:n]]
        self.ru_round: list[tuple[str, str]] = [words[i] for i in chosen[n:]]

        self.phase: tk.StringVar = tk.StringVar(value="en")
        self.pos = 0
        self.current_en = ""
        self.current_ru = ""

        head = ttk.Frame(self)
        head.pack(fill="x")
        ttk.Label(head, text=f"Файл: {path.name}", font=("Segoe UI", 10)).pack(anchor="w")
        ttk.Label(
            head,
            text=f"Выпало: {rolled} → в сессии по {n} вопросов EN→RU и RU→EN (всего {2 * n} разных слов).",
            wraplength=580,
        ).pack(anchor="w", pady=(4, 0))

        self.progress_var = tk.StringVar()
        self.question_var = tk.StringVar(value="")
        self.answer_var = tk.StringVar(value="Ответ: [скрыт]")

        ttk.Label(self, textvariable=self.progress_var, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(16, 8))
        ttk.Label(self, textvariable=self.question_var, font=("Segoe UI", 15, "bold"), wraplength=580).pack(
            anchor="w", pady=(0, 8)
        )
        ttk.Label(self, textvariable=self.answer_var, font=("Segoe UI", 12), wraplength=580).pack(anchor="w")

        btn_row = ttk.Frame(self)
        btn_row.pack(fill="x", pady=(20, 0))
        self.btn_reveal = ttk.Button(btn_row, text="Показать ответ", command=self.reveal)
        self.btn_reveal.pack(side="left")
        self.btn_next = ttk.Button(btn_row, text="Следующий вопрос", command=self.next_question, state="disabled")
        self.btn_next.pack(side="left", padx=(12, 0))

        ttk.Button(self, text="Выйти в меню", command=self.app.show_setup).pack(anchor="w", pady=(24, 0))

        self._session_done = False
        self._show_current()

    def _phase_label(self) -> str:
        return "EN → RU" if self.phase.get() == "en" else "RU → EN"

    def _show_current(self) -> None:
        if self.phase.get() == "en":
            if self.pos >= len(self.en_round):
                self.phase.set("ru")
                self.pos = 0
            if self.phase.get() == "ru" and self.pos >= len(self.ru_round):
                self._finish()
                return

        if self.phase.get() == "en":
            total = len(self.en_round)
            en, ru = self.en_round[self.pos]
            self.current_en = en
            self.current_ru = ru
            self.progress_var.set(f"Часть 1 — EN → RU: вопрос {self.pos + 1} из {total}")
            self.question_var.set(en)
        else:
            total = len(self.ru_round)
            if self.pos >= total:
                self._finish()
                return
            en, ru = self.ru_round[self.pos]
            self.current_en = en
            self.current_ru = ru
            self.progress_var.set(f"Часть 2 — RU → EN: вопрос {self.pos + 1} из {total}")
            self.question_var.set(ru)

        self.answer_var.set("Ответ: [скрыт]")
        self.btn_reveal.state(["!disabled"])
        self.btn_next.state(["disabled"])

    def reveal(self) -> None:
        if self.phase.get() == "en":
            self.answer_var.set(f"Ответ: {self.current_ru}")
        else:
            self.answer_var.set(f"Ответ: {self.current_en}")
        self.btn_reveal.state(["disabled"])
        self.btn_next.state(["!disabled"])

    def next_question(self) -> None:
        self.pos += 1
        if self.phase.get() == "en" and self.pos >= len(self.en_round):
            self.phase.set("ru")
            self.pos = 0
        self._show_current()

    def _finish(self) -> None:
        if self._session_done:
            return
        self._session_done = True
        self.progress_var.set("Сессия завершена")
        self.question_var.set("Готово: все вопросы пройдены.")
        self.answer_var.set("Можно начать новую сессию в меню.")
        self.btn_reveal.state(["disabled"])
        self.btn_next.state(["disabled"])


def main() -> None:
    app = WordlistQuizApp()
    app.mainloop()


if __name__ == "__main__":
    main()
