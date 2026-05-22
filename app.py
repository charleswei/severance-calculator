"""离职赔偿金计算器 — Tkinter 桌面应用。"""

from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from calculator import calc_compensation, format_currency

CITIES_PATH = Path(__file__).parent / "cities.json"


def load_cities() -> list[dict]:
    with CITIES_PATH.open(encoding="utf-8") as f:
        return json.load(f)


class SeveranceApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.cities = load_cities()
        self.city_by_name = {c["name"]: c for c in self.cities}
        self._build_ui()
        self._on_city_change()

    def _build_ui(self) -> None:
        self.root.title("离职赔偿金计算器")
        self.root.geometry("480x620")
        self.root.configure(padx=20, pady=20)

        font_label = ("PingFang SC", 10, "bold")
        font_entry = ("PingFang SC", 11)
        font_hint = ("PingFang SC", 8)
        font_result = ("Menlo", 10)

        ttk.Label(self.root, text="选择城市：", font=font_label).pack(anchor="w")
        city_names = [c["name"] for c in self.cities]
        self.city_var = tk.StringVar(value=city_names[0])
        self.city_combo = ttk.Combobox(
            self.root,
            textvariable=self.city_var,
            values=city_names,
            state="readonly",
            font=font_entry,
            width=38,
        )
        self.city_combo.pack(pady=(4, 8))
        self.city_combo.bind("<<ComboboxSelected>>", lambda _: self._on_city_change())

        self.lbl_avg = ttk.Label(self.root, text="", font=font_entry)
        self.lbl_avg.pack(anchor="w")
        self.lbl_cap = ttk.Label(self.root, text="", font=font_entry)
        self.lbl_cap.pack(anchor="w", pady=(0, 4))
        self.lbl_source = ttk.Label(self.root, text="", font=font_hint, foreground="gray")
        self.lbl_source.pack(anchor="w", pady=(0, 12))

        ttk.Label(self.root, text="月收入（元）：", font=font_label).pack(anchor="w")
        self.entry_income = ttk.Entry(self.root, font=font_entry, width=40)
        self.entry_income.insert(0, "10000")
        self.entry_income.pack(pady=(4, 12))

        ttk.Label(self.root, text="工作年限（年）：", font=font_label).pack(anchor="w")
        self.entry_years = ttk.Entry(self.root, font=font_entry, width=40)
        self.entry_years.insert(0, "10")
        self.entry_years.pack(pady=(4, 16))

        btn = tk.Button(
            self.root,
            text="计算赔偿金",
            bg="#0052cc",
            fg="white",
            font=("PingFang SC", 12, "bold"),
            command=self._calculate,
        )
        btn.pack(fill="x", pady=(0, 12))

        self.text_result = tk.Text(
            self.root, height=14, width=48, font=font_result, bg="#f4f4f4"
        )
        self.text_result.pack(fill="both", expand=True)

        ttk.Label(
            self.root,
            text="仅供参考，以当地人社最新公布数据及具体案情为准。",
            font=font_hint,
            foreground="gray",
        ).pack(anchor="w", pady=(8, 0))

    def _on_city_change(self) -> None:
        city = self.city_by_name.get(self.city_var.get())
        if not city:
            return
        avg = city["avg_monthly_wage"]
        cap = avg * 3
        self.lbl_avg.configure(
            text=f"社平月工资：{format_currency(avg)} 元（{city['data_year']}年）"
        )
        self.lbl_cap.configure(text=f"三倍上限：{format_currency(cap)} 元/月")
        self.lbl_source.configure(text=city["source_note"])

    def _parse_positive_float(self, value: str, field_name: str) -> float | None:
        text = value.strip().replace(",", "")
        if not text:
            messagebox.showerror("输入错误", f"请填写{field_name}。")
            return None
        try:
            number = float(text)
        except ValueError:
            messagebox.showerror("输入错误", f"{field_name}必须是有效数字。")
            return None
        if number <= 0:
            messagebox.showerror("输入错误", f"{field_name}必须大于 0。")
            return None
        return number

    def _calculate(self) -> None:
        city = self.city_by_name.get(self.city_var.get())
        if not city:
            messagebox.showerror("输入错误", "请选择城市。")
            return

        income = self._parse_positive_float(self.entry_income.get(), "月收入")
        if income is None:
            return
        years = self._parse_positive_float(self.entry_years.get(), "工作年限")
        if years is None:
            return

        result = calc_compensation(city["avg_monthly_wage"], income, years)
        lines = ["—— 经济补偿金计算结果 ——\n"]
        if result.is_capped:
            lines.append("状态：高收入者（月收入超过当地社平工资 3 倍）")
            lines.append(f"月薪基数：{format_currency(result.monthly_base)} 元（三倍社平封顶）")
            if years > 12:
                lines.append(f"工作年限：{years} 年 → 按法定上限计 12 年")
            else:
                lines.append(f"工作年限：{years} 年")
        else:
            lines.append("状态：普通收入（未触发三倍封顶）")
            lines.append(f"月薪基数：{format_currency(result.monthly_base)} 元（实际月收入）")
            lines.append(f"工作年限：{years} 年")

        lines.append(f"有效计薪年限：{result.effective_years:g} 年")
        lines.append(
            f"\n计算公式：{format_currency(result.monthly_base)} × {result.effective_years:g}"
        )
        lines.append(f"\n赔偿总额：{format_currency(result.total)} 元")

        self.text_result.delete("1.0", tk.END)
        self.text_result.insert(tk.END, "\n".join(lines))


def main() -> None:
    root = tk.Tk()
    SeveranceApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
