# 背书侠 - MemoryMaster

智能记忆助手，基于艾宾浩斯遗忘曲线和 AI 大模型，帮助你高效记忆任何学习内容。

[English](README_en.md) | 简体中文

## 界面预览

| 首页 | 内容库 |
|:---:|:---:|
| ![首页](assets/02-home-page.png) | ![内容库](assets/04-content-library.png) |

| 训练模式 | 做题模式 |
|:---:|:---:|
| ![训练模式](assets/07-training-mode.png) | ![做题模式](assets/03-quiz-mode.png) |

| 复习模式 | 闪卡模式 |
|:---:|:---:|
| ![复习模式](assets/05-review-mode.png) | ![闪卡模式](assets/08-flashcard-mode.png) |

| 学习画像 | AI 对话 |
|:---:|:---:|
| ![画像](assets/06-profile-analysis.png) | ![AI 对话](assets/01-ai-chat.png) |

| 题目历史 |
|:---:|
| ![题目历史](assets/09-question-history.png) |

## 功能特性

### 核心功能

- **智能内容导入** - 支持文本和 PDF 导入，AI 自动分块、提取关键词、生成标签
- **多种训练模式** - 填空、选择、回忆、语音背诵，全面巩固记忆效果
- **艾宾浩斯复习计划** - 根据遗忘曲线自动安排最佳复习时间，科学抗遗忘
- **学习画像分析** - 分析你的学习风格、记忆速度、薄弱点，提供个性化建议
- **语音识别与播报** - 支持语音输入答题、AI 语音朗读，适配多种学习场景

### 技术亮点

- **多 Agent 架构** - Master Agent、Content Agent、Training Agent、Profile Agent、Memory Agent 协作
- **向量语义检索** - 基于 Chroma 向量数据库，支持相似内容推荐
- **实时训练** - WebSocket 支持实时答题反馈和进度同步
- **本地 PDF 转换** - PDF 在本地转换为图片，保护隐私

## 技术栈

| 层级 | 技术选型 |
|------|----------|
| 前端 | Vue 3 + TypeScript + Vite + Element Plus + Pinia + ECharts |
| 后端 | Python FastAPI + LangChain + Chroma |
| 数据库 | SQLite |
| AI | 支持 OpenAI / SiliconFlow 等兼容 API 的 LLM |

## 项目结构

```
MemoryMaster/
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── agents/          # AI 智能体
│   │   │   ├── master_agent.py
│   │   │   ├── content_agent.py
│   │   │   ├── training_agent.py
│   │   │   ├── profile_agent.py
│   │   │   └── memory_agent.py
│   │   ├── api/             # API 路由
│   │   ├── core/            # 核心配置
│   │   │   ├── config.py
│   │   │   ├── llm.py
│   │   │   ├── stt.py
│   │   │   └── tts.py
│   │   ├── models/          # 数据模型
│   │   └── services/        # 业务服务
│   └── requirements.txt
│
├── frontend/                 # Vue 3 前端
│   ├── src/
│   │   ├── api/             # API 客户端
│   │   ├── components/      # 组件
│   │   ├── views/           # 页面视图
│   │   ├── stores/          # Pinia 状态
│   │   ├── composables/     # 组合式函数
│   │   └── types/           # TypeScript 类型
│   ├── package.json
│   └── vite.config.ts
│
└── AGENTS.md                 # 详细架构设计文档
```

## 快速开始

### 环境要求

- Python 3.10+
- Node.js 18+
- LLM API Key（支持 OpenAI / SiliconFlow 等）

### 后端设置

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# 或 .venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 API Key

# 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 前端设置

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

打开浏览器访问 `http://localhost:5173`

## 环境变量配置

在 `backend/.env` 中配置：

```env
# LLM 配置（必需）
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.siliconflow.cn/v1  # 或你的 API 地址
LLM_MODEL=Qwen/Qwen2.5-7B-Instruct

# STT 语音识别
STT_MODEL=iic/sensevoice_small

# OCR 文字识别
OCR_MODEL=gpt-4o-mini

# Embedding 向量模型
EMBEDDING_MODEL=text-embedding-v3

# TTS 语音合成
TTS_MODEL=fishaudio/fish-speech-2.0
```

## License

MIT License
