# 智能小学试卷生成系统 | Intelligent Elementary Exam Generator

[English](#english) | [中文](#中文)

---

## 中文

### 项目简介

一个面向小学1-6年级的智能试卷出题系统，支持 AI 自动出题、多格式导出、教材分析和题目爬取。

### 核心功能

- **AI 智能出题** — 支持 Anthropic Claude 和 OpenAI 双协议，自动生成8种题型（选择、填空、判断、简答、计算、应用、阅读、作文）
- **多格式导出** — 一键导出 Word (.docx)、PDF、Markdown，支持 A4/B5/16K 纸张，自动排版
- **教材分析** — 上传教材 PDF，OCR 提取内容，AI 基于教材自动出题
- **题目爬取** — 从教育平台爬取题目资源，自动入库
- **题库管理** — 按学科、年级、题型、难度筛选和搜索题目
- **智能组卷** — 自定义题型分布、难度、分值，AI 自动生成完整试卷

### 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | FastAPI + SQLAlchemy + Alembic |
| 前端 | Vue 3 + Vite + Element Plus |
| AI | Anthropic Claude / OpenAI GPT |
| 数据库 | SQLite |
| 文档导出 | python-docx (Word) / fpdf2 (PDF) |
| OCR | PaddleOCR |
| 爬虫 | Scrapy + BeautifulSoup |

### 快速开始

#### 1. 环境要求

- Python 3.11+
- Node.js 18+
- Anaconda 或 pip

#### 2. 安装后端依赖

```bash
# 创建 conda 环境（推荐）
conda create -n exam-system python=3.13 -y
conda activate exam-system

# 安装依赖
pip install fastapi uvicorn sqlalchemy alembic pydantic pydantic-settings \
  anthropic openai jinja2 python-docx fpdf2 pdfplumber \
  python-jose[cryptography] passlib[bcrypt] python-multipart aiofiles
```

#### 3. 配置 API 密钥

```bash
cp .env.example .env
# 编辑 .env，填入你的 API 密钥：
# ANTHROPIC_API_KEY=sk-ant-xxxxx
# 或
# OPENAI_API_KEY=sk-xxxxx
```

#### 4. 安装前端依赖

```bash
cd frontend
npm install
cd ..
```

#### 5. 启动服务

```bash
# 终端1：启动后端
python -m uvicorn app.main:app --reload --port 8000

# 终端2：启动前端
cd frontend && npm run dev
```

#### 6. 访问系统

- 前端界面: http://localhost:5173
- API 文档: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/questions/generate` | AI 生成题目 |
| GET | `/api/v1/questions` | 查询题目列表 |
| POST | `/api/v1/questions` | 手动创建题目 |
| POST | `/api/v1/papers/generate` | AI 自动生成试卷 |
| GET | `/api/v1/papers` | 查询试卷列表 |
| GET | `/api/v1/papers/{id}/export/{format}` | 导出试卷 (docx/pdf/markdown) |
| GET | `/api/v1/dashboard/stats` | 仪表盘统计 |
| GET | `/api/v1/knowledge/tree` | 知识点树 |

### 项目结构

```
├── app/                    # 后端应用
│   ├── api/v1/endpoints/   # API 路由
│   ├── models/             # 数据库模型
│   ├── schemas/            # Pydantic 模型
│   ├── services/           # 业务逻辑
│   ├── ai/                 # AI 出题引擎
│   ├── exporters/          # 文档导出引擎
│   ├── scrapers/           # 爬虫模块
│   └── ocr/                # OCR 模块
├── frontend/               # Vue 3 前端
│   └── src/views/          # 页面组件
├── data/                   # 运行时数据
└── tests/                  # 测试
```

---

## English

### Overview

An intelligent exam paper generation system for elementary school (grades 1-6), featuring AI-powered question generation, multi-format export, textbook analysis, and web scraping.

### Key Features

- **AI Question Generation** — Supports both Anthropic Claude and OpenAI, generates 8 question types (multiple choice, fill-in-the-blank, true/false, short answer, calculation, application, reading comprehension, essay)
- **Multi-format Export** — One-click export to Word (.docx), PDF, and Markdown with A4/B5/16K paper support and automatic layout
- **Textbook Analysis** — Upload textbook PDFs, OCR extracts content, AI generates questions based on the material
- **Question Scraping** — Scrape question resources from education platforms
- **Question Bank** — Filter and search by subject, grade, question type, and difficulty
- **Smart Paper Assembly** — Customize question type distribution, difficulty, and scoring for automatic paper generation

### Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI + SQLAlchemy + Alembic |
| Frontend | Vue 3 + Vite + Element Plus |
| AI | Anthropic Claude / OpenAI GPT |
| Database | SQLite |
| Export | python-docx (Word) / fpdf2 (PDF) |
| OCR | PaddleOCR |
| Scraping | Scrapy + BeautifulSoup |

### Quick Start

#### 1. Prerequisites

- Python 3.11+
- Node.js 18+
- Anaconda or pip

#### 2. Install Backend Dependencies

```bash
conda create -n exam-system python=3.13 -y
conda activate exam-system

pip install fastapi uvicorn sqlalchemy alembic pydantic pydantic-settings \
  anthropic openai jinja2 python-docx fpdf2 pdfplumber \
  python-jose[cryptography] passlib[bcrypt] python-multipart aiofiles
```

#### 3. Configure API Keys

```bash
cp .env.example .env
# Edit .env and add your API key:
# ANTHROPIC_API_KEY=sk-ant-xxxxx
# or
# OPENAI_API_KEY=sk-xxxxx
```

#### 4. Install Frontend Dependencies

```bash
cd frontend && npm install && cd ..
```

#### 5. Start Services

```bash
# Terminal 1: Start backend
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2: Start frontend
cd frontend && npm run dev
```

#### 6. Access the System

- Frontend UI: http://localhost:5173
- API Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Project Structure

```
├── app/                    # Backend application
│   ├── api/v1/endpoints/   # API routes
│   ├── models/             # Database models
│   ├── schemas/            # Pydantic schemas
│   ├── services/           # Business logic
│   ├── ai/                 # AI question engine
│   ├── exporters/          # Document export engine
│   ├── scrapers/           # Web scraping module
│   └── ocr/                # OCR module
├── frontend/               # Vue 3 frontend
│   └── src/views/          # Page components
├── data/                   # Runtime data
└── tests/                  # Tests
```

### License

MIT
