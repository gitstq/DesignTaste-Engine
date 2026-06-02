# 🎨 DesignTaste-Engine

> **AI-Driven Design Taste Detection & Optimization Engine**
> 轻量级终端AI设计品味检测与优化引擎

[English](#english) | [简体中文](#简体中文) | [繁體中文](#繁體中文)

---

<a href="https://github.com/gitstq/DesignTaste-Engine"><img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python"></a>
<a href="https://github.com/gitstq/DesignTaste-Engine"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License"></a>
<a href="https://github.com/gitstq/DesignTaste-Engine"><img src="https://img.shields.io/badge/Dependencies-0-orange.svg" alt="Zero Dependencies"></a>
<a href="https://github.com/gitstq/DesignTaste-Engine"><img src="https://img.shields.io/badge/Dimensions-8-purple.svg" alt="8 Dimensions"></a>
<a href="https://github.com/gitstq/DesignTaste-Engine"><img src="https://img.shields.io/badge/Platforms-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg" alt="Cross-Platform"></a>

---

## 简体中文

### 🎉 项目介绍

**DesignTaste-Engine** 是一款轻量级、零依赖的终端AI设计品味检测与优化引擎。它能够智能分析 HTML/CSS 代码的设计质量，从 **8 个核心维度** 进行全面评估，帮助开发者快速发现并修复设计问题。

**解决的核心痛点：**
- 🔍 前端代码设计质量缺乏客观量化标准
- 📐 设计规范执行不一致，团队协作效率低
- ♿ 可访问性合规检查繁琐且容易遗漏
- 🎨 颜色对比度、字体层级等设计细节难以系统化检测
- 📱 响应式设计适配问题难以全面覆盖

**自研差异化亮点：**
- 🚀 **零外部依赖** — 纯 Python 标准库实现，开箱即用
- 📊 **8 大检测维度** — 色彩对比度、排版层级、间距一致性、布局对称性、响应式适配、可访问性、设计系统合规、视觉权重平衡
- 🖥️ **交互式 TUI 仪表盘** — 实时可视化评分与发现
- 📄 **多格式报告** — 支持 Text / JSON / HTML / Markdown 输出
- 🔧 **多框架支持** — HTML、CSS、React、Vue、Svelte
- ⚡ **批量分析** — 支持目录级批量扫描
- 🔄 **监视模式** — 实时监控文件变更并自动分析

### ✨ 核心特性

| 特性 | 说明 |
|------|------|
| 🎨 **色彩对比度检测** | WCAG AA/AAA 标准合规检查，自动计算亮度对比比 |
| 📝 **排版层级分析** | 标题层级跳跃检测、字体大小一致性、行高合理性评估 |
| 📏 **间距一致性检查** | 4px/8px 基数规则验证、间距模式分析、负 margin 警告 |
| 🏗️ **布局对称性评估** | 对齐一致性、容器宽度、居中方式、float 使用检测 |
| 📱 **响应式适配检测** | viewport meta 标签、媒体查询覆盖、响应式单位比例 |
| ♿ **可访问性审计** | alt 文本、ARIA 标签、语义化 HTML、表单 label、焦点样式 |
| 🎯 **设计系统合规** | CSS 变量使用率、硬编码值检测、设计令牌完整性 |
| ⚖️ **视觉权重平衡** | 标题权重递减、颜色亮度层级、字体大小对比、间距节奏 |

### 🚀 快速开始

**环境要求：**
- Python 3.8+ （无需安装任何第三方依赖）

**安装：**

```bash
# 克隆仓库
git clone https://github.com/gitstq/DesignTaste-Engine.git
cd DesignTaste-Engine

# 直接运行（无需安装）
python -m design_taste.cli --help
```

**或通过 pip 安装：**

```bash
pip install .
design-taste --help
```

**基本使用：**

```bash
# 分析单个 HTML 文件
python -m design_taste.cli analyze -p index.html

# 分析整个目录
python -m design_taste.cli analyze -p ./src --format json

# 生成 HTML 报告
python -m design_taste.cli report -p index.html -f html -o report.html

# 生成 Markdown 报告
python -m design_taste.cli report -p ./components -f markdown -o report.md

# 仅检测特定维度
python -m design_taste.cli analyze -p index.html -d color_contrast,accessibility

# 监视模式（实时监控）
python -m design_taste.cli watch -p ./src --interval 3

# 列出所有检测维度
python -m design_taste.cli list

# 查看版本信息
python -m design_taste.cli version
```

### 📖 详细使用指南

**CLI 命令参考：**

| 命令 | 说明 | 示例 |
|------|------|------|
| `analyze` | 分析文件或目录 | `analyze -p index.html -f json` |
| `report` | 生成综合报告 | `report -p ./src -f html -o report.html` |
| `watch` | 监视模式 | `watch -p ./src --interval 5` |
| `list` | 列出检测维度 | `list` |
| `version` | 版本信息 | `version` |

**通用参数：**

| 参数 | 缩写 | 说明 | 默认值 |
|------|------|------|--------|
| `--path` | `-p` | 文件或目录路径 | 必填 |
| `--format` | `-f` | 输出格式 (text/json/html/markdown) | text |
| `--dimensions` | `-d` | 指定检测维度（逗号分隔） | 全部 |
| `--output` | `-o` | 输出文件路径 | 标准输出 |
| `--verbose` | `-v` | 详细输出 | 关闭 |
| `--no-color` | | 禁用彩色输出 | 关闭 |
| `--template` | | 报告模板 (minimal/standard/detailed) | standard |

**支持的文件格式：**

- `.html` / `.htm` — HTML 页面
- `.css` — CSS 样式表
- `.jsx` / `.tsx` — React 组件
- `.vue` — Vue 单文件组件
- `.svelte` — Svelte 组件

**评分等级说明：**

| 等级 | 分数范围 | 说明 |
|------|----------|------|
| 🟢 A | 90-100 | 优秀 — 设计质量极高 |
| 🔵 B | 80-89 | 良好 — 整体质量不错 |
| 🟡 C | 70-79 | 中等 — 有改进空间 |
| 🟠 D | 60-69 | 较差 — 需要重点改进 |
| 🔴 F | 0-59 | 不及格 — 需要全面重构 |

### 💡 设计思路与迭代规划

**设计理念：**
DesignTaste-Engine 的核心理念是让设计质量检测像代码 lint 一样简单。我们相信好的设计不仅仅是审美问题，更是可以通过量化指标来衡量和改进的工程问题。

**技术选型原因：**
- **纯 Python 标准库** — 确保零依赖、零配置，任何 Python 环境都能直接运行
- **模块化检测器架构** — 每个维度独立实现，便于扩展和维护
- **多格式报告输出** — 适配不同场景：终端查看、CI/CD 集成、文档归档

**后续迭代计划：**
- [ ] 🔌 CI/CD 集成支持（GitHub Actions / GitLab CI）
- [ ] 📊 设计趋势分析与历史对比
- [ ] 🎯 自定义规则配置文件
- [ ] 🌐 Web UI 可视化界面
- [ ] 📋 设计系统导出与建议
- [ ] 🔗 与 Figma 设计稿对比分析

### 📦 打包与部署指南

本项目为 CLI 工具库，无需打包发布可执行文件。

**安装方式：**

```bash
# 从源码安装
git clone https://github.com/gitstq/DesignTaste-Engine.git
cd DesignTaste-Engine
pip install .

# 或使用 pip 直接安装（未来发布到 PyPI 后）
pip install design-taste-engine
```

**兼容环境：**
- Python 3.8+
- Windows / macOS / Linux
- 无需任何第三方依赖

### 🤝 贡献指南

我们欢迎各种形式的贡献！请遵循以下规范：

1. **Fork** 本仓库
2. 创建特性分支：`git checkout -b feat/your-feature`
3. 提交更改：`git commit -m 'feat: 添加新功能描述'`
4. 推送分支：`git push origin feat/your-feature`
5. 提交 **Pull Request**

**提交规范：** 遵循 Angular Commit Convention
- `feat:` 新增功能
- `fix:` 修复问题
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具相关

### 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

---

## 繁體中文

### 🎉 專案介紹

**DesignTaste-Engine** 是一款輕量級、零依賴的終端 AI 設計品味檢測與優化引擎。它能夠智慧分析 HTML/CSS 程式碼的設計品質，從 **8 個核心維度** 進行全面評估，協助開發者快速發現並修復設計問題。

**解決的核心痛點：**
- 🔍 前端程式碼設計品質缺乏客觀量化標準
- 📐 設計規範執行不一致，團隊協作效率低
- ♿ 可存取性合規檢查繁瑣且容易遺漏
- 🎨 色彩對比度、字體層級等設計細節難以系統化檢測
- 📱 響應式設計適配問題難以全面覆蓋

**自研差異化亮點：**
- 🚀 **零外部依賴** — 純 Python 標準函式庫實現，開箱即用
- 📊 **8 大檢測維度** — 色彩對比度、排版層級、間距一致性、佈局對稱性、響應式適配、可存取性、設計系統合規、視覺權重平衡
- 🖥️ **互動式 TUI 儀表板** — 即時視覺化評分與發現
- 📄 **多格式報告** — 支援 Text / JSON / HTML / Markdown 輸出
- 🔧 **多框架支援** — HTML、CSS、React、Vue、Svelte
- ⚡ **批次分析** — 支援目錄級批次掃描
- 🔄 **監看模式** — 即時監控檔案變更並自動分析

### ✨ 核心特性

| 特性 | 說明 |
|------|------|
| 🎨 **色彩對比度檢測** | WCAG AA/AAA 標準合規檢查，自動計算亮度對比比 |
| 📝 **排版層級分析** | 標題層級跳躍檢測、字體大小一致性、行高合理性評估 |
| 📏 **間距一致性檢查** | 4px/8px 基數規則驗證、間距模式分析、負 margin 警告 |
| 🏗️ **佈局對稱性評估** | 對齊一致性、容器寬度、置中方式、float 使用檢測 |
| 📱 **響應式適配檢測** | viewport meta 標籤、媒體查詢覆蓋、響應式單位比例 |
| ♿ **可存取性審計** | alt 文字、ARIA 標籤、語義化 HTML、表單 label、焦點樣式 |
| 🎯 **設計系統合規** | CSS 變數使用率、硬編碼值檢測、設計令牌完整性 |
| ⚖️ **視覺權重平衡** | 標題權重遞減、顏色亮度層級、字體大小對比、間距節奏 |

### 🚀 快速開始

**環境要求：**
- Python 3.8+ （無需安裝任何第三方依賴）

**安裝：**

```bash
# 克隆倉庫
git clone https://github.com/gitstq/DesignTaste-Engine.git
cd DesignTaste-Engine

# 直接執行（無需安裝）
python -m design_taste.cli --help
```

**基本使用：**

```bash
# 分析單個 HTML 檔案
python -m design_taste.cli analyze -p index.html

# 分析整個目錄
python -m design_taste.cli analyze -p ./src --format json

# 生成 HTML 報告
python -m design_taste.cli report -p index.html -f html -o report.html

# 僅檢測特定維度
python -m design_taste.cli analyze -p index.html -d color_contrast,accessibility

# 監看模式（即時監控）
python -m design_taste.cli watch -p ./src --interval 3
```

### 📖 詳細使用指南

**評分等級說明：**

| 等級 | 分數範圍 | 說明 |
|------|----------|------|
| 🟢 A | 90-100 | 優秀 — 設計品質極高 |
| 🔵 B | 80-89 | 良好 — 整體品質不錯 |
| 🟡 C | 70-79 | 中等 — 有改進空間 |
| 🟠 D | 60-69 | 較差 — 需要重點改進 |
| 🔴 F | 0-59 | 不及格 — 需要全面重構 |

### 💡 設計思路與迭代規劃

**設計理念：**
DesignTaste-Engine 的核心理念是讓設計品質檢測像程式碼 lint 一樣簡單。我們相信好的設計不僅僅是審美問題，更是可以透過量化指標來衡量和改進的工程問題。

**後續迭代計畫：**
- [ ] 🔌 CI/CD 整合支援（GitHub Actions / GitLab CI）
- [ ] 📊 設計趨勢分析與歷史對比
- [ ] 🎯 自訂規則配置檔案
- [ ] 🌐 Web UI 視覺化介面

### 🤝 貢獻指南

我們歡迎各種形式的貢獻！請遵循 Angular Commit Convention 提交規範。

### 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

## English

### 🎉 About

**DesignTaste-Engine** is a lightweight, zero-dependency terminal AI design taste detection and optimization engine. It intelligently analyzes the design quality of HTML/CSS code across **8 core dimensions**, helping developers quickly identify and fix design issues.

**Core Problems Solved:**
- 🔍 Lack of objective quantification standards for frontend design quality
- 📐 Inconsistent design specification execution, low team collaboration efficiency
- ♿ Cumbersome and error-prone accessibility compliance checks
- 🎨 Difficult to systematically detect design details like color contrast and typography hierarchy
- 📱 Hard to comprehensively cover responsive design adaptation issues

**Unique Differentiators:**
- 🚀 **Zero External Dependencies** — Pure Python standard library, works out of the box
- 📊 **8 Detection Dimensions** — Color contrast, typography hierarchy, spacing consistency, layout symmetry, responsive adaptation, accessibility, design system compliance, visual weight balance
- 🖥️ **Interactive TUI Dashboard** — Real-time visual scoring and findings
- 📄 **Multi-Format Reports** — Text / JSON / HTML / Markdown output
- 🔧 **Multi-Framework Support** — HTML, CSS, React, Vue, Svelte
- ⚡ **Batch Analysis** — Directory-level batch scanning
- 🔄 **Watch Mode** — Real-time file change monitoring with auto-analysis

### ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🎨 **Color Contrast Detection** | WCAG AA/AAA compliance checking with automatic luminance contrast ratio calculation |
| 📝 **Typography Hierarchy Analysis** | Heading level skip detection, font-size consistency, line-height rationality assessment |
| 📏 **Spacing Consistency Check** | 4px/8px base rule validation, spacing pattern analysis, negative margin warnings |
| 🏗️ **Layout Symmetry Assessment** | Alignment consistency, container width, centering methods, float usage detection |
| 📱 **Responsive Adaptation Detection** | Viewport meta tag, media query coverage, responsive unit ratio |
| ♿ **Accessibility Audit** | Alt text, ARIA labels, semantic HTML, form labels, focus styles |
| 🎯 **Design System Compliance** | CSS variable usage, hardcoded value detection, design token completeness |
| ⚖️ **Visual Weight Balance** | Heading weight progression, color brightness hierarchy, font-size contrast, spacing rhythm |

### 🚀 Quick Start

**Requirements:**
- Python 3.8+ (No third-party dependencies needed)

**Installation:**

```bash
# Clone the repository
git clone https://github.com/gitstq/DesignTaste-Engine.git
cd DesignTaste-Engine

# Run directly (no installation needed)
python -m design_taste.cli --help
```

**Or install via pip:**

```bash
pip install .
design-taste --help
```

**Basic Usage:**

```bash
# Analyze a single HTML file
python -m design_taste.cli analyze -p index.html

# Analyze an entire directory
python -m design_taste.cli analyze -p ./src --format json

# Generate an HTML report
python -m design_taste.cli report -p index.html -f html -o report.html

# Generate a Markdown report
python -m design_taste.cli report -p ./components -f markdown -o report.md

# Detect specific dimensions only
python -m design_taste.cli analyze -p index.html -d color_contrast,accessibility

# Watch mode (real-time monitoring)
python -m design_taste.cli watch -p ./src --interval 3

# List all detection dimensions
python -m design_taste.cli list

# Show version info
python -m design_taste.cli version
```

### 📖 Detailed Usage Guide

**CLI Command Reference:**

| Command | Description | Example |
|---------|-------------|---------|
| `analyze` | Analyze files or directories | `analyze -p index.html -f json` |
| `report` | Generate comprehensive report | `report -p ./src -f html -o report.html` |
| `watch` | Watch mode | `watch -p ./src --interval 5` |
| `list` | List detection dimensions | `list` |
| `version` | Version info | `version` |

**Common Options:**

| Option | Short | Description | Default |
|--------|-------|-------------|---------|
| `--path` | `-p` | File or directory path | Required |
| `--format` | `-f` | Output format (text/json/html/markdown) | text |
| `--dimensions` | `-d` | Specific dimensions (comma-separated) | All |
| `--output` | `-o` | Output file path | stdout |
| `--verbose` | `-v` | Verbose output | Off |
| `--no-color` | | Disable colored output | Off |
| `--template` | | Report template (minimal/standard/detailed) | standard |

**Supported File Formats:**
- `.html` / `.htm` — HTML pages
- `.css` — CSS stylesheets
- `.jsx` / `.tsx` — React components
- `.vue` — Vue single-file components
- `.svelte` — Svelte components

**Scoring Grades:**

| Grade | Score Range | Description |
|-------|-------------|-------------|
| 🟢 A | 90-100 | Excellent — Outstanding design quality |
| 🔵 B | 80-89 | Good — Overall quality is solid |
| 🟡 C | 70-79 | Fair — Room for improvement |
| 🟠 D | 60-69 | Poor — Needs significant improvement |
| 🔴 F | 0-59 | Failing — Requires comprehensive overhaul |

### 💡 Design Philosophy & Roadmap

**Design Philosophy:**
DesignTaste-Engine's core philosophy is to make design quality detection as simple as code linting. We believe good design is not just an aesthetic issue — it's an engineering problem that can be measured and improved through quantifiable metrics.

**Technical Choices:**
- **Pure Python Standard Library** — Ensures zero dependencies and zero configuration
- **Modular Detector Architecture** — Each dimension is independently implemented for easy extension
- **Multi-Format Report Output** — Adapts to different scenarios: terminal viewing, CI/CD integration, documentation archiving

**Roadmap:**
- [ ] 🔌 CI/CD Integration (GitHub Actions / GitLab CI)
- [ ] 📊 Design Trend Analysis & Historical Comparison
- [ ] 🎯 Custom Rule Configuration Files
- [ ] 🌐 Web UI Visualization Interface
- [ ] 📋 Design System Export & Suggestions
- [ ] 🔗 Figma Design Comparison Analysis

### 📦 Installation & Deployment

This project is a CLI tool library — no executable packaging required.

**Installation Methods:**

```bash
# Install from source
git clone https://github.com/gitstq/DesignTaste-Engine.git
cd DesignTaste-Engine
pip install .

# Or via pip (after PyPI publication)
pip install design-taste-engine
```

**Compatible Environments:**
- Python 3.8+
- Windows / macOS / Linux
- No third-party dependencies required

### 🤝 Contributing

We welcome contributions of all forms! Please follow these guidelines:

1. **Fork** this repository
2. Create a feature branch: `git checkout -b feat/your-feature`
3. Commit your changes: `git commit -m 'feat: add new feature description'`
4. Push the branch: `git push origin feat/your-feature`
5. Submit a **Pull Request**

**Commit Convention:** Follow Angular Commit Convention
- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation updates
- `refactor:` Code refactoring
- `test:` Test-related changes
- `chore:` Build/tooling changes

### 📄 License

This project is licensed under the [MIT License](LICENSE).

---

<p align="center">
  <sub>Built with ❤️ by <a href="https://github.com/gitstq">gitstq</a> | Powered by GLM-5.1</sub>
</p>
