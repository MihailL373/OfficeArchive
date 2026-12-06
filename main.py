"""Учебный электронный архив: карточки, категории и архивирование."""
import sqlite3
from pathlib import Path
from datetime import date
import tkinter as tk
from tkinter import ttk, messagebox


class Archive:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute('''CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL,
            author TEXT NOT NULL, created TEXT NOT NULL, archived INTEGER DEFAULT 0)''')
        self.db.commit()

    def add(self, title, category, author):
        if not title.strip() or not author.strip():
            raise ValueError('Заполните название и ответственного.')
        self.db.execute('INSERT INTO records(title,category,author,created) VALUES (?,?,?,?)',
                        (title.strip(), category, author.strip(), date.today().isoformat()))
        self.db.commit()

    def list(self, keyword='', archived=False):
        return self.db.execute('SELECT * FROM records WHERE archived=? '
                               'AND (title LIKE ? OR category LIKE ? OR author LIKE ?) '
                               'ORDER BY category,title',
                               (int(archived), *([f'%{keyword.strip()}%'] * 3))).fetchall()

    def move(self, record_id, archived):
        self.db.execute('UPDATE records SET archived=? WHERE id=?', (int(archived), record_id))
        self.db.commit()

    def close(self):
        self.db.close()


class ArchiveWindow:
    def __init__(self, root, storage):
        self.root, self.storage = root, storage
        root.title('OfficeArchive — электронный архив')
        root.geometry('960x490')
        root.minsize(750, 420)
        outer = ttk.Frame(root, padding=16)
        outer.pack(fill='both', expand=True)
        ttk.Label(outer, text='Электронный архив организации', font=('Segoe UI', 17, 'bold')).pack(anchor='w', pady=(0, 12))
        panel = ttk.Frame(outer)
        panel.pack(fill='x')
        self.title = tk.StringVar()
        self.category = tk.StringVar(value='Договоры')
        self.author = tk.StringVar()
        for i, (caption, var) in enumerate([('Название документа', self.title), ('Категория', self.category), ('Ответственный', self.author)]):
            ttk.Label(panel, text=caption).grid(row=0, column=i, sticky='w')
            if i == 1:
                widget = ttk.Combobox(panel, textvariable=var, state='readonly', values=['Договоры', 'Приказы', 'Служебные записки', 'Отчеты'])
            else:
                widget = ttk.Entry(panel, textvariable=var, width=27)
            widget.grid(row=1, column=i, padx=(0, 8))
        ttk.Button(panel, text='Добавить карточку', command=self.add).grid(row=1, column=3)
        toolbar = ttk.Frame(outer)
        toolbar.pack(fill='x', pady=12)
        self.keyword = tk.StringVar()
        self.archived = tk.BooleanVar()
        ttk.Label(toolbar, text='Найти:').pack(side='left')
        ttk.Entry(toolbar, textvariable=self.keyword, width=28).pack(side='left', padx=8)
        ttk.Checkbutton(toolbar, text='Показать архив', variable=self.archived, command=self.refresh).pack(side='left', padx=10)
        self.count = ttk.Label(toolbar)
        self.count.pack(side='right')
        cols = ('id', 'title', 'category', 'author', 'created', 'archived')
        self.table = ttk.Treeview(outer, columns=cols, displaycolumns=cols[1:5], show='headings')
        for key, name, width in [('title','Название',330), ('category','Категория',170), ('author','Ответственный',180), ('created','Дата',100)]:
            self.table.heading(key, text=name)
            self.table.column(key, width=width)
        self.table.pack(fill='both', expand=True)
        ttk.Button(outer, text='Архивировать / восстановить выбранный документ', command=self.move).pack(anchor='w', pady=(12, 0))
        self.keyword.trace_add('write', self.refresh)
        self.refresh()
        root.protocol('WM_DELETE_WINDOW', self.close)

    def refresh(self, *_):
        self.table.delete(*self.table.get_children())
        rows = self.storage.list(self.keyword.get(), self.archived.get())
        for row in rows:
            self.table.insert('', 'end', iid=str(row[0]), values=row)
        self.count.config(text=f'Карточек: {len(rows)}')

    def add(self):
        try:
            self.storage.add(self.title.get(), self.category.get(), self.author.get())
        except ValueError as exc:
            messagebox.showwarning('Проверка', str(exc))
        else:
            self.title.set(''); self.author.set(''); self.archived.set(False)
            self.refresh()

    def move(self):
        selected = self.table.selection()
        if not selected:
            messagebox.showinfo('Архив', 'Сначала выберите карточку.')
            return
        self.storage.move(int(selected[0]), not self.archived.get())
        self.refresh()

    def close(self):
        self.storage.close()
        self.root.destroy()


if __name__ == '__main__':
    window = tk.Tk()
    ArchiveWindow(window, Archive(Path(__file__).with_name('archive.db')))
    window.mainloop()
