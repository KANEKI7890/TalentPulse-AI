# TalentPulse AI — 企业研发人才画像与员工离职风险预警平台

TalentPulse AI 是一个面向研发团队的人才数据分析与离职风险决策系统，采用前后端分离架构与「**Scikit-learn 机器学习预测 + DeepSeek 大模型决策辅助**」双引擎设计，结合 Cirrus × Liquid Glass 界面风格，支持从人才档案管理、模型训练对比、What-If 留人仿真到 AI 留任方案生成的完整业务闭环。

---

## 核心功能模块

- **全局 BI 驾驶舱（`/dashboard`）**
  - 展示组织在职/高风险人数、平均离职概率、平均月度加班与满意度等核心 KPI。
  - 提供 PCA 降维聚类散点图、部门高风险人员分布、四大人才画像多维雷达图、加班时长 vs 满意度关联分布及模型特征重要性排行。
- **研发人才档案管理（`/employees`）**
  - 支持部门管理与研发员工档案的增删改查、关键词与部门/风险等级多维度筛选、分页检索。
  - 支持员工档案的 CSV 批量导入与导出。
- **离职风险预警与 What-If 仿真（`/risk-center`）**
  - 展示高/中/低风险分层人员列表与单员工风险详情、Top 风险归因因子。
  - 支持实时调节调薪幅度、加班时长变化、项目数量增减、晋升周期重置与满意度提升，动态仿真干预后的离职概率变化。
- **机器学习模型实验室（`/model-lab`）**
  - 内置 `LogisticRegression`、`RandomForest`、`GradientBoosting` 三类二分类算法训练与对比（Accuracy、Precision、Recall、F1、ROC-AUC）。
  - 支持一键激活线上推理模型，并提供基于 K-Means + PCA 的研发人才四维分群画像。
- **DeepSeek 智能决策顾问（`/ai-advisor`）**
  - 基于 SSE（Server-Sent Events）流式生成面向管理者的 **1v1 留任面谈方案**与面向员工的 **个人成长建议**。
  - 支持关联员工画像上下文的多轮问答；当未配置 `DEEPSEEK_API_KEY` 或上游不可用时，自动降级为本地规则引擎输出结构化建议并记录日志。
- **个人效能工作台（`/my-portal`）与 RBAC 鉴权（`/login`）**
  - 基于 JWT 的登录与员工账号注册流程，严格隔离 `admin`（管理员）与 `employee`（员工）路由与接口权限。
  - 员工登录后可查看个人多维能力雷达图与成长建议。

---

## 技术栈

| 层级 | 技术选型 |
| --- | --- |
| **前端** | Vue 3、TypeScript、Vite 6、Element Plus、Pinia、Vue Router 4、ECharts 5、Marked |
| **后端** | FastAPI、SQLAlchemy 2.0、Pydantic v2、PyMySQL、Python-Jose (JWT)、Passlib / Bcrypt |
| **机器学习** | Scikit-learn、Pandas、NumPy、Joblib |
| **大模型** | DeepSeek API（OpenAI Python SDK + SSE 流式响应 + 本地规则兜底） |
| **数据库与部署** | MySQL 8.4、Docker、Docker Compose、Nginx |

---

## 项目目录结构

```text
.
├── backend/
│   ├── app/
│   │   ├── core/          # 配置加载、数据库连接、JWT 安全与鉴权依赖
│   │   ├── models/        # SQLAlchemy ORM 实体模型
│   │   ├── routers/       # FastAPI 路由（auth / departments / employees / ml / ai / dashboard）
│   │   ├── schemas/       # Pydantic 请求与响应数据模型
│   │   ├── services/      # 机器学习引擎、DeepSeek 流式服务、BI 聚合逻辑
│   │   ├── utils/         # 合成研发数据集与演示账号初始化脚本
│   │   └── main.py        # FastAPI 应用入口与健康检查
│   ├── ml_artifacts/      # 训练生成的模型文件（*.joblib 已被 .gitignore 忽略）
│   ├── sql/               # 数据库建表脚本 init.sql 与容器初始化脚本 docker-init.sh
│   ├── tests/             # pytest 接口测试与并发压测脚本
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/           # Axios 封装、业务 API 与 SSE 流式客户端
│   │   ├── components/    # ECharts 容器、LiquidGlass、Markdown 渲染组件
│   │   ├── layouts/       # 主布局与导航栏
│   │   ├── router/        # 路由与角色权限守卫
│   │   ├── stores/        # Pinia 认证状态管理
│   │   └── views/         # 各业务页面视图
│   ├── tests/             # 前端 SSE 流式解析单元测试
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── .env.example           # 环境变量模板（请勿提交真实 .env）
├── docker-compose.yml     # MySQL + Backend + Frontend 一键编排
└── README.md
```

---

## 快速启动

### 1. 配置环境变量

先复制模板生成本地 `.env` 文件（`.env` 已被 `.gitignore` 忽略，不会被上传到仓库）：

```bash
copy .env.example .env
```

按实际环境编辑 `.env`：

- `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DB`：MySQL 8.4 连接信息。
- `JWT_SECRET_KEY`：用于签发和校验 JWT 的密钥，**长度须不少于 32 字节**且不能保留示例占位符。
- `DEEPSEEK_API_KEY`（可选）：填写后开启 DeepSeek 大模型远程流式顾问；留空时系统自动切换为本地规则兜底。

---

### 2. 本地开发启动

#### 后端（FastAPI + MySQL）

1. **初始化 MySQL 数据库与表结构**

   ```powershell
   Get-Content backend/sql/init.sql -Raw -Encoding UTF8 | mysql -u root -p --default-character-set=utf8mb4
   ```

2. **激活 Python 环境并导入演示数据（500 条研发员工数据）**

   ```bash
   conda activate talent_pulse
   cd backend
   pip install -r requirements.txt
   python -m app.utils.seed_data
   ```

3. **启动后端服务**

   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

   - 接口文档（Swagger）：`http://127.0.0.1:8000/docs`
   - 健康检查：`http://127.0.0.1:8000/api/health`

#### 前端（Vue 3 + Vite）

```bash
cd frontend
npm install
npm run dev
```

- 默认访问地址：`http://localhost:5173`（Vite 已配置将 `/api` 代理至 `http://127.0.0.1:8000`）。

---

### 3. Docker Compose 一键部署

确保已在项目根目录准备好 `.env` 文件，随后执行：

```bash
docker compose up -d --build
```

服务就绪后访问：

- 前端页面：`http://localhost:5173`
- 后端 API：`http://localhost:8000/docs`

---

## 本地演示账号

运行 `python -m app.utils.seed_data` 后会生成以下本地演示账号（**仅用于本地测试与课程演示**）：

| 角色 | 用户名 | 密码 | 说明 |
| --- | --- | --- | --- |
| 管理员（`admin`） | `admin` | `Admin@123` | 可访问全局驾驶舱、人才档案、风险仿真、模型实验室与 AI 顾问 |
| 普通员工（`employee`） | `emp0001` | `Emp@123` | 可访问个人效能工作台与 AI 成长顾问 |

---

## 后端 API 模块概览

| 路由前缀 | 说明 |
| --- | --- |
| `/api/health` | 数据库连通性、当前激活 ML 模型与员工数据量健康检查 |
| `/api/auth` | 登录、员工账号注册、当前用户信息获取 |
| `/api/departments` | 部门查询与管理 |
| `/api/employees` | 员工档案分页检索、详情、CRUD、CSV 导入/导出 |
| `/api/ml` | 多模型训练对比、模型切换激活、单人风险预测、What-If 仿真与人才聚类 |
| `/api/ai` | SSE 流式留任面谈/成长建议生成、多轮对话与历史记录查询 |
| `/api/dashboard` | 全局 BI 驾驶舱聚合统计数据 |

---

## 测试与构建验证

```bash
# 后端 API 集成测试（基于 SQLite 内存库与 Mock）
cd backend
pytest tests/test_api.py -q

# 前端 SSE 流式解析单元测试
cd frontend
node --test tests/ai-stream.test.mjs

# 前端 TypeScript 类型检查与生产构建
npm run build
```

---

## Git Flow 分支说明

- `main`：稳定发布分支
- `develop`：开发集成分支
- `feature/*`：按功能模块拆分的开发分支，完成后通过 `--no-ff` 合并至 `develop`
