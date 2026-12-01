# TalentPulse AI — 企业研发人才画像与员工离职风险预警平台

本项目为武汉工程大学 2024 级《软件开发综合训练》课程设计全栈项目，采用前后端分离架构与「机器学习预测分析 + DeepSeek 大模型决策辅助」双引擎设计。

## 技术栈

- **前端**：Vue 3 + Vite + TypeScript + Element Plus + Pinia + Vue Router + ECharts 5
- **后端**：FastAPI + SQLAlchemy 2.0 + Pydantic v2 + PyMySQL + MySQL 8.4
- **机器学习**：Scikit-learn（LogisticRegression / RandomForest / GradientBoosting 多模型对比、K-Means 聚类 + PCA、特征归因、What-If 留人策略仿真）
- **大语言模型**：DeepSeek API（SSE 流式留任面谈方案、员工成长建议与上下文感知人才问答）

## 本地开发快速准备

1. **激活 Python 专用环境**
   ```bash
   conda activate talent_pulse
   ```
2. **配置本地环境变量**
   ```bash
   copy .env.example .env
   ```
   随后在 `.env` 中填入本地 `MYSQL_PASSWORD`、`JWT_SECRET_KEY` 与 `DEEPSEEK_API_KEY`。

## Git Flow 分支规范

- `main`：稳定发布分支
- `develop`：开发集成分支
- `feature/*`：按功能模块拆分的开发分支，开发完成后通过 `--no-ff` 合并至 `develop` 并同步推送远程仓库
