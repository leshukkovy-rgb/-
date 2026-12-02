# -*- coding: utf-8 -*-
# Калькулятор гибки — мобильная версия таблицы v3 (Kivy)

import json, os
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView

# ---------- СПРАВОЧНИК (данные из таблицы v3) ----------
# (толщина_от_искл, толщина_до_вкл, площадь_от_искл, площадь_до_вкл, цена_за_гиб, время_мин)
PRICE_ROWS = [
    (0.0, 2.0, 0.00, 0.30, 1.11, 0.210),
    (0.0, 2.0, 0.30, 0.70, 1.53, 0.290),
    (0.0, 2.0, 0.70, 1.30, 2.86, 0.540),
    (0.0, 2.0, 1.30, 2.00, 4.41, 0.830),
    (0.0, 2.0, 2.00, 2.50, 5.47, 1.030),
    (0.0, 2.0, 2.50, 3.00, 6.61, 1.240),
    (2.0, 4.0, 0.00, 0.30, 2.27, 0.430),
    (2.0, 4.0, 0.30, 0.70, 3.08, 0.580),
    (2.0, 4.0, 0.70, 1.30, 5.67, 1.070),
    (2.0, 4.0, 1.30, 2.00, 8.82, 1.650),
    (2.0, 4.0, 2.00, 2.50, 10.95, 2.070),
    (2.0, 4.0, 2.50, 3.00, 13.23, 2.480),
    (4.0, 6.0, 0.00, 0.30, 3.82, 0.720),
    (4.0, 6.0, 0.30, 0.70, 4.60, 0.870),
    (4.0, 6.0, 0.70, 1.30, 8.58, 1.610),
    (4.0, 6.0, 1.30, 3.00, 13.23, 2.480),
    (6.0, 8.0, 0.00, 0.70, 6.10, 1.160),
    (6.0, 8.0, 0.70, 1.30, 11.34, 2.150),
    (8.0, 12.0, 0.00, 0.70, 6.90, 1.300),
    (8.0, 12.0, 0.70, 1.30, 12.70, 2.420),
]

K_QTY = [
    (1, 3.00), (11, 2.00), (21, 1.00), (31, 1.00), (41, 1.00),
    (51, 0.95), (61, 0.92), (71, 0.90), (81, 0.85), (91, 0.82),
    (101, 0.80), (201, 0.80), (301, 0.80), (401, 0.75), (501, 0.75),
    (601, 0.75), (701, 0.75), (801, 0.72), (901, 0.72), (1001, 0.70),
]

K_BENDS = [
    (1, 1.0), (101, 1.0), (201, 1.0), (301, 1.0), (401, 1.0),
    (501, 1.0), (601, 1.0), (701, 1.0), (801, 1.0), (901, 1.0),
    (1001, 0.9), (2001, 0.9), (3001, 0.85), (4001, 0.8), (5001, 0.75),
    (6001, 0.7), (7001, 0.65), (8001, 0.6), (9001, 0.55), (10001, 0.5),
]

def step_coef(table, value):
    result = table[0][1]
    for low, coef in table:
        if value >= low:
            result = coef
        else:
            break
    return result

def find_price(thickness, area):
    for t0, t1, a0, a1, price, minutes in PRICE_ROWS:
        if t0 < thickness <= t1 and a0 < area <= a1:
            return price, minutes
    return None, None

def calc(thickness, area, bends, qty):
    price, minutes = find_price(thickness, area)
    if price is None or qty < 1 or bends < 1:
        return None
    total_bends = bends * qty
    k_qty = step_coef(K_QTY, qty)
    k_bends = step_coef(K_BENDS, total_bends)
    base = round(price * bends * qty, 2)
    total = round(base * k_qty * k_bends, 2)
    hours = round(minutes * total_bends / 60.0, 2)
    rph = round(total / hours, 2) if hours > 0 else 0
    return dict(price=price, minutes=minutes, total_bends=total_bends,
                base=base, k_qty=k_qty, k_bends=k_bends,
                total=total, hours=hours, rph=rph)

def boundaries(table):
    out = []
    prev = table[0][1]
    for low, coef in table:
        if coef < prev:
            out.append(low)
        prev = coef
    return out

def optimize(thickness, area, bends, qty):
    # Смысл оптимизатора: найти "обрывы" коэффициента НИЖЕ плана.
    # Иногда сделав МЕНЬШЕ деталей, получаешь БОЛЬШЕ денег (101 -> 100, 334 -> 333).
    # Варианты больше плана не рассматриваем: больше деталей — и так больше денег.
    plan = calc(thickness, area, bends, qty)
    if plan is None:
        return None
    candidates = {qty}
    for b in boundaries(K_QTY):
        if 1 <= b - 1 <= qty:
            candidates.add(b - 1)
    for b in boundaries(K_BENDS):
        q = (b - 1) // bends
        if 1 <= q <= qty:
            candidates.add(q)
    best_qty, best_total = qty, plan["total"]
    for q in candidates:
        r = calc(thickness, area, bends, q)
        if r and r["total"] > best_total:
            best_qty, best_total = q, r["total"]
    return dict(plan=plan, best_qty=best_qty, best_total=best_total,
                gain=round(best_total - plan["total"], 2))

# ---------- ИНТЕРФЕЙС ----------
class CalcApp(App):
    title = "Калькулятор гибки"

    def build(self):
        self.history_file = os.path.join(self.user_data_dir, "history.json")
        self.history = self.load_history()

        root = BoxLayout(orientation="vertical", padding=12, spacing=8)
        root.add_widget(Label(text="Калькулятор гибки", size_hint=(1, None),
                              height=32, bold=True, font_size="20sp"))

        grid = GridLayout(cols=2, size_hint=(1, None), height=200, spacing=6)
        self.inputs = {}
        for key, label in [("t", "Толщина, мм"), ("a", "Площадь"),
                           ("b", "Гибов в детали"), ("q", "Количество штук")]:
            grid.add_widget(Label(text=label, halign="left", valign="middle",
                                  size_hint=(1, None), height=40))
            ti = TextInput(multiline=False, input_filter="float",
                           size_hint=(1, None), height=40)
            self.inputs[key] = ti
            grid.add_widget(ti)
        root.add_widget(grid)

        btn = Button(text="РАССЧИТАТЬ", size_hint=(1, None), height=48)
        btn.bind(on_press=self.on_calc)
        root.add_widget(btn)

        self.result = Label(text="", halign="left", valign="top", size_hint=(1, 1.2))
        self.result.bind(width=lambda w, _: setattr(w, "text_size", (w.width, None)))
        root.add_widget(self.result)

        root.add_widget(Label(text="История (последние 20):",
                              size_hint=(1, None), height=24))
        self.hist_label = Label(text="", halign="left", valign="top", size_hint=(1, 1))
        self.hist_label.bind(width=lambda w, _: setattr(w, "text_size", (w.width, None)))
        scroll = ScrollView()
        scroll.add_widget(self.hist_label)
        root.add_widget(scroll)
        self.refresh_history()
        return root

    def to_float(self, key):
        try:
            v = float(self.inputs[key].text.replace(",", "."))
            return v if v > 0 else None
        except ValueError:
            return None

    def on_calc(self, *_):
        t, a, b, q = (self.to_float(k) for k in ("t", "a", "b", "q"))
        if None in (t, a, b, q):
            self.result.text = "Заполните все 4 поля числами."
            return
        res = optimize(t, a, int(b), int(q))
        if res is None:
            self.result.text = ("Такая толщина/площадь вне справочника.\n"
                                "Проверьте значения и дополните список PRICE_ROWS.")
            return
        p, opt = res["plan"], res
        self.result.text = (
            "Цена за гиб: {p:.2f} руб   Время на гиб: {m:.3f} мин\n"
            "Гибов всего: {tb}   База: {b:.2f} руб\n"
            "Коэф. по штукам: {kq:.2f}   Коэф. по гибам: {kb:.2f}\n"
            "ИТОГО позиции: {t:.2f} руб   ({r:.2f} руб/час)\n\n"
            "РЕКОМЕНДАЦИЯ: {rq} шт -> {rt:.2f} руб\n"
        ).format(p=p["price"], m=p["minutes"], tb=p["total_bends"],
                 b=p["base"], kq=p["k_qty"], kb=p["k_bends"],
                 t=p["total"], r=p["rph"], rq=opt["best_qty"], rt=opt["best_total"])
        self.result.text += ("Выгода: +{g:.2f} руб".format(g=opt["gain"])
                             if opt["gain"] > 0 else "План оптимален.")
        self.history.insert(0, "{t} мм | {a} | {b} гиба | {q} шт = {s:.2f} руб".format(
            t=t, a=a, b=int(b), q=int(q), s=p["total"]))
        self.history = self.history[:20]
        self.save_history()
        self.refresh_history()

    def load_history(self):
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def save_history(self):
        try:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False)
        except Exception:
            pass

    def refresh_history(self):
        self.hist_label.text = "\n".join(self.history) or "Пока пусто."

if __name__ == "__main__":
    CalcApp().run()
