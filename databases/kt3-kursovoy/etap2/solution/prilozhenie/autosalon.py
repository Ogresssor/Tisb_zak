# -*- coding: utf-8 -*-
"""
Информационная система «Сеть автосалонов»
Курсовой проект по дисциплине «Базы данных»

Приложение для работы с базой данных сети автосалонов.
СУБД: SQLite, файл базы данных autosalon.db лежит рядом с программой.
Интерфейс: библиотека tkinter (входит в стандартную поставку Python).

Запуск:  python autosalon.py
"""

import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

PAPKA = os.path.dirname(os.path.abspath(__file__))
FAYL_BD = os.path.join(PAPKA, 'autosalon.db')
SKRIPT_STRUKTURY = os.path.join(PAPKA, 'autosalon_schema.sql')
SKRIPT_DANNYH = os.path.join(PAPKA, 'autosalon_data.sql')


# ======================================================================
#  Работа с базой данных
# ======================================================================

class BazaDannyh:
    """Класс отвечает за подключение к базе данных и выполнение запросов."""

    def __init__(self, fayl):
        self.novaya = not os.path.exists(fayl)
        self.con = sqlite3.connect(fayl)
        self.con.row_factory = sqlite3.Row
        self.con.execute('PRAGMA foreign_keys = ON')
        if self.novaya:
            self.sozdat_bazu()

    def sozdat_bazu(self):
        """Если файла базы нет, создаём таблицы и заполняем их данными."""
        for skript in (SKRIPT_STRUKTURY, SKRIPT_DANNYH):
            if os.path.exists(skript):
                with open(skript, encoding='utf-8') as f:
                    self.con.executescript(f.read())
        self.con.commit()

    def vybrat(self, sql, parametry=()):
        """Выполнить запрос на выборку и вернуть список строк."""
        return self.con.execute(sql, parametry).fetchall()

    def vypolnit(self, sql, parametry=()):
        """Выполнить запрос на изменение данных (INSERT, UPDATE, DELETE)."""
        kursor = self.con.execute(sql, parametry)
        self.con.commit()
        return kursor.lastrowid

    def zakryt(self):
        self.con.close()


# ======================================================================
#  Универсальная вкладка-справочник
# ======================================================================

class VkladkaSpravochnik(ttk.Frame):
    """Вкладка для работы с одной таблицей: просмотр, поиск, добавление,
    изменение и удаление записей."""

    def __init__(self, roditel, bd, tablica, klyuch, polya, zagolovki,
                 polya_poiska, shiriny=None):
        super().__init__(roditel, padding=8)
        self.bd = bd
        self.tablica = tablica
        self.klyuch = klyuch
        self.polya = polya
        self.zagolovki = zagolovki
        self.polya_poiska = polya_poiska
        self.shiriny = shiriny or {}
        self.vybrannyy_id = None

        self.sozdat_panel_poiska()
        self.sozdat_tablicu()
        self.sozdat_formu()
        self.obnovit()

    def sozdat_panel_poiska(self):
        panel = ttk.Frame(self)
        panel.pack(fill='x', pady=(0, 6))
        ttk.Label(panel, text='Поиск:').pack(side='left')
        self.pole_poiska = ttk.Entry(panel, width=30)
        self.pole_poiska.pack(side='left', padx=5)
        self.pole_poiska.bind('<Return>', lambda e: self.obnovit())
        ttk.Button(panel, text='Найти', command=self.obnovit).pack(side='left')
        ttk.Button(panel, text='Показать все',
                   command=self.sbrosit_poisk).pack(side='left', padx=5)

    def sozdat_tablicu(self):
        ramka = ttk.Frame(self)
        ramka.pack(fill='both', expand=True)
        stolbcy = [self.klyuch] + self.polya
        self.tablica_vid = ttk.Treeview(ramka, columns=stolbcy,
                                        show='headings', height=12)
        for stolbec in stolbcy:
            podpis = 'Код' if stolbec == self.klyuch else self.zagolovki[stolbec]
            self.tablica_vid.heading(stolbec, text=podpis)
            self.tablica_vid.column(stolbec, width=self.shiriny.get(stolbec, 120),
                                    anchor='w')
        polosa = ttk.Scrollbar(ramka, orient='vertical',
                               command=self.tablica_vid.yview)
        self.tablica_vid.configure(yscrollcommand=polosa.set)
        self.tablica_vid.pack(side='left', fill='both', expand=True)
        polosa.pack(side='right', fill='y')
        self.tablica_vid.bind('<<TreeviewSelect>>', self.vybrat_zapis)

    def sozdat_formu(self):
        forma = ttk.LabelFrame(self, text='Запись', padding=8)
        forma.pack(fill='x', pady=8)
        self.vvod = {}
        for nomer, pole in enumerate(self.polya):
            stroka, stolbec = divmod(nomer, 3)
            ttk.Label(forma, text=self.zagolovki[pole] + ':').grid(
                row=stroka, column=stolbec * 2, sticky='e', padx=4, pady=3)
            entry = ttk.Entry(forma, width=24)
            entry.grid(row=stroka, column=stolbec * 2 + 1, padx=4, pady=3)
            self.vvod[pole] = entry

        knopki = ttk.Frame(self)
        knopki.pack(fill='x')
        ttk.Button(knopki, text='Добавить', command=self.dobavit).pack(side='left')
        ttk.Button(knopki, text='Изменить', command=self.izmenit).pack(
            side='left', padx=5)
        ttk.Button(knopki, text='Удалить', command=self.udalit).pack(side='left')
        ttk.Button(knopki, text='Очистить поля', command=self.ochistit).pack(
            side='left', padx=5)

    def obnovit(self):
        tekst = self.pole_poiska.get().strip()
        sql = f'SELECT {self.klyuch}, {", ".join(self.polya)} FROM {self.tablica}'
        parametry = ()
        if tekst:
            usloviya = ' OR '.join(f'{p} LIKE ?' for p in self.polya_poiska)
            sql += ' WHERE ' + usloviya
            parametry = tuple(f'%{tekst}%' for _ in self.polya_poiska)
        sql += f' ORDER BY {self.klyuch}'
        self.tablica_vid.delete(*self.tablica_vid.get_children())
        for stroka in self.bd.vybrat(sql, parametry):
            self.tablica_vid.insert('', 'end', values=tuple(stroka))

    def sbrosit_poisk(self):
        self.pole_poiska.delete(0, 'end')
        self.obnovit()

    def vybrat_zapis(self, sobytie=None):
        vydelenie = self.tablica_vid.selection()
        if not vydelenie:
            return
        znacheniya = self.tablica_vid.item(vydelenie[0])['values']
        self.vybrannyy_id = znacheniya[0]
        for nomer, pole in enumerate(self.polya, start=1):
            self.vvod[pole].delete(0, 'end')
            self.vvod[pole].insert(0, znacheniya[nomer])

    def ochistit(self):
        self.vybrannyy_id = None
        for entry in self.vvod.values():
            entry.delete(0, 'end')
        self.tablica_vid.selection_remove(self.tablica_vid.selection())

    def sobrat_znacheniya(self):
        return [self.vvod[p].get().strip() or None for p in self.polya]

    def dobavit(self):
        znacheniya = self.sobrat_znacheniya()
        if not znacheniya[0]:
            messagebox.showwarning('Внимание', 'Заполните хотя бы первое поле.')
            return
        voprosy = ', '.join('?' for _ in self.polya)
        sql = f'INSERT INTO {self.tablica} ({", ".join(self.polya)}) VALUES ({voprosy})'
        try:
            self.bd.vypolnit(sql, tuple(znacheniya))
        except sqlite3.IntegrityError as oshibka:
            messagebox.showerror('Ошибка', f'Запись не добавлена:\n{oshibka}')
            return
        self.ochistit()
        self.obnovit()

    def izmenit(self):
        if self.vybrannyy_id is None:
            messagebox.showwarning('Внимание', 'Сначала выберите запись в таблице.')
            return
        prisvoeniya = ', '.join(f'{p} = ?' for p in self.polya)
        sql = f'UPDATE {self.tablica} SET {prisvoeniya} WHERE {self.klyuch} = ?'
        try:
            self.bd.vypolnit(sql, tuple(self.sobrat_znacheniya()) + (self.vybrannyy_id,))
        except sqlite3.IntegrityError as oshibka:
            messagebox.showerror('Ошибка', f'Запись не изменена:\n{oshibka}')
            return
        self.obnovit()

    def udalit(self):
        if self.vybrannyy_id is None:
            messagebox.showwarning('Внимание', 'Сначала выберите запись в таблице.')
            return
        if not messagebox.askyesno('Удаление', 'Удалить выбранную запись?'):
            return
        try:
            self.bd.vypolnit(
                f'DELETE FROM {self.tablica} WHERE {self.klyuch} = ?',
                (self.vybrannyy_id,))
        except sqlite3.IntegrityError:
            messagebox.showerror(
                'Ошибка',
                'Запись удалить нельзя: на неё ссылаются записи других таблиц.')
            return
        self.ochistit()
        self.obnovit()


# ======================================================================
#  Вкладка «Автомобили»
# ======================================================================

class VkladkaAvtomobili(ttk.Frame):
    """Сведения об автомобилях с отображением плановой маржи."""

    def __init__(self, roditel, bd):
        super().__init__(roditel, padding=8)
        self.bd = bd
        self.vybrannyy_id = None

        panel = ttk.Frame(self)
        panel.pack(fill='x', pady=(0, 6))
        ttk.Label(panel, text='Поиск (VIN, цвет, статус):').pack(side='left')
        self.pole_poiska = ttk.Entry(panel, width=28)
        self.pole_poiska.pack(side='left', padx=5)
        self.pole_poiska.bind('<Return>', lambda e: self.obnovit())
        ttk.Button(panel, text='Найти', command=self.obnovit).pack(side='left')
        ttk.Button(panel, text='Показать все',
                   command=self.sbrosit_poisk).pack(side='left', padx=5)

        ramka = ttk.Frame(self)
        ramka.pack(fill='both', expand=True)
        stolbcy = ('vehicle_id', 'vin', 'model', 'salon', 'production_year',
                   'color', 'purchase_price', 'list_price', 'planned_margin',
                   'status')
        self.tablica_vid = ttk.Treeview(ramka, columns=stolbcy,
                                        show='headings', height=11)
        podpis = {
            'vehicle_id': 'Код', 'vin': 'VIN', 'model': 'Модель',
            'salon': 'Салон', 'production_year': 'Год', 'color': 'Цвет',
            'purchase_price': 'Закупка', 'list_price': 'Цена',
            'planned_margin': 'Маржа', 'status': 'Статус'
        }
        shiriny = {
            'vehicle_id': 45, 'vin': 145, 'model': 110, 'salon': 120,
            'production_year': 55, 'color': 90, 'purchase_price': 90,
            'list_price': 90, 'planned_margin': 80, 'status': 110
        }
        for s in stolbcy:
            self.tablica_vid.heading(s, text=podpis[s])
            self.tablica_vid.column(s, width=shiriny[s], anchor='w')
        polosa = ttk.Scrollbar(ramka, orient='vertical',
                               command=self.tablica_vid.yview)
        self.tablica_vid.configure(yscrollcommand=polosa.set)
        self.tablica_vid.pack(side='left', fill='both', expand=True)
        polosa.pack(side='right', fill='y')
        self.tablica_vid.bind('<<TreeviewSelect>>', self.vybrat_zapis)

        forma = ttk.LabelFrame(self, text='Автомобиль', padding=8)
        forma.pack(fill='x', pady=8)
        self.vvod = {}
        polya_formy = [
            ('vin', 'VIN'), ('model_id', 'Код модели'), ('salon_id', 'Код салона'),
            ('production_year', 'Год выпуска'), ('color', 'Цвет'),
            ('purchase_price', 'Закупочная цена'), ('list_price', 'Цена продажи'),
            ('status', 'Статус')
        ]
        for nomer, (pole, podpis_p) in enumerate(polya_formy):
            stroka, stolbec = divmod(nomer, 4)
            ttk.Label(forma, text=podpis_p + ':').grid(
                row=stroka, column=stolbec * 2, sticky='e', padx=4, pady=3)
            entry = ttk.Entry(forma, width=18)
            entry.grid(row=stroka, column=stolbec * 2 + 1, padx=4, pady=3)
            self.vvod[pole] = entry

        knopki = ttk.Frame(self)
        knopki.pack(fill='x')
        ttk.Button(knopki, text='Добавить', command=self.dobavit).pack(side='left')
        ttk.Button(knopki, text='Изменить', command=self.izmenit).pack(
            side='left', padx=5)
        ttk.Button(knopki, text='Удалить', command=self.udalit).pack(side='left')
        ttk.Button(knopki, text='Очистить поля', command=self.ochistit).pack(
            side='left', padx=5)

        self.obnovit()

    def obnovit(self):
        tekst = self.pole_poiska.get().strip()
        sql = (
            'SELECT v.vehicle_id, v.vin, '
            'b.name || " " || m.name AS model, s.name AS salon, '
            'v.production_year, v.color, v.purchase_price, v.list_price, '
            'v.planned_margin, v.status, v.model_id, v.salon_id '
            'FROM vehicles v '
            'JOIN models m ON m.model_id = v.model_id '
            'JOIN brands b ON b.brand_id = m.brand_id '
            'JOIN salons s ON s.salon_id = v.salon_id'
        )
        parametry = ()
        if tekst:
            sql += ' WHERE v.vin LIKE ? OR v.color LIKE ? OR v.status LIKE ?'
            parametry = (f'%{tekst}%', f'%{tekst}%', f'%{tekst}%')
        sql += ' ORDER BY v.vehicle_id'
        self.tablica_vid.delete(*self.tablica_vid.get_children())
        self._stroki = {}
        for stroka in self.bd.vybrat(sql, parametry):
            pokaz = tuple(stroka[:10])
            iid = self.tablica_vid.insert('', 'end', values=pokaz)
            self._stroki[iid] = stroka

    def sbrosit_poisk(self):
        self.pole_poiska.delete(0, 'end')
        self.obnovit()

    def vybrat_zapis(self, sobytie=None):
        vydelenie = self.tablica_vid.selection()
        if not vydelenie:
            return
        stroka = self._stroki[vydelenie[0]]
        self.vybrannyy_id = stroka[0]
        znacheniya = {
            'vin': stroka[1],
            'model_id': stroka[10],
            'salon_id': stroka[11],
            'production_year': stroka[4],
            'color': stroka[5],
            'purchase_price': stroka[6],
            'list_price': stroka[7],
            'status': stroka[9]
        }
        for pole, znachenie in znacheniya.items():
            self.vvod[pole].delete(0, 'end')
            self.vvod[pole].insert(0, znachenie)

    def ochistit(self):
        self.vybrannyy_id = None
        for entry in self.vvod.values():
            entry.delete(0, 'end')
        self.tablica_vid.selection_remove(self.tablica_vid.selection())

    def sobrat(self):
        return {
            'vin': self.vvod['vin'].get().strip(),
            'model_id': self.vvod['model_id'].get().strip(),
            'salon_id': self.vvod['salon_id'].get().strip(),
            'production_year': self.vvod['production_year'].get().strip(),
            'color': self.vvod['color'].get().strip(),
            'purchase_price': self.vvod['purchase_price'].get().strip(),
            'list_price': self.vvod['list_price'].get().strip(),
            'status': self.vvod['status'].get().strip() or 'в наличии'
        }

    def dobavit(self):
        d = self.sobrat()
        if len(d['vin']) != 17:
            messagebox.showwarning('Внимание', 'VIN должен содержать 17 символов.')
            return
        sql = (
            'INSERT INTO vehicles '
            '(vin, model_id, salon_id, production_year, color, '
            'purchase_price, list_price, status) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
        )
        try:
            self.bd.vypolnit(sql, (
                d['vin'], d['model_id'], d['salon_id'], d['production_year'],
                d['color'], d['purchase_price'], d['list_price'], d['status']))
        except sqlite3.IntegrityError as oshibka:
            messagebox.showerror('Ошибка', f'Автомобиль не добавлен:\n{oshibka}')
            return
        self.ochistit()
        self.obnovit()

    def izmenit(self):
        if self.vybrannyy_id is None:
            messagebox.showwarning('Внимание', 'Сначала выберите запись.')
            return
        d = self.sobrat()
        sql = (
            'UPDATE vehicles SET vin=?, model_id=?, salon_id=?, production_year=?, '
            'color=?, purchase_price=?, list_price=?, status=? '
            'WHERE vehicle_id=?'
        )
        try:
            self.bd.vypolnit(sql, (
                d['vin'], d['model_id'], d['salon_id'], d['production_year'],
                d['color'], d['purchase_price'], d['list_price'], d['status'],
                self.vybrannyy_id))
        except sqlite3.IntegrityError as oshibka:
            messagebox.showerror('Ошибка', f'Запись не изменена:\n{oshibka}')
            return
        self.obnovit()

    def udalit(self):
        if self.vybrannyy_id is None:
            messagebox.showwarning('Внимание', 'Сначала выберите запись.')
            return
        if not messagebox.askyesno('Удаление', 'Удалить выбранный автомобиль?'):
            return
        try:
            self.bd.vypolnit('DELETE FROM vehicles WHERE vehicle_id = ?',
                             (self.vybrannyy_id,))
        except sqlite3.IntegrityError:
            messagebox.showerror(
                'Ошибка',
                'Автомобиль нельзя удалить: по нему есть продажа.')
            return
        self.ochistit()
        self.obnovit()


# ======================================================================
#  Вкладка «Продажи»
# ======================================================================

class VkladkaProdazhi(ttk.Frame):
    """Оформление продажи автомобиля со скидкой."""

    def __init__(self, roditel, bd):
        super().__init__(roditel, padding=8)
        self.bd = bd
        self.vybrannyy_id = None

        ramka = ttk.Frame(self)
        ramka.pack(fill='both', expand=True)
        stolbcy = ('sale_id', 'sale_date', 'vin', 'customer', 'employee',
                   'base_price', 'discount_pct', 'final_amount')
        self.tablica_vid = ttk.Treeview(ramka, columns=stolbcy,
                                        show='headings', height=10)
        podpis = {
            'sale_id': 'Код', 'sale_date': 'Дата', 'vin': 'VIN',
            'customer': 'Покупатель', 'employee': 'Менеджер',
            'base_price': 'Цена', 'discount_pct': 'Скидка %',
            'final_amount': 'Итого'
        }
        for s in stolbcy:
            self.tablica_vid.heading(s, text=podpis[s])
            self.tablica_vid.column(s, width=120 if s != 'vin' else 145, anchor='w')
        polosa = ttk.Scrollbar(ramka, orient='vertical',
                               command=self.tablica_vid.yview)
        self.tablica_vid.configure(yscrollcommand=polosa.set)
        self.tablica_vid.pack(side='left', fill='both', expand=True)
        polosa.pack(side='right', fill='y')
        self.tablica_vid.bind('<<TreeviewSelect>>', self.vybrat_zapis)

        forma = ttk.LabelFrame(self, text='Новая продажа', padding=8)
        forma.pack(fill='x', pady=8)

        ttk.Label(forma, text='Автомобиль:').grid(row=0, column=0, sticky='e', padx=4)
        self.spisok_avto = ttk.Combobox(forma, width=55, state='readonly')
        self.spisok_avto.grid(row=0, column=1, columnspan=3, sticky='w', padx=4, pady=3)
        self.spisok_avto.bind('<<ComboboxSelected>>', self.vybran_avto)

        ttk.Label(forma, text='Покупатель:').grid(row=1, column=0, sticky='e', padx=4)
        self.spisok_klientov = ttk.Combobox(forma, width=35, state='readonly')
        self.spisok_klientov.grid(row=1, column=1, sticky='w', padx=4, pady=3)

        ttk.Label(forma, text='Менеджер:').grid(row=1, column=2, sticky='e', padx=4)
        self.spisok_menedzherov = ttk.Combobox(forma, width=35, state='readonly')
        self.spisok_menedzherov.grid(row=1, column=3, sticky='w', padx=4, pady=3)

        ttk.Label(forma, text='Дата:').grid(row=2, column=0, sticky='e', padx=4)
        self.vvod_data = ttk.Entry(forma, width=14)
        self.vvod_data.grid(row=2, column=1, sticky='w', padx=4, pady=3)

        ttk.Label(forma, text='Цена:').grid(row=2, column=2, sticky='e', padx=4)
        self.vvod_cena = ttk.Entry(forma, width=14)
        self.vvod_cena.grid(row=2, column=3, sticky='w', padx=4, pady=3)

        ttk.Label(forma, text='Скидка %:').grid(row=3, column=0, sticky='e', padx=4)
        self.vvod_skidka = ttk.Entry(forma, width=10)
        self.vvod_skidka.insert(0, '0')
        self.vvod_skidka.grid(row=3, column=1, sticky='w', padx=4, pady=3)

        ttk.Label(forma, text='Итого:').grid(row=3, column=2, sticky='e', padx=4)
        self.metka_itogo = ttk.Label(forma, text='0.00', font=('Segoe UI', 10, 'bold'))
        self.metka_itogo.grid(row=3, column=3, sticky='w', padx=4, pady=3)

        knopki = ttk.Frame(self)
        knopki.pack(fill='x')
        ttk.Button(knopki, text='Посчитать итог',
                   command=self.poschitat).pack(side='left')
        ttk.Button(knopki, text='Оформить продажу',
                   command=self.oformit).pack(side='left', padx=5)
        ttk.Button(knopki, text='Обновить список',
                   command=self.obnovit).pack(side='left')

        self.zagruzit_spiski()
        self.obnovit()

    def zagruzit_spiski(self):
        avto = self.bd.vybrat(
            'SELECT v.vehicle_id, v.vin, b.name || " " || m.name, v.list_price '
            'FROM vehicles v '
            'JOIN models m ON m.model_id = v.model_id '
            'JOIN brands b ON b.brand_id = m.brand_id '
            "WHERE v.status IN ('в наличии', 'зарезервирован') "
            'ORDER BY v.vehicle_id')
        self._avto = avto
        self.spisok_avto['values'] = [
            f'{r[0]} | {r[1]} | {r[2]} | {r[3]}' for r in avto]

        klienty = self.bd.vybrat(
            'SELECT customer_id, last_name || " " || first_name, phone '
            'FROM customers ORDER BY customer_id')
        self._klienty = klienty
        self.spisok_klientov['values'] = [
            f'{r[0]} | {r[1]} | {r[2]}' for r in klienty]

        sotr = self.bd.vybrat(
            'SELECT employee_id, last_name || " " || first_name, position '
            'FROM employees ORDER BY employee_id')
        self._sotr = sotr
        self.spisok_menedzherov['values'] = [
            f'{r[0]} | {r[1]} | {r[2]}' for r in sotr]

    def vybran_avto(self, sobytie=None):
        indeks = self.spisok_avto.current()
        if indeks < 0:
            return
        cena = self._avto[indeks][3]
        self.vvod_cena.delete(0, 'end')
        self.vvod_cena.insert(0, str(cena))
        self.poschitat()

    def poschitat(self):
        try:
            cena = float(self.vvod_cena.get().replace(',', '.') or 0)
            skidka = float(self.vvod_skidka.get().replace(',', '.') or 0)
        except ValueError:
            messagebox.showwarning('Внимание', 'Цена и скидка должны быть числами.')
            return
        itogo = round(cena * (100 - skidka) / 100.0, 2)
        self.metka_itogo.configure(text=f'{itogo:.2f}')

    def obnovit(self):
        sql = (
            'SELECT s.sale_id, s.sale_date, v.vin, '
            'c.last_name || " " || c.first_name, '
            'e.last_name || " " || e.first_name, '
            's.base_price, s.discount_pct, s.final_amount '
            'FROM sales s '
            'JOIN vehicles v ON v.vehicle_id = s.vehicle_id '
            'JOIN customers c ON c.customer_id = s.customer_id '
            'JOIN employees e ON e.employee_id = s.employee_id '
            'ORDER BY s.sale_id'
        )
        self.tablica_vid.delete(*self.tablica_vid.get_children())
        for stroka in self.bd.vybrat(sql):
            self.tablica_vid.insert('', 'end', values=tuple(stroka))
        self.zagruzit_spiski()

    def vybrat_zapis(self, sobytie=None):
        vydelenie = self.tablica_vid.selection()
        if not vydelenie:
            return
        self.vybrannyy_id = self.tablica_vid.item(vydelenie[0])['values'][0]

    def oformit(self):
        if self.spisok_avto.current() < 0:
            messagebox.showwarning('Внимание', 'Выберите автомобиль.')
            return
        if self.spisok_klientov.current() < 0:
            messagebox.showwarning('Внимание', 'Выберите покупателя.')
            return
        if self.spisok_menedzherov.current() < 0:
            messagebox.showwarning('Внимание', 'Выберите менеджера.')
            return
        data = self.vvod_data.get().strip()
        if not data:
            messagebox.showwarning('Внимание', 'Укажите дату продажи.')
            return
        try:
            cena = float(self.vvod_cena.get().replace(',', '.'))
            skidka = float(self.vvod_skidka.get().replace(',', '.') or 0)
        except ValueError:
            messagebox.showwarning('Внимание', 'Цена и скидка должны быть числами.')
            return
        if skidka < 0 or skidka > 100:
            messagebox.showwarning('Внимание', 'Скидка должна быть от 0 до 100 %.')
            return

        vehicle_id = self._avto[self.spisok_avto.current()][0]
        status = self.bd.vybrat(
            'SELECT status FROM vehicles WHERE vehicle_id = ?', (vehicle_id,))[0][0]
        if status == 'продан':
            messagebox.showerror('Ошибка', 'Этот автомобиль уже продан.')
            return

        customer_id = self._klienty[self.spisok_klientov.current()][0]
        employee_id = self._sotr[self.spisok_menedzherov.current()][0]

        try:
            self.bd.vypolnit(
                'INSERT INTO sales (vehicle_id, customer_id, employee_id, '
                'sale_date, base_price, discount_pct) VALUES (?, ?, ?, ?, ?, ?)',
                (vehicle_id, customer_id, employee_id, data, cena, skidka))
            self.bd.vypolnit(
                "UPDATE vehicles SET status = 'продан' WHERE vehicle_id = ?",
                (vehicle_id,))
        except sqlite3.IntegrityError as oshibka:
            messagebox.showerror('Ошибка', f'Продажа не оформлена:\n{oshibka}')
            return

        self.poschitat()
        messagebox.showinfo(
            'Готово',
            f'Продажа оформлена. Итоговая сумма: {self.metka_itogo.cget("text")} руб.')
        self.obnovit()


# ======================================================================
#  Вкладка «Платежи»
# ======================================================================

class VkladkaPlatezhi(ttk.Frame):
    """Приём платежей по продажам с контролем суммы оплаты."""

    def __init__(self, roditel, bd):
        super().__init__(roditel, padding=8)
        self.bd = bd
        self.vybrannyy_id = None

        ramka = ttk.Frame(self)
        ramka.pack(fill='both', expand=True)
        stolbcy = ('payment_id', 'sale_id', 'payment_date', 'amount',
                   'payment_method', 'vin')
        self.tablica_vid = ttk.Treeview(ramka, columns=stolbcy,
                                        show='headings', height=10)
        podpis = {
            'payment_id': 'Код', 'sale_id': 'Продажа', 'payment_date': 'Дата',
            'amount': 'Сумма', 'payment_method': 'Способ', 'vin': 'VIN'
        }
        for s in stolbcy:
            self.tablica_vid.heading(s, text=podpis[s])
            self.tablica_vid.column(s, width=120, anchor='w')
        polosa = ttk.Scrollbar(ramka, orient='vertical',
                               command=self.tablica_vid.yview)
        self.tablica_vid.configure(yscrollcommand=polosa.set)
        self.tablica_vid.pack(side='left', fill='both', expand=True)
        polosa.pack(side='right', fill='y')
        self.tablica_vid.bind('<<TreeviewSelect>>', self.vybrat_zapis)

        forma = ttk.LabelFrame(self, text='Новый платёж', padding=8)
        forma.pack(fill='x', pady=8)

        ttk.Label(forma, text='Продажа:').grid(row=0, column=0, sticky='e', padx=4)
        self.spisok_prodazh = ttk.Combobox(forma, width=60, state='readonly')
        self.spisok_prodazh.grid(row=0, column=1, columnspan=3, sticky='w', padx=4)
        self.spisok_prodazh.bind('<<ComboboxSelected>>', self.pokazat_dolg)

        ttk.Label(forma, text='Дата:').grid(row=1, column=0, sticky='e', padx=4)
        self.vvod_data = ttk.Entry(forma, width=14)
        self.vvod_data.grid(row=1, column=1, sticky='w', padx=4, pady=3)

        ttk.Label(forma, text='Сумма:').grid(row=1, column=2, sticky='e', padx=4)
        self.vvod_summa = ttk.Entry(forma, width=14)
        self.vvod_summa.grid(row=1, column=3, sticky='w', padx=4, pady=3)

        ttk.Label(forma, text='Способ:').grid(row=2, column=0, sticky='e', padx=4)
        self.spisok_sposobov = ttk.Combobox(
            forma, width=18, state='readonly',
            values=('наличные', 'карта', 'перевод'))
        self.spisok_sposobov.current(1)
        self.spisok_sposobov.grid(row=2, column=1, sticky='w', padx=4, pady=3)

        self.metka_dolga = ttk.Label(forma, text='')
        self.metka_dolga.grid(row=2, column=2, columnspan=2, sticky='w', padx=4)

        knopki = ttk.Frame(self)
        knopki.pack(fill='x')
        ttk.Button(knopki, text='Принять платёж',
                   command=self.prinyat).pack(side='left')
        ttk.Button(knopki, text='Удалить платёж',
                   command=self.udalit).pack(side='left', padx=5)
        ttk.Button(knopki, text='Обновить', command=self.obnovit).pack(side='left')

        self.obnovit()

    def zagruzit_prodazhi(self):
        rows = self.bd.vybrat(
            'SELECT s.sale_id, v.vin, s.final_amount, '
            'IFNULL((SELECT SUM(amount) FROM payments p WHERE p.sale_id = s.sale_id), 0) '
            'FROM sales s JOIN vehicles v ON v.vehicle_id = s.vehicle_id '
            'ORDER BY s.sale_id')
        self._prodazhi = rows
        self.spisok_prodazh['values'] = [
            f'{r[0]} | {r[1]} | итог {r[2]} | оплачено {r[3]}' for r in rows]

    def pokazat_dolg(self, sobytie=None):
        indeks = self.spisok_prodazh.current()
        if indeks < 0:
            return
        r = self._prodazhi[indeks]
        dolg = round(float(r[2]) - float(r[3]), 2)
        self.metka_dolga.configure(text=f'Остаток к оплате: {dolg:.2f} руб.')
        self.vvod_summa.delete(0, 'end')
        if dolg > 0:
            self.vvod_summa.insert(0, f'{dolg:.2f}')

    def obnovit(self):
        sql = (
            'SELECT p.payment_id, p.sale_id, p.payment_date, p.amount, '
            'p.payment_method, v.vin '
            'FROM payments p '
            'JOIN sales s ON s.sale_id = p.sale_id '
            'JOIN vehicles v ON v.vehicle_id = s.vehicle_id '
            'ORDER BY p.payment_id'
        )
        self.tablica_vid.delete(*self.tablica_vid.get_children())
        for stroka in self.bd.vybrat(sql):
            self.tablica_vid.insert('', 'end', values=tuple(stroka))
        self.zagruzit_prodazhi()

    def vybrat_zapis(self, sobytie=None):
        vydelenie = self.tablica_vid.selection()
        if not vydelenie:
            return
        self.vybrannyy_id = self.tablica_vid.item(vydelenie[0])['values'][0]

    def prinyat(self):
        if self.spisok_prodazh.current() < 0:
            messagebox.showwarning('Внимание', 'Выберите продажу.')
            return
        data = self.vvod_data.get().strip()
        if not data:
            messagebox.showwarning('Внимание', 'Укажите дату платежа.')
            return
        try:
            summa = float(self.vvod_summa.get().replace(',', '.'))
        except ValueError:
            messagebox.showwarning('Внимание', 'Сумма должна быть числом.')
            return
        if summa <= 0:
            messagebox.showwarning('Внимание', 'Сумма должна быть больше нуля.')
            return

        r = self._prodazhi[self.spisok_prodazh.current()]
        sale_id = r[0]
        dolg = round(float(r[2]) - float(r[3]), 2)
        if summa - dolg > 0.01:
            messagebox.showerror(
                'Ошибка',
                f'Сумма платежа ({summa:.2f}) больше остатка ({dolg:.2f}).')
            return

        sposob = self.spisok_sposobov.get()
        try:
            self.bd.vypolnit(
                'INSERT INTO payments (sale_id, payment_date, amount, payment_method) '
                'VALUES (?, ?, ?, ?)',
                (sale_id, data, summa, sposob))
        except sqlite3.IntegrityError as oshibka:
            messagebox.showerror('Ошибка', f'Платёж не принят:\n{oshibka}')
            return
        messagebox.showinfo('Готово', 'Платёж принят.')
        self.obnovit()

    def udalit(self):
        if self.vybrannyy_id is None:
            messagebox.showwarning('Внимание', 'Сначала выберите платёж.')
            return
        if not messagebox.askyesno('Удаление', 'Удалить выбранный платёж?'):
            return
        self.bd.vypolnit('DELETE FROM payments WHERE payment_id = ?',
                         (self.vybrannyy_id,))
        self.vybrannyy_id = None
        self.obnovit()


# ======================================================================
#  Вкладка «Отчёты»
# ======================================================================

class VkladkaOtchety(ttk.Frame):
    """Отчёты по работе сети автосалонов."""

    OTCHETY = (
        'Наличие автомобилей',
        'Продажи за период',
        'Продажи по менеджерам',
        'Оплата продаж',
    )

    def __init__(self, roditel, bd):
        super().__init__(roditel, padding=8)
        self.bd = bd

        panel = ttk.Frame(self)
        panel.pack(fill='x', pady=(0, 6))
        ttk.Label(panel, text='Отчёт:').pack(side='left')
        self.spisok_otchetov = ttk.Combobox(
            panel, width=40, state='readonly', values=self.OTCHETY)
        self.spisok_otchetov.current(0)
        self.spisok_otchetov.pack(side='left', padx=5)
        self.spisok_otchetov.bind('<<ComboboxSelected>>', self.podstavit_parametry)

        ttk.Label(panel, text='Параметр 1:').pack(side='left', padx=(10, 2))
        self.parametr1 = ttk.Entry(panel, width=14)
        self.parametr1.pack(side='left')

        ttk.Label(panel, text='Параметр 2:').pack(side='left', padx=(10, 2))
        self.parametr2 = ttk.Entry(panel, width=14)
        self.parametr2.pack(side='left')

        ttk.Button(panel, text='Построить отчёт',
                   command=self.postroit).pack(side='left', padx=8)

        self.podskazka = ttk.Label(self, foreground='#444444', text='')
        self.podskazka.pack(fill='x', pady=(0, 6))

        self.tablica_vid = ttk.Treeview(self, show='headings', height=16)
        self.tablica_vid.pack(fill='both', expand=True)
        self.itog = ttk.Label(self, text='', font=('Segoe UI', 10, 'bold'))
        self.itog.pack(fill='x', pady=6)

        self.podstavit_parametry()
        self.postroit()

    def podstavit_parametry(self, sobytie=None):
        nazvanie = self.spisok_otchetov.get()
        self.parametr1.delete(0, 'end')
        self.parametr2.delete(0, 'end')
        if nazvanie == self.OTCHETY[0]:
            self.parametr1.insert(0, 'в наличии')
            podskazka = 'Параметр 1 — статус: в наличии / зарезервирован / продан (или пусто).'
        elif nazvanie == self.OTCHETY[1]:
            granicy = self.bd.vybrat(
                'SELECT MIN(sale_date), MAX(sale_date) FROM sales')[0]
            self.parametr1.insert(0, granicy[0] or '')
            self.parametr2.insert(0, granicy[1] or '')
            podskazka = 'Параметр 1 — начало периода, параметр 2 — конец периода.'
        else:
            podskazka = 'Этот отчёт строится по всем данным, параметры не нужны.'
        self.podskazka.configure(text=podskazka)

    def postroit(self):
        nazvanie = self.spisok_otchetov.get()
        p1 = self.parametr1.get().strip()
        p2 = self.parametr2.get().strip()

        if nazvanie == self.OTCHETY[0]:
            podpisi = ('Салон', 'Марка', 'Модель', 'VIN', 'Год', 'Цвет',
                       'Цена', 'Маржа', 'Статус')
            sql = (
                'SELECT s.name, b.name, m.name, v.vin, v.production_year, '
                'v.color, v.list_price, v.planned_margin, v.status '
                'FROM vehicles v '
                'JOIN salons s ON s.salon_id = v.salon_id '
                'JOIN models m ON m.model_id = v.model_id '
                'JOIN brands b ON b.brand_id = m.brand_id'
            )
            parametry = ()
            if p1:
                sql += ' WHERE v.status = ?'
                parametry = (p1,)
            sql += ' ORDER BY s.name, b.name, m.name'
            dannye = self.bd.vybrat(sql, parametry)
            itog = f'Автомобилей в отборе: {len(dannye)}'

        elif nazvanie == self.OTCHETY[1]:
            podpisi = ('Дата', 'VIN', 'Покупатель', 'Менеджер', 'Скидка %', 'Итого')
            sql = (
                'SELECT s.sale_date, v.vin, '
                'c.last_name || " " || c.first_name, '
                'e.last_name || " " || e.first_name, '
                's.discount_pct, s.final_amount '
                'FROM sales s '
                'JOIN vehicles v ON v.vehicle_id = s.vehicle_id '
                'JOIN customers c ON c.customer_id = s.customer_id '
                'JOIN employees e ON e.employee_id = s.employee_id '
                'WHERE s.sale_date BETWEEN ? AND ? '
                'ORDER BY s.sale_date'
            )
            dannye = self.bd.vybrat(sql, (p1, p2))
            suma = sum(float(r[5]) for r in dannye) if dannye else 0
            itog = f'Продаж: {len(dannye)}; сумма: {suma:.2f} руб.'

        elif nazvanie == self.OTCHETY[2]:
            podpisi = ('Менеджер', 'Должность', 'Салон', 'Продаж', 'Сумма, руб.')
            sql = (
                'SELECT e.last_name || " " || e.first_name, e.position, s.name, '
                'COUNT(sa.sale_id), ROUND(IFNULL(SUM(sa.final_amount), 0), 2) '
                'FROM employees e '
                'JOIN salons s ON s.salon_id = e.salon_id '
                'LEFT JOIN sales sa ON sa.employee_id = e.employee_id '
                'GROUP BY e.employee_id '
                'ORDER BY COUNT(sa.sale_id) DESC'
            )
            dannye = self.bd.vybrat(sql)
            itog = f'Менеджеров: {len(dannye)}'

        else:
            podpisi = ('Продажа', 'VIN', 'Сумма продажи', 'Оплачено', 'Долг')
            sql = (
                'SELECT s.sale_id, v.vin, s.final_amount, '
                'IFNULL(SUM(p.amount), 0), '
                'ROUND(s.final_amount - IFNULL(SUM(p.amount), 0), 2) '
                'FROM sales s '
                'JOIN vehicles v ON v.vehicle_id = s.vehicle_id '
                'LEFT JOIN payments p ON p.sale_id = s.sale_id '
                'GROUP BY s.sale_id '
                'ORDER BY s.sale_id'
            )
            dannye = self.bd.vybrat(sql)
            dolg = sum(float(r[4]) for r in dannye) if dannye else 0
            itog = f'Продаж: {len(dannye)}; суммарный долг: {dolg:.2f} руб.'

        self.tablica_vid.delete(*self.tablica_vid.get_children())
        self.tablica_vid['columns'] = podpisi
        for podpis in podpisi:
            self.tablica_vid.heading(podpis, text=podpis)
            self.tablica_vid.column(podpis, width=130, anchor='w')
        for stroka in dannye:
            self.tablica_vid.insert('', 'end', values=tuple(stroka))
        self.itog.configure(text=itog)


# ======================================================================
#  Главное окно
# ======================================================================

class GlavnoeOkno(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title('Информационная система «Сеть автосалонов»')
        self.geometry('1150x720')
        self.bd = BazaDannyh(FAYL_BD)

        zagolovok = ttk.Label(
            self, text='Информационная система «Сеть автосалонов»',
            font=('Segoe UI', 14, 'bold'), padding=8)
        zagolovok.pack()

        vkladki = ttk.Notebook(self)
        vkladki.pack(fill='both', expand=True, padx=8, pady=8)

        vkladki.add(VkladkaSpravochnik(
            vkladki, self.bd, 'salons', 'salon_id',
            ['name', 'city', 'address', 'phone'],
            {'name': 'Название', 'city': 'Город', 'address': 'Адрес',
             'phone': 'Телефон'},
            ['name', 'city', 'address'],
            {'salon_id': 50, 'name': 160, 'city': 140, 'address': 220,
             'phone': 140}), text='Салоны')

        vkladki.add(VkladkaSpravochnik(
            vkladki, self.bd, 'brands', 'brand_id',
            ['name', 'country'],
            {'name': 'Марка', 'country': 'Страна'},
            ['name', 'country'],
            {'brand_id': 50, 'name': 160, 'country': 140}), text='Марки')

        vkladki.add(VkladkaSpravochnik(
            vkladki, self.bd, 'models', 'model_id',
            ['brand_id', 'name', 'body_type'],
            {'brand_id': 'Код марки', 'name': 'Модель', 'body_type': 'Кузов'},
            ['name', 'body_type'],
            {'model_id': 50, 'brand_id': 80, 'name': 160,
             'body_type': 120}), text='Модели')

        vkladki.add(VkladkaAvtomobili(vkladki, self.bd), text='Автомобили')

        vkladki.add(VkladkaSpravochnik(
            vkladki, self.bd, 'customers', 'customer_id',
            ['last_name', 'first_name', 'phone', 'email'],
            {'last_name': 'Фамилия', 'first_name': 'Имя', 'phone': 'Телефон',
             'email': 'E-mail'},
            ['last_name', 'first_name', 'phone'],
            {'customer_id': 50, 'last_name': 120, 'first_name': 120,
             'phone': 140, 'email': 180}), text='Клиенты')

        vkladki.add(VkladkaSpravochnik(
            vkladki, self.bd, 'employees', 'employee_id',
            ['salon_id', 'last_name', 'first_name', 'position'],
            {'salon_id': 'Код салона', 'last_name': 'Фамилия',
             'first_name': 'Имя', 'position': 'Должность'},
            ['last_name', 'first_name', 'position'],
            {'employee_id': 50, 'salon_id': 80, 'last_name': 120,
             'first_name': 120, 'position': 180}), text='Сотрудники')

        vkladki.add(VkladkaProdazhi(vkladki, self.bd), text='Продажи')
        vkladki.add(VkladkaPlatezhi(vkladki, self.bd), text='Платежи')
        vkladki.add(VkladkaOtchety(vkladki, self.bd), text='Отчёты')

        self.protocol('WM_DELETE_WINDOW', self.zakryt)

    def zakryt(self):
        self.bd.zakryt()
        self.destroy()


if __name__ == '__main__':
    GlavnoeOkno().mainloop()
