# 离职赔偿金计算器

基于《劳动合同法》第 47 条的经济补偿金（俗称「N」）桌面计算工具。选择城市后自动带入当地社平月工资，输入月收入与工作年限即可估算赔偿总额。

## 运行方式（无需 Homebrew）

### 在线版（GitHub Pages）

推送至 GitHub 并开启 Pages 后，可通过浏览器直接使用（无需安装）：

```
https://<你的GitHub用户名>.github.io/severance-calculator/
```

首次部署见下文 [GitHub 部署](#github-部署)。

### 方式一：浏览器版（本地，推荐）

```bash
cd ~/Projects/severance-calculator
chmod +x open_web.sh calc.sh
./open_web.sh
```

会自动打开浏览器。若未自动打开，请访问终端里显示的地址（默认 http://127.0.0.1:8765/web/index.html）。

### 方式二：命令行

```bash
# 交互输入
./calc.sh

# 一行算完：城市 月收入 年限 [社平月工资]
./calc.sh 北京 10000 10 15701
```

社平月工资为可选第 4 个参数；不传则使用 `cities.json` 中的参考值。交互模式下会提示输入，回车沿用默认值。

或：

```bash
python3 app.py --cli 北京 10000 10
```

### 方式三：桌面窗口（需较新的 Tk）

系统自带的 `/usr/bin/python3` 在 macOS 上 Tk 过旧，按钮常无响应。若已安装 Homebrew：

```bash
brew install python-tk@3.12
./run.sh
```

未安装 Homebrew 时，可从 [python.org](https://www.python.org/downloads/) 安装官方 Python（自带新版 Tk），再用其 `python3` 运行 `app.py`。

## 其他工具

- **[Gmail 自动转发](tools/email-forwarder/README.md)** — 在 Gmail 网页中按日期范围逐封转发邮件到指定地址（独立 Python 虚拟环境，与计算器无关）。

### 安装 Homebrew（可选）

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

安装后按终端提示把 `brew` 加入 PATH，再执行 `brew install python-tk@3.12`。

## 使用步骤

1. 在顶部下拉框选择城市
2. 查看自动显示的「社平月工资」与「三倍上限」
3. 输入您的月收入（元）与工作年限（年，可填小数）
4. 点击「计算赔偿金」查看明细与总额

## 计算公式

设当地社平月工资为 `S`，三倍上限为 `3S`：

| 条件 | 赔偿总额 |
|------|----------|
| 月收入 ≤ 3S | 月收入 × 工作年限 |
| 月收入 > 3S | 3S × min(工作年限, 12) |

**说明：** 仅当月收入**严格大于**三倍社平时才触发封顶；等于三倍时仍按实际月收入计算。

### 公司额外 +N（可选）

勾选「公司有额外 +N 补偿政策」后：

| 项目 | 公式 |
|------|------|
| 法定 N | 见上表 |
| 公司 +N | 全年工资总额 ÷ 12 × N |
| 合计 | N + +N |

示例：全年工资 120,000 元、+3 政策 → 120,000 ÷ 12 × 3 = **30,000 元**。

## 城市数据

数据保存在 [`cities.json`](cities.json)。每条记录包含：

- `name`：城市显示名
- `avg_monthly_wage`：全口径城镇单位就业人员月平均工资（元）
- `data_year`：统计年度
- `source_note`：数据来源备注

### 新增或更新城市

编辑 `cities.json`，按现有格式追加一条 JSON 对象，保存后重启应用即可。

示例：

```json
{
  "id": "suzhou",
  "name": "苏州",
  "avg_monthly_wage": 9000,
  "data_year": 2024,
  "source_note": "苏州市人社局2024年度全口径公布值"
}
```

## 运行测试

```bash
python3 -m unittest test_calculator.py -v
```

## 首版未包含的情形

以下情况本工具**未**自动处理，结果仅供参考：

- 工作不满 6 个月按 0.5 个月、满 6 个月不满 1 年按 1 年等年限折算细则
- 2008 年 1 月 1 日前入职劳动者的特殊 12 年封顶规则
- 代通知金（「+1」）
- 违法解除劳动合同的赔偿金（2N）
- 公司额外承诺的 N+X 奖金

具体争议请以劳动合同、解除协议及当地劳动仲裁/法院认定为准。

## 免责声明

本程序按公开统计数据与通用法定公式估算，不构成法律意见。各地社平工资每年调整，请以当地人社、统计局最新公布为准。

## GitHub 部署

### 1. 在 GitHub 创建仓库

1. 打开 https://github.com/new
2. Repository name：`severance-calculator`
3. 选 **Public**（免费 Pages 需要）
4. **不要**勾选 “Add a README”
5. 点 **Create repository**

### 2. 推送代码到 GitHub

```bash
cd ~/Projects/severance-calculator
git remote add github git@github.com:charleswei2008/severance-calculator.git
# 若无 SSH，改用 HTTPS：
# git remote add github https://github.com/charleswei2008/severance-calculator.git

git push -u github main
```

（GitLab 仍保留为 `origin`，GitHub 用 `github` 远程名，两个平台可同时存在。）

### 3. 开启 GitHub Pages

1. 仓库 → **Settings → Pages**
2. **Build and deployment → Source** 选 **GitHub Actions**
3. 推送后打开 **Actions** 标签，等 `CI and Pages` 工作流变绿

### 4. 验证

| 位置 | 说明 |
|------|------|
| **Actions** | `test` 与 `deploy` 均应成功 |
| **Settings → Pages** | 显示站点 URL |
| 站点本身 | 选城市、改社平、勾选 +N 后计算 |

推送 `main` 分支后，每次提交会自动跑测试并更新在线版。
