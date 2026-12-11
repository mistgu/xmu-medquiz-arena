<div align="center">

# 医学知识闯关 · 公卫知识竞赛刷题

**一个单文件、零依赖的闯关式刷题网页：7 个科目、596 道题，打开就能刷。**

![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![零依赖](https://img.shields.io/badge/依赖-0-blue)
![题库](https://img.shields.io/badge/题库-596%20题-4f46e5)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

## 这是什么

备赛公卫知识竞赛的时候，题库是七份纯文本，几百道题翻起来很痛苦。所以我把它们解析成结构化 JSON，
再做成一个**双击就能打开**的单页应用：选科目、闯关、连击、签到、错题本都在一个 HTML 文件里。

技术上没有花活：**纯前端 + 原生 JS，不依赖任何框架、不用打包、没有后端**。
所有进度存在浏览器 `localStorage`，不上传、不收集任何信息。

> 在线体验：部署 GitHub Pages 后访问 `https://<你的用户名>.github.io/medquiz-arena/`（见下方「快速开始」）

---

## 功能

| 模块 | 说明 |
| --- | --- |
| 🗂 **科目选择** | 7 个题库独立计分：微生物与毒理 / 流行病学 / 心理健康 / 禁毒知识 / 预防艾滋病 / 生物安全 / 营养与食品卫生 |
| 🎯 **闯关** | 答对累积进度，按进度解锁称号与成就徽章（「初入医门」「百题斩」「连击达人」等） |
| 🔥 **连击** | 连续答对计入连击，记录历史最高连击 |
| 📅 **签到** | 每日签到，统计连续签到天数 |
| 📕 **错题本** | 答错自动入册，支持错题重做、清空；错题单独成卷 |
| 🔀 **练习模式** | 顺序练习 / 随机练习，题目可打乱 |
| 💡 **即时解析** | 提交答案后立刻显示正确答案与解析（含单选题、多选题、判断题） |
| 💾 **本地存档** | 进度、错题、连击、签到全部存在 `localStorage`，刷新和关机都不丢 |
| 📱 **移动端可用** | 响应式布局，手机上也能正常作答 |
| 📦 **单文件** | 题库内嵌在 HTML 里，不需要服务器，也能直接部署到任意静态托管 |

---

## 题库

| 科目 | 图标 | 题数 | 单选 | 多选 | 判断 |
| --- | :---: | ---: | ---: | ---: | ---: |
| 微生物与毒理 | 🦠 | 66 | 50 | 16 | 0 |
| 流行病学 | 📊 | 76 | 50 | 15 | 11 |
| 心理健康 | 🧠 | 149 | 69 | 40 | 40 |
| 禁毒知识 | 🚭 | 22 | 11 | 5 | 6 |
| 预防艾滋病 | 🎗️ | 141 | 60 | 25 | 56 |
| 生物安全 | 🧬 | 73 | 50 | 14 | 9 |
| 营养与食品卫生 | 🥗 | 69 | 42 | 14 | 13 |
| **合计** | | **596** | **332** | **129** | **135** |

---

## 快速开始

### 1. 直接用

下载 `index.html`，双击用浏览器打开即可 —— 不需要装任何东西，也不需要联网。

手机上看：把 `index.html` 通过微信「文件传输助手」发给自己，用浏览器打开。

### 2. 部署到 GitHub Pages

1. 把本仓库推到 GitHub；
2. 仓库 **Settings → Pages → Source** 选 `Deploy from a branch`，分支选 `main`、目录选 `/ (root)`；
3. 等一两分钟，访问 `https://<你的用户名>.github.io/medquiz-arena/`。

### 3. 自己改题库后重新构建

```bash
python tools/parse_bank.py   # raw/*.txt  ->  data/questions.json
python tools/inject.py       # questions.json + app_template.html -> index.html
```

只需要 Python 3，无第三方依赖。

---

## 目录结构

```
.
├── index.html              # 构建产物：单文件应用（题库已内嵌，直接双击可用）
├── app_template.html       # 页面模板，里面有一个 __DATA__ 占位符
├── data/
│   └── questions.json      # 解析后的题库（7 个科目、596 题）
├── tools/
│   ├── parse_bank.py       # 把 raw/ 里的 txt 解析成 JSON
│   └── inject.py           # 把 JSON 注入模板，产出 index.html
└── raw/                    # 原始题库文本（7 份）
```

## 自己加一个科目

1. 把题库文本放进 `raw/`；
2. 在 `tools/parse_bank.py` 的题库列表里加一行，指定 `id`、`name`、`icon` 和解析函数；
3. 重跑上面两条构建命令。

解析器目前认得这几种写法：

- 题型分节：「一、单项选择题」「二、多选题」「三、判断题」等；
- 答案位置：题干末尾括号内 `（A）` / `（对）`，或题后单独一行「参考答案：B」「正确答案：√」；
- 判断题的 `对/错`、`√/×`、`正确/错误` 会统一归一化；
- 部分题型格式不一致的题目，脚本里有手工 `patch()` 兜底。

---

## 数据与隐私

- 无后端、无接口、无埋点，**不收集任何个人信息**；
- 进度只写在当前浏览器的 `localStorage` 里，换浏览器或清缓存会丢；
- 目前没有云同步，也没有导出功能，`清除数据` 请谨慎。

## 已知限制

- 题库是静态内嵌的，新增题目必须重新构建 `index.html`；
- 解析规则是为这几份题库写的，格式差异大的题库可能需要补 `patch()`；
- 没有做题目搜索和多选「半对」的部分给分。

---

## 声明

- 题库内容整理自公卫知识竞赛的公开资料，**版权归原作者所有**，本项目仅用于学习与备赛，不作商业用途；如有侵权请联系删除。
- 答案与解析仅作复习参考，以教材和官方口径为准，发现错误欢迎提 Issue。
- 代码以 MIT 协议开源；该协议**不覆盖** `raw/` 与 `data/` 中的题目内容。

## License

[MIT](./LICENSE) © 2026 谢莹莹

---

<div align="center">

**English** — A single-file, zero-dependency quiz web app for a Chinese public-health knowledge contest:
596 questions across 7 subjects, with level progress, streaks, daily check-in, a wrong-answer book and offline
progress saving in `localStorage`. Built with plain HTML/JavaScript from a set of plain-text question banks;
`tools/parse_bank.py` turns the raw text into JSON and `tools/inject.py` inlines it into `index.html`.

</div>
