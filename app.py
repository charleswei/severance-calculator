"""离职赔偿金计算器 — Tkinter 桌面应用。"""

from __future__ import annotations

import json
import os
import sys
import traceback

os.environ.setdefault("TK_SILENCE_DEPRECATION", "1")

import tkinter as tk
from pathlib import Path

from calculator import calc_bonus, calc_compensation, calc_package, format_currency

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
        self._on_city_change(None)

    def _build_ui(self) -> None:
        self.root.title("离职赔偿金计算器")
        self.root.geometry("520x860")
        self.root.minsize(480, 780)

        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        calc_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="计算", menu=calc_menu)
        calc_menu.add_command(
            label="计算赔偿金", command=self._calculate, accelerator="Return"
        )
        calc_menu.add_separator()
        calc_menu.add_command(label="退出", command=self.root.destroy)

        frame = tk.Frame(self.root, padx=20, pady=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)

        row = 0
        tk.Label(frame, text="选择城市：", anchor="w").grid(row=row, sticky="w")
        row += 1

        city_names = [c["name"] for c in self.cities]
        self.city_var = tk.StringVar(value=city_names[0])
        self.city_menu = tk.OptionMenu(
            frame,
            self.city_var,
            *city_names,
            command=self._on_city_change,
        )
        self.city_menu.config(width=20, highlightthickness=1)
        self.city_menu.grid(row=row, sticky="ew", pady=(4, 8))
        row += 1

        tk.Label(frame, text="社平月工资（元）：", anchor="w").grid(row=row, sticky="w")
        row += 1
        tk.Label(
            frame,
            text="选择城市后自动填入参考值，可手动修改为当地最新公布数据",
            anchor="w",
            fg="gray",
            font=("Helvetica", 9),
        ).grid(row=row, sticky="w", pady=(0, 4))
        row += 1
        self.entry_avg_wage = tk.Entry(frame)
        self.entry_avg_wage.grid(row=row, sticky="ew", pady=(4, 4))
        self.entry_avg_wage.bind("<KeyRelease>", lambda _: self._update_cap_label())
        row += 1

        self.lbl_cap = tk.Label(frame, text="", anchor="w", justify="left")
        self.lbl_cap.grid(row=row, sticky="w")
        row += 1
        self.lbl_source = tk.Label(
            frame, text="", anchor="w", justify="left", fg="gray", wraplength=460
        )
        self.lbl_source.grid(row=row, sticky="w", pady=(0, 10))
        row += 1

        tk.Label(frame, text="月收入（元）：", anchor="w").grid(row=row, sticky="w")
        row += 1
        self.entry_income = tk.Entry(frame)
        self.entry_income.insert(0, "10000")
        self.entry_income.grid(row=row, sticky="ew", pady=(4, 10))
        row += 1

        tk.Label(frame, text="工作年限（年）：", anchor="w").grid(row=row, sticky="w")
        row += 1
        self.entry_years = tk.Entry(frame)
        self.entry_years.insert(0, "10")
        self.entry_years.grid(row=row, sticky="ew", pady=(4, 12))
        row += 1

        self.bonus_enabled = tk.BooleanVar(value=False)
        self.chk_bonus = tk.Checkbutton(
            frame,
            text="公司有额外 +N 补偿政策（如 +1、+3）",
            variable=self.bonus_enabled,
            command=self._toggle_bonus_fields,
            anchor="w",
        )
        self.chk_bonus.grid(row=row, column=0, columnspan=2, sticky="w", pady=(0, 6))
        row += 1

        self.frame_bonus = tk.Frame(frame)
        self.frame_bonus.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        self.frame_bonus.columnconfigure(1, weight=1)

        tk.Label(self.frame_bonus, text="+N 月数：", anchor="w").grid(
            row=0, column=0, sticky="w", pady=(0, 6)
        )
        self.entry_bonus_months = tk.Entry(self.frame_bonus, width=8)
        self.entry_bonus_months.insert(0, "3")
        self.entry_bonus_months.grid(row=0, column=1, sticky="w", pady=(0, 6))

        tk.Label(self.frame_bonus, text="全年工资总额（元）：", anchor="w").grid(
            row=1, column=0, columnspan=2, sticky="w"
        )
        tk.Label(
            self.frame_bonus,
            text="公式：全年工资总额 ÷ 12 × N（例：120000 元、+3 → 30000 元）",
            anchor="w",
            fg="gray",
            font=("Helvetica", 9),
            wraplength=440,
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.entry_annual = tk.Entry(self.frame_bonus)
        self.entry_annual.insert(0, "120000")
        self.entry_annual.grid(row=3, column=0, columnspan=2, sticky="ew")
        self.frame_bonus.grid_remove()
        row += 1

        self.btn_calc = tk.Button(
            frame,
            text="计算赔偿金",
            font=("Helvetica", 15, "bold"),
            padx=20,
            pady=12,
            relief=tk.RAISED,
            borderwidth=3,
        )
        self.btn_calc.grid(row=row, sticky="ew", pady=(0, 6))
        # 系统 Tk 上 command 有时失效，同时绑定鼠标与键盘。
        self.btn_calc.configure(command=self._calculate)
        self.btn_calc.bind("<ButtonRelease-1>", self._on_calc_button_click)
        row += 1

        self.lbl_status = tk.Label(
            frame,
            text="提示：点击按钮、按回车，或使用菜单「计算 → 计算赔偿金」",
            anchor="w",
            fg="#333333",
            wraplength=460,
        )
        self.lbl_status.grid(row=row, sticky="ew", pady=(0, 6))
        row += 1

        self.lbl_summary = tk.Label(
            frame,
            text="",
            anchor="w",
            font=("Helvetica", 16, "bold"),
            fg="#003d99",
            wraplength=460,
            justify="left",
        )
        self.lbl_summary.grid(row=row, sticky="ew", pady=(0, 8))
        row += 1

        self.text_result = tk.Text(
            frame,
            height=11,
            font=("Courier", 12),
            bg="#f4f4f4",
            relief=tk.SUNKEN,
            borderwidth=2,
            wrap=tk.WORD,
        )
        self.text_result.grid(row=row, sticky="nsew", pady=(0, 8))
        frame.rowconfigure(row, weight=1)
        row += 1

        tk.Label(
            frame,
            text="仅供参考，以当地人社最新公布数据及具体案情为准。",
            fg="gray",
            anchor="w",
            wraplength=460,
        ).grid(row=row, sticky="w")

        self.root.bind("<Return>", self._on_return_key)
        self.entry_avg_wage.bind("<Return>", self._on_return_key)
        self.entry_income.bind("<Return>", self._on_return_key)
        self.entry_years.bind("<Return>", self._on_return_key)

    def _toggle_bonus_fields(self) -> None:
        if self.bonus_enabled.get():
            self.frame_bonus.grid()
        else:
            self.frame_bonus.grid_remove()

    def _update_cap_label(self) -> None:
        avg = self._parse_positive_float(
            self.entry_avg_wage.get(), "社平月工资", show_error=False
        )
        if avg is None:
            self.lbl_cap.config(text="三倍上限：—")
            return
        self.lbl_cap.config(text=f"三倍上限：{format_currency(avg * 3)} 元/月")

    def _set_status(self, text: str, *, error: bool = False) -> None:
        self.lbl_status.config(text=text, fg="#cc0000" if error else "#333333")
        self.root.update_idletasks()

    def _on_calc_button_click(self, _event: tk.Event | None = None) -> None:
        self._calculate()

    def _on_return_key(self, _event: tk.Event | None = None) -> None:
        self._calculate()

    def _on_city_change(self, _value: str | None) -> None:
        city = self.city_by_name.get(self.city_var.get().strip())
        if not city:
            return
        self.entry_avg_wage.delete(0, tk.END)
        self.entry_avg_wage.insert(0, str(city["avg_monthly_wage"]))
        self.lbl_source.config(text=city["source_note"])
        self._update_cap_label()

    def _parse_positive_float(
        self, value: str, field_name: str, *, show_error: bool = True
    ) -> float | None:
        text = value.strip().replace(",", "").replace("，", "")
        if not text:
            if show_error:
                self._set_status(f"请填写{field_name}。", error=True)
            return None
        try:
            number = float(text)
        except ValueError:
            if show_error:
                self._set_status(f"{field_name}必须是有效数字。", error=True)
            return None
        if number <= 0:
            if show_error:
                self._set_status(f"{field_name}必须大于 0。", error=True)
            return None
        return number

    def _calculate(self) -> None:
        self.btn_calc.config(text="计算中…")
        self._set_status("正在计算，请稍候…")
        try:
            city = self.city_by_name.get(self.city_var.get().strip())
            if not city:
                self._set_status("请选择城市。", error=True)
                return

            avg_wage = self._parse_positive_float(
                self.entry_avg_wage.get(), "社平月工资"
            )
            if avg_wage is None:
                return
            income = self._parse_positive_float(self.entry_income.get(), "月收入")
            if income is None:
                return
            years = self._parse_positive_float(self.entry_years.get(), "工作年限")
            if years is None:
                return

            bonus_months: float | None = None
            annual_income: float | None = None
            if self.bonus_enabled.get():
                bonus_months = self._parse_positive_float(
                    self.entry_bonus_months.get(), "+N 月数"
                )
                if bonus_months is None:
                    return
                annual_income = self._parse_positive_float(
                    self.entry_annual.get(), "全年工资总额"
                )
                if annual_income is None:
                    return

            package = calc_package(
                avg_wage,
                income,
                years,
                bonus_months=bonus_months,
                annual_income=annual_income,
            )
            result = package.statutory
            lines = ["—— 离职赔偿计算结果 ——\n"]
            lines.append(
                f"社平月工资：{format_currency(avg_wage)} 元（三倍上限 {format_currency(avg_wage * 3)} 元）"
            )
            lines.append(f"城市：{city['name']}\n")
            lines.append("【法定经济补偿 N】")
            if result.is_capped:
                lines.append("状态：高收入者（月收入超过当地社平工资 3 倍）")
                lines.append(
                    f"月薪基数：{format_currency(result.monthly_base)} 元（三倍社平封顶）"
                )
                if years > 12:
                    lines.append(f"工作年限：{years} 年 → 按法定上限计 12 年")
                else:
                    lines.append(f"工作年限：{years} 年")
            else:
                lines.append("状态：普通收入（未触发三倍封顶）")
                lines.append(
                    f"月薪基数：{format_currency(result.monthly_base)} 元（实际月收入）"
                )
                lines.append(f"工作年限：{years} 年")

            lines.append(f"有效计薪年限：{result.effective_years:g} 年")
            lines.append(
                f"\n计算公式：{format_currency(result.monthly_base)} × {result.effective_years:g}"
            )
            lines.append(
                f"\n小计 N：{format_currency(result.total)} 元"
            )

            if package.bonus:
                b = package.bonus
                lines.append(f"\n【公司额外 +{b.bonus_months:g}】")
                lines.append(
                    f"全年工资：{format_currency(b.annual_income)} 元 → 月均 {format_currency(b.monthly_from_annual)} 元"
                )
                lines.append(
                    f"计算公式：{format_currency(b.annual_income)} ÷ 12 × {b.bonus_months:g}"
                )
                lines.append(f"小计 +{b.bonus_months:g}：{format_currency(b.total)} 元")

            lines.append("\n========================================")
            if package.bonus:
                n_label = f"N+{package.bonus.bonus_months:g}"
                lines.append(
                    f"合计（{n_label}）：{format_currency(package.grand_total)} 元"
                )
            else:
                lines.append(f"合计（N）：{format_currency(package.grand_total)} 元")

            detail = "\n".join(lines)
            if package.bonus:
                total_text = (
                    f"合计 N+{package.bonus.bonus_months:g}："
                    f"{format_currency(package.grand_total)} 元"
                )
            else:
                total_text = f"赔偿总额（N）：{format_currency(package.grand_total)} 元"
            self.lbl_summary.config(text=total_text)
            self.text_result.delete("1.0", tk.END)
            self.text_result.insert(tk.END, detail)
            self.text_result.see("1.0")
            self._set_status("计算完成。")
        except Exception:
            self.lbl_summary.config(text="")
            self.text_result.delete("1.0", tk.END)
            self.text_result.insert(tk.END, traceback.format_exc())
            self._set_status("计算出错，详见下方详情。", error=True)
        finally:
            self.btn_calc.config(text="计算赔偿金")


def run_cli(argv: list[str]) -> None:
    """无图形界面时的备用计算方式。"""
    cities = load_cities()
    by_name = {c["name"]: c for c in cities}

    if len(argv) >= 3:
        name, income_s, years_s = argv[0], argv[1], argv[2]
        avg_s = argv[3] if len(argv) >= 4 else None
    else:
        print("离职赔偿金计算器（命令行模式）")
        print("城市列表：", ", ".join(c["name"] for c in cities))
        print("传参：python3 app.py --cli 北京 10000 10 [社平月工资]\n")
        name = input("城市名称：").strip()
        income_s = input("月收入（元）：").strip()
        years_s = input("工作年限（年）：").strip()
        avg_s = None

    city = by_name.get(name.strip())
    if not city:
        print(f"未找到城市「{name}」，可选：{', '.join(by_name)}")
        sys.exit(1)
    income = float(income_s.strip().replace(",", "").replace("，", ""))
    years = float(years_s.strip().replace(",", "").replace("，", ""))
    if income <= 0 or years <= 0:
        print("月收入和工作年限必须大于 0")
        sys.exit(1)

    if avg_s:
        avg_wage = float(avg_s.strip().replace(",", "").replace("，", ""))
    elif len(argv) < 3:
        default = city["avg_monthly_wage"]
        raw = input(f"社平月工资（元，回车默认 {default}）：").strip()
        avg_wage = float(raw.replace(",", "").replace("，", "")) if raw else default
    else:
        avg_wage = city["avg_monthly_wage"]

    if avg_wage <= 0:
        print("社平月工资必须大于 0")
        sys.exit(1)

    result = calc_compensation(avg_wage, income, years)
    cap = avg_wage * 3
    print(
        f"\n城市：{city['name']}（社平 {format_currency(avg_wage)} 元/月，三倍上限 {format_currency(cap)} 元）"
    )
    if result.is_capped:
        print("状态：高收入封顶")
    print(f"赔偿总额：{format_currency(result.total)} 元")


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] in ("--cli", "-c"):
        run_cli(sys.argv[2:])
        return
    root = tk.Tk()
    SeveranceApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
