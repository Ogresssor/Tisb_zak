"""Проверка работы приложения: продажи, платежи, поиск и отчёты.
Диалоговые окна перехватываются, чтобы не блокировать проверку."""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autosalon

soobshcheniya = []
autosalon.messagebox.showinfo = lambda t, m, **k: soobshcheniya.append(('инфо', t, m))
autosalon.messagebox.showerror = lambda t, m, **k: soobshcheniya.append(('ОШИБКА', t, m))
autosalon.messagebox.showwarning = lambda t, m, **k: soobshcheniya.append(('предупр', t, m))
autosalon.messagebox.askyesno = lambda t, m, **k: True

okno = autosalon.GlavnoeOkno()
okno.update()
nb = [w for w in okno.winfo_children() if w.winfo_class() == 'TNotebook'][0]
vkladki = {nb.tab(t, 'text'): nb.nametowidget(t) for t in nb.tabs()}
print('Вкладки:', list(vkladki.keys()))


def snimok(imya):
    okno.update()
    okno.update_idletasks()
    time.sleep(0.4)
    okno.update()
    subprocess.run(
        ['import', '-window', 'root', '-crop', '1150x720+0+0', '+repage', imya],
        check=True)


# --- 1. Наличие записей ---
counts = {}
for tablica in ('salons', 'brands', 'models', 'vehicles', 'customers',
                'employees', 'sales', 'payments'):
    counts[tablica] = okno.bd.vybrat(f'SELECT COUNT(*) FROM {tablica}')[0][0]
print('1) Число записей:', counts)
assert all(v >= 10 for v in counts.values())

# --- 2. Вычисляемые столбцы ---
margin = okno.bd.vybrat(
    'SELECT planned_margin FROM vehicles WHERE vehicle_id = 2')[0][0]
final = okno.bd.vybrat(
    'SELECT final_amount FROM sales WHERE sale_id = 1')[0][0]
print(f'2) Маржа авто №2 = {margin}; итог продажи №1 = {final}')

# --- 3. Поиск в справочнике ---
m = vkladki['Марки']
nb.select(nb.tabs()[1])
m.pole_poiska.insert(0, 'Toyota')
m.obnovit()
najdeno = len(m.tablica_vid.get_children())
print(f'3) Поиск «Toyota» в марках: найдено {najdeno}')

# --- 4. Вкладка автомобилей + снимок ---
a = vkladki['Автомобили']
nb.select(nb.tabs()[3])
a.obnovit()
print(f'4) Автомобилей на вкладке: {len(a.tablica_vid.get_children())}')
snimok('ekran_avtomobili.png')

# --- 5. Попытка продать уже проданный автомобиль ---
p = vkladki['Продажи']
nb.select(nb.tabs()[6])
# выбираем первый доступный автомобиль из списка (непроданный)
if p.spisok_avto['values']:
    p.spisok_avto.current(0)
    p.vybran_avto()
    p.spisok_klientov.current(0)
    p.spisok_menedzherov.current(0)
    p.vvod_data.delete(0, 'end')
    p.vvod_data.insert(0, '2025-12-05')
    p.vvod_skidka.delete(0, 'end')
    p.vvod_skidka.insert(0, '2')
    p.poschitat()
    kolvo_do = len(p.bd.vybrat('SELECT sale_id FROM sales'))
    soobshcheniya.clear()
    p.oformit()
    kolvo_posle = len(p.bd.vybrat('SELECT sale_id FROM sales'))
    print(f'5) Оформление продажи: было {kolvo_do}, стало {kolvo_posle}; '
          f'сообщение: {soobshcheniya[-1][2] if soobshcheniya else "-"}')
else:
    print('5) Нет доступных автомобилей для продажи')

# --- 6. Повторная продажа того же авто ---
soobshcheniya.clear()
# вручную пробуем вставить продажу уже проданного vehicle_id=1
try:
    okno.bd.vypolnit(
        'INSERT INTO sales (vehicle_id, customer_id, employee_id, sale_date, '
        'base_price, discount_pct) VALUES (1, 1, 1, "2025-12-06", 100, 0)')
    print('6) Повторная продажа vehicle_id=1: неожиданно прошла')
except Exception as e:
    print(f'6) Повторная продажа vehicle_id=1 отклонена: {e}')

# --- 7. Платёж с превышением долга ---
pl = vkladki['Платежи']
nb.select(nb.tabs()[7])
pl.obnovit()
# ищем продажу с долгом (продажа 12 оплачена частично)
indeks = None
for i, r in enumerate(pl._prodazhi):
    if float(r[2]) - float(r[3]) > 1:
        indeks = i
        break
if indeks is not None:
    pl.spisok_prodazh.current(indeks)
    pl.pokazat_dolg()
    dolg = float(pl._prodazhi[indeks][2]) - float(pl._prodazhi[indeks][3])
    pl.vvod_data.delete(0, 'end')
    pl.vvod_data.insert(0, '2025-12-05')
    pl.vvod_summa.delete(0, 'end')
    pl.vvod_summa.insert(0, str(round(dolg + 10000, 2)))
    soobshcheniya.clear()
    pl.prinyat()
    print(f'7) Платёж больше долга -> {soobshcheniya[-1][0]}: {soobshcheniya[-1][2]}')
else:
    print('7) Продаж с долгом не найдено')

# --- 8. Отчёты + снимок ---
o = vkladki['Отчёты']
nb.select(nb.tabs()[8])
for nomer, nazvanie in enumerate(o.OTCHETY):
    o.spisok_otchetov.current(nomer)
    o.podstavit_parametry()
    o.postroit()
    strok = len(o.tablica_vid.get_children())
    print(f'8.{nomer + 1}) Отчёт «{nazvanie}»: строк {strok}; {o.itog.cget("text")}')
snimok('ekran_otchety.png')

# --- 9. Запрет удаления связанной записи ---
soobshcheniya.clear()
salon = vkladki['Салоны']
salon.vybrannyy_id = 1
salon.udalit()
print(f'9) Удаление салона №1 -> {soobshcheniya[-1][0]}: {soobshcheniya[-1][2]}')

# --- 10. Добавление и удаление марки ---
marki = vkladki['Марки']
nb.select(nb.tabs()[1])
marki.vvod['name'].insert(0, 'TestBrand')
marki.vvod['country'].insert(0, 'Тест')
marki.dobavit()
vsego = len(marki.tablica_vid.get_children())
marki.vybrannyy_id = marki.bd.vybrat(
    "SELECT brand_id FROM brands WHERE name='TestBrand'")[0][0]
marki.udalit()
posle = len(marki.tablica_vid.get_children())
print(f'10) Справочник марок: после добавления {vsego}, после удаления {posle}')

okno.zakryt()
print('Проверка завершена.')
