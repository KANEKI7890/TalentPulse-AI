# 企业研发人才画像与员工离职风险预警平台（TalentPulse AI）—— 总体开发规范与工程文档

> **文档用途**：本项目（`e:\kf\xm`）为武汉工程大学 2024 级《软件开发综合训练》课程设计全栈工程项目。本 `prompts.md` 作为项目总体开发蓝图、技术架构规范、AI 协作规则指南与最终训练报告（≥5000 字）的数据及结构依据。

---

## 0. AI 协作模式与执行守则（最高优先级，全程遵守）

本项目采用 **「Agent 分步引导 + 开发者亲手编码」** 的结对学习开发模式，任何参与本项目的 AI Agent 必须严格遵守以下规则：

1. **先讲清步骤、方法与工具，再由开发者编码**：
   - 每推进一个开发子步骤前，Agent 必须先明确列出：
     1. **本步目标**：要完成的功能/文件、所属模块以及完成后的验收标准；
     2. **实现思路与方法**：核心逻辑流程、类/函数/接口设计要点与常见避坑提示；
     3. **所需工具与技术栈 API**：本步会用到的命令、库、框架机制或关键方法名。
2. **默认严禁给出完整代码实现**：
   - **除非开发者明确发出“你直接生成”或等效的直接生成指令，否则 Agent 不得输出完整代码实现，也不得直接代写项目源码文件。**
   - 当开发者卡壳或询问细节时，优先提供**思路拆解、结构大纲、参数说明或局部关键片段提示**，把实际编码权留给开发者。
3. **审查与验证职责**：
   - 开发者完成本步编码后，Agent 负责进行 **Code Review（查错、提优化建议、核对是否符合本规范）**，协助排查报错、验证运行结果，确认通过后再引导进入下一步。

---

## 1. 项目概览与课程要求对齐

### 1.1 基本信息
- **项目名称**：企业研发人才画像与员工离职风险预警平台（英文名：`TalentPulse AI`）
- **GitHub 远程仓库**：`https://github.com/KANEKI7890/TalentPulse-AI`
- **本地工作目录**：`e:\kf\xm`
- **选题性质**：自主命题（聚焦企业研发团队效能分析、机器学习多模型离职预警、人才画像聚类与大语言模型辅助管理决策）
- **开发模式**：当前按**单人全栈开发**推进工程落地；项目管理文档（WBS、甘特图）按课程标准流程分阶段规范沉淀，Git 采用标准分支合并流（Git Flow）并同步推送至 GitHub 仓库。

### 1.2 课程硬性指标逐条对齐表
| 课程硬性要求 | 本项目落实方案 |
| :--- | :--- |
| **1. 规范的需求分析模型** | 明确 `HR/研发主管（admin）` 与 `普通研发员工（employee）` 双角色、完整用例、核心实体关系及 URPS 非功能需求。 |
| **2. 前后端分离架构** | **前端**：Vue 3 + Vite + TypeScript + Element Plus + Pinia + ECharts 5<br>**后端**：FastAPI + SQLAlchemy 2.0 + Pydantic v2 + MySQL 8.4.8 |
| **3. 至少 3 个核心功能模块** | 共设计 **5 大核心功能模块**：① 统一认证与 RBAC 权限管理；② 研发人才档案与效能数据管理（含 CSV 批量导入导出）；③ ML 离职风险预测、聚类画像与 What-If 留人仿真引擎；④ DeepSeek 大模型智能决策顾问；⑤ ECharts 多维 BI 可视化驾驶舱。 |
| **4. AI 技术应用** | **双引擎 AI 架构**：<br>① **机器学习引擎（Scikit-learn）**：LogisticRegression vs RandomForest vs GradientBoosting 三模型对比分类预测、特征重要度归因、K-Means 人才状态聚类（含 PCA 降维可视化）、What-If 干预仿真；<br>② **大语言模型（DeepSeek API）**：流式生成《一对一留任面谈提纲与改善方案》、员工《职业成长与工作平衡建议》、上下文感知多轮人才分析对话。 |
| **5. 项目管理与 Git 规范** | 遵循 Git Flow（`main` / `develop` / `feature/*`），规范 Commit Message（Conventional Commits），确保 **≥ 6 次有效提交且包含真实分支合并记录**。 |
| **6. 测试、文档与部署** | 提供 Pytest 后端单元测试与接口测试、并发响应时间/QPS 基准测试脚本、完整带注释 DDL、可选 `Docker Compose` 编排，直接支撑 5000+ 字报告与答辩 PPT。 |

---

## 2. 技术栈与本地开发环境规范

### 2.1 技术选型清单
| 层级 | 技术选型 | 版本/说明 | 选型理由 |
| :--- | :--- | :--- | :--- |
| **前端框架** | Vue 3 + Vite + TypeScript | Composition API (`<script setup>`) | 响应速度快、类型安全、官方指南首选前端框架 |
| **UI 与状态** | Element Plus + Pinia + Vue Router 4 | 动态权限路由 | 企业级中后台标准组件库，支持表格分页、抽屉、滑块仿真交互 |
| **数据可视化** | ECharts 5 + `marked` | 饼图、雷达图、散点图、热力/柱状图 | 丰富交互图表 + DeepSeek 流式 Markdown 实时渲染 |
| **后端框架** | FastAPI + Uvicorn | Python 异步高性能 Web 框架 | 自带 Swagger/OpenAPI 3.0 文档（直接对应课程接口文档要求），Pydantic v2 强校验 |
| **数据持久化** | MySQL 8.4.8 + SQLAlchemy 2.0 + PyMySQL | 关系型数据库 + ORM | 本地 MySQL 8.4.8 服务已就绪，事务可靠，支持复杂聚合与索引优化 |
| **安全认证** | JWT (`python-jose`) + `passlib` (`bcrypt`) | Bearer Token + RBAC | 实现主管/员工角色数据权限物理隔离 |
| **机器学习** | `scikit-learn 1.7.1` + `pandas 2.3.3` + `numpy 2.2.5` + `joblib` | 本地推理与在线重训 | 与 FastAPI 原生同进程高效协作，支持实时预测与 What-If 滑块试算 |
| **大模型接口** | `openai` SDK（兼容 DeepSeek API） | `base_url="https://api.deepseek.com"`，模型 `deepseek-chat` | 支持 SSE 流式输出，内置无 Key/网络异常时的本地规则兜底模板 |

### 2.2 本地环境整备规范（重要）
经检查本地环境：`Git 2.45.1`、`Node.js v24.14.1`（`npm.cmd 11.11.0`）、`MySQL 8.4.8`（服务运行中）均已安装；ML 库目前在 Conda 环境 `sclearn`（Python 3.10.22），Web 库在 `base`（Python 3.13.5）。
- **Python 统一环境策略**：基于 `sclearn` 克隆创建本项目专属 Conda 环境 `talent_pulse`（避免污染原 `sclearn`），并在其中安装后端所需全部依赖：
  ```bash
  conda create -n talent_pulse --clone sclearn -y
  conda activate talent_pulse
  pip install fastapi "uvicorn[standard]" sqlalchemy pymysql cryptography pydantic-settings "python-jose[cryptography]" passlib "bcrypt==4.0.1" python-multipart openai httpx pytest
  ```
- **PowerShell 执行 `npm` 注意事项**：当前 Windows PowerShell 执行策略拦截了 `npm.ps1`，命令行统一使用 `npm.cmd`（或执行一次 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`）。
- **敏感配置管理**：所有密钥通过 `e:\kf\xm\.env` 管理（严禁提交到 Git），模板由 `.env.example` 维护：
  ```env
  MYSQL_HOST=127.0.0.1
  MYSQL_PORT=3306
  MYSQL_USER=root
  MYSQL_PASSWORD=your_mysql_password
  MYSQL_DB=talent_pulse
  JWT_SECRET_KEY=replace_with_random_32_char_secret
  JWT_EXPIRE_MINUTES=720
  DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx
  DEEPSEEK_BASE_URL=https://api.deepseek.com
  DEEPSEEK_MODEL=deepseek-chat
  ```

---

## 3. 需求分析与系统角色设计

### 3.1 系统参与角色与权限矩阵（RBAC）
| 功能域 | HR / 研发主管 (`admin`) | 普通研发员工 (`employee`) | 权限说明 |
| :--- | :---: | :---: | :--- |
| 登录 / 修改个人密码 | ✅ | ✅ | JWT 校验 |
| 全局 BI 驾驶舱看板 | ✅ | ❌ | 员工仅见个人工作台，保护组织敏感数据 |
| 全员档案 CRUD 与 CSV 导入导出 | ✅ | ❌ | 主管维护组织与研发效能数据 |
| 个人工作台（自身画像/效能雷达） | ✅ | ✅ | 员工仅能查询本人 `employee_id` 关联数据 |
| ML 模型重训、多模型评估对比 | ✅ | ❌ | 主管可管理算法模型版本与指标 |
| 全员离职风险预警清单 & 归因 | ✅ | ❌ | **隐私边界**：员工端不展示离职风险评分 |
| What-If 留人策略仿真 | ✅ | ❌ | 模拟调薪/减负/调岗对风险概率的影响 |
| DeepSeek AI 留任面谈方案生成 | ✅ | ❌ | 生成主管视角的面谈提纲与保留方案 |
| DeepSeek AI 个人成长与平衡建议 | ✅ | ✅ | 生成员工视角的技能成长与健康作息建议 |
| DeepSeek AI 数据问答助手 | ✅（全团队上下文） | ✅（仅限本人成长问答） | 上下文严格随角色隔离 |

### 3.2 非功能需求（URPS 规范，对应报告 2.1.4）
- **Usability（易用性）**：界面布局简洁清晰，支持表格分页/条件检索、CSV 模板一键下载导入、What-If 实时滑动交互、AI 建议流式打字机呈现。
- **Reliability（可靠性）**：后端采用统一全局异常拦截与事务回滚；DeepSeek API 调用设置超时（30s）与异常捕获，API 不可用时自动降级为基于 ML 归因因子的结构化本地策略建议，确保演示零崩溃。
- **Performance（性能）**：常规 CRUD 与单人 ML 实时预测接口 P95 响应时间 < 200ms；看板聚合查询通过 SQL 索引与预计算预测表控制 < 300ms；DeepSeek 报告采用 SSE 流式首字响应 < 2s。
- **Supportability（可维护性）**：前后端严格分层（Router -> Service -> ORM Model；API -> Store -> View），核心算法封装在独立 `ml_engine.py`，支持模型版本记录与热切换。
- **Security（安全性）**：密码采用 `bcrypt` 加盐哈希存储；全站接口除登录/注册/健康检查外均强制 JWT 鉴权；ORM 参数化查询彻底杜绝 SQL 注入；配置 CORS 白名单；敏感环境变量不入库、不入 Git。

---

## 4. 系统总体架构与核心业务设计

### 4.1 分层架构图
```text
┌──────────────────────────────────────────────────────────────────────┐
│                       前端展示层 (Vue 3 + TS + Vite)                   │
│  [BI 驾驶舱]  [人才档案管理]  [风险预警与What-If仿真]  [ML实验室]  [AI顾问] │
│         Element Plus UI  |  ECharts 5  |  Pinia  |  Axios/SSE         │
└──────────────────────────────────┬───────────────────────────────────┘
                                   │ HTTP / RESTful JSON / SSE Stream
┌──────────────────────────────────▼───────────────────────────────────┐
│                      API 网关与控制层 (FastAPI)                       │
│   Auth/RBAC 中间件  |  Pydantic v2 参数校验  |  Swagger OpenAPI 文档    │
│   /api/auth  /api/employees  /api/ml  /api/ai  /api/dashboard         │
└──────────┬───────────────────────┬───────────────────────┬───────────┘
           │                       │                       │
┌──────────▼──────────┐  ┌─────────▼──────────┐  ┌─────────▼──────────┐
│   业务逻辑服务层      │  │   机器学习推理引擎    │  │   大模型决策服务     │
│  Employee / Dept    │  │  Scikit-learn 1.7  │  │  DeepSeek API      │
│  CSV 清洗导入导出    │  │  LR / RF / GBDT    │  │  Prompt Context    │
│  Dashboard 聚合     │  │  K-Means + PCA     │  │  流式生成 & 兜底    │
└──────────┬──────────┘  └─────────┬──────────┘  └─────────┬──────────┘
           │                       │                       │
┌──────────▼───────────────────────▼───────────────────────▼───────────┐
│               数据持久化与模型存储层                                     │
│      MySQL 8.4.8 (6张核心业务与分析表)   |   本地 .joblib 模型文件仓库   │
└──────────────────────────────────────────────────────────────────────┘
```

### 4.2 机器学习引擎设计（`ml_engine.py`）

#### 4.2.1 特征工程（12 个核心研发特征）
全部基于数值与有序编码特征构建，经 `StandardScaler` 标准化（封装于 `Pipeline` 避免数据泄露）：
1. `tenure_years`：司龄（年）
2. `monthly_hours`：月均工时（小时）
3. `overtime_hours`：月均加班时长（小时）
4. `project_count`：并行负责项目数
5. `commit_score`：研发代码/任务活跃度评分（0–100）
6. `last_eval_score`：最近一次绩效评分（0–100）
7. `satisfaction_level`：工作满意度指数（0.00–1.00）
8. `monthly_salary`：月薪（千元 RMB）
9. `years_since_promotion`：距上次晋升年数
10. `unused_leave_days`：积压未休年假天数
11. `training_times`：近一年技术培训/分享次数
12. `dept_load_ratio`（衍生特征）：加班占比 `overtime_hours / max(monthly_hours, 1)`

#### 4.2.2 任务 1：离职风险监督分类与多模型对比
- 数据集按 **80% 训练集 / 20% 测试集**（`stratify=y` 分层抽样）划分。
- 并行训练与评估 3 种经典分类算法：
  1. **逻辑回归（`LogisticRegression`）**—— 线性可解释基线模型
  2. **随机森林（`RandomForestClassifier`）**—— 抗噪强、自带特征重要度
  3. **梯度提升树（`GradientBoostingClassifier`）**—— 非线性拟合精度高
- 记录每个模型的 `Accuracy`、`Precision`、`Recall`、`F1-Score`、`ROC-AUC` 及 `Confusion Matrix`，默认自动选取 `ROC-AUC`（次选 `F1`）最高者作为当前激活模型（`is_active=True`），同时支持管理员在“ML 实验室”切换对比。
- **风险分级阈值**：
  - `risk_probability >= 0.70` → `HIGH`（高风险，红色预警）
  - `0.40 <= risk_probability < 0.70` → `MEDIUM`（中风险，橙色关注）
  - `risk_probability < 0.40` → `LOW`（低风险，绿色健康）
- **单人可解释归因（Top-5 Risk Drivers）**：结合当前样本各特征相对团队中位数的偏离方向（z-score）与模型特征权重（`feature_importances_` 或 `coef_` 绝对值）计算单人风险贡献度，输出可读中文归因描述（如 *“月均加班 48h，高于研发均值 71%，贡献度 +26%”*）。

#### 4.2.3 任务 2：人才状态无监督聚类（K-Means + PCA）
- 选取核心状态维度（工时、加班、绩效、满意度、代码活跃度、晋升间隔）进行标准化后执行 **K-Means（`n_clusters=4`）**，计算 **轮廓系数（Silhouette Score）**。
- 训练完成后根据各簇质心特征均值自动映射语义化画像标签（不写死索引，按质心规则动态打标，保证每次重训标签准确）：
  - **高潜核心骨干**：高绩效 + 高代码活跃 + 较高满意度
  - **过劳倦怠高危群**：最高加班/工时 + 较低满意度
  - **成长停滞期**：最高晋升间隔 + 偏低培训/活跃度
  - **稳定贡献者**：其余均衡状态人群
- 使用 **PCA（`n_components=2`）** 投影至二维平面 `(pca_x, pca_y)`，供前端绘制直观的群体分布散点图。

#### 4.2.4 任务 3：交互式 What-If 留人策略仿真
- 接收 `employee_id` 与调节参数：`salary_delta_pct`（调薪百分比 `-10` ~ `+30`）、`overtime_delta_hours`（加班时长调整 `-40` ~ `+10`）、`project_delta`（并行项目数增减 `-3` ~ `+2`）、`promotion_reset`（是否给予晋升/职级突破 `bool`）、`satisfaction_boost`（预期管理改善带来的满意度提升 `0` ~ `+0.25`）。
- 构造反事实特征向量，调用当前激活模型计算**原始风险概率 vs 干预后风险概率 vs 风险降幅**，并即时返回是否跨越风险等级边界。

### 4.3 DeepSeek 大模型决策顾问设计（`deepseek_service.py`）
- **场景 1：`RETENTION_PLAN`（主管视角・一对一留任面谈方案，SSE 流式输出）**
  - 输入上下文：员工脱敏业务特征 + ML 预测风险概率与等级 + 所属 K-Means 人才画像 + Top 5 归因因子 +（可选）What-If 仿真调优后的建议参数。
  - 输出结构化 Markdown：
    1. 核心风险诊断摘要
    2. 1v1 留任沟通切入点与话术建议（3 条具体话术）
    3. 可落地的资源/薪酬/工作负载调整建议
    4. 未来 30 天跟踪检查清单（Checkpoints）
- **场景 2：`GROWTH_ADVICE`（员工视角・个人成长与工作平衡建议，SSE 流式输出）**
  - **脱敏约束**：输入仅包含工时分布、技能活跃度、培训次数、工作平衡状态，**绝不向模型暴露或输出“离职概率/离职标签”**，输出积极的效能提升与健康工作节奏建议。
- **场景 3：`QA_CHAT`（多轮人才数据分析对话）**
  - 每次请求动态注入数据库实时统计摘要（各部门人数、平均加班、高风险分布、当前最优模型指标）或指定员工画像，使 DeepSeek 回答严密基于系统真实数据（Data-Grounded）。
- **容错兜底**：若 `DEEPSEEK_API_KEY` 未配置或网络超时，自动回退到基于特征归因规则的本地高质量模板生成，并在返回标记 `is_fallback=true` 提示用户。

---

## 5. 数据库设计（MySQL 8.4.8）

共设计 **6 张核心表**（全表采用 `utf8mb4` 字符集与 `InnoDB` 引擎，完整建表语句维护在 `backend/sql/init.sql`）：

| 序号 | 表名 | 中文名 | 核心功能与关键字段 | 关联关系 |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `department` | 研发部门表 | `id`, `dept_code`, `name`, `manager_name`, `target_headcount` | 被 `employee_profile` 引用 |
| 2 | `employee_profile` | 研发员工档案与效能表 | `id`, `emp_no`(唯一), `name`, `dept_id`, `job_title`, `job_level`, 11 项研发效能与满意度字段, `is_left_history` | 外键 `dept_id -> department.id` |
| 3 | `sys_user` | 系统账号与权限表 | `id`, `username`(唯一), `password_hash`, `role`(`admin`/`employee`), `employee_id`, `is_active` | 可选外键 `employee_id -> employee_profile.id` |
| 4 | `ml_model_run` | ML 模型训练评估记录表 | `id`, `run_tag`, `algorithm_name`, 5 项分类指标(`accuracy`..`roc_auc`), `silhouette_score`, `feature_importances_json`, `confusion_matrix_json`, `model_path`, `is_active` | 被 `risk_prediction` 引用 |
| 5 | `risk_prediction` | 员工风险预测与聚类表 | `id`, `employee_id`, `model_run_id`, `risk_probability`, `risk_level`, `cluster_id`, `cluster_label`, `pca_x`, `pca_y`, `top_factors_json` | 外键 `employee_id`, `model_run_id` |
| 6 | `ai_advice_log` | DeepSeek AI 诊断日志表 | `id`, `employee_id`, `user_id`, `scene_type`, `prompt_snapshot`, `response_markdown`, `model_name`, `token_usage`, `latency_ms` | 外键 `employee_id`, `user_id` |

### 仿真种子数据规格（`seed_data.py`）
- 内置生成 **5 个研发部门**（基础架构部、AI 算法部、前端体验部、业务中台部、质量效能部）和 **500 名研发员工** 仿真数据。
- **科学因果规律注入**（确保 ML 模型训练真实收敛，AUC 稳定在 `0.86~0.94`）：
  - 高加班（`> 45h/月`）+ 低满意度（`< 0.42`）+ 长期未晋升（`>= 3年`）或项目过载（`>= 5个`）显著提升离职概率；
  - 高薪资竞争力 + 适度培训 + 合理工时显著降低离职概率；
  - 预留 2 个演示账号：
    - 主管管理员：`admin` / `Admin@123`
    - 演示研发员工：`emp001` / `Emp@123`（绑定具体员工档案 `EMP0001`）

---

## 6. RESTful API 接口规划（FastAPI）

所有业务接口统一前缀 `/api`，响应采用清晰结构，错误统一返回 HTTP 状态码 + `{ "detail": "..." }`：

| 模块 | 方法与路径 | 权限 | 核心功能 |
| :--- | :--- | :--- | :--- |
| **系统健康** | `GET /api/health` | 公开 | 服务、MySQL 连接与模型就绪状态探针 |
| **认证权限** | `POST /api/auth/login` | 公开 | 用户名密码登录，签发 JWT |
| | `POST /api/auth/register` | 公开 | 注册普通员工账号（可绑定工号） |
| | `GET /api/auth/me` | 登录 | 获取当前登录用户信息与关联档案 |
| **部门管理** | `GET /api/departments` | 登录 | 部门列表及在职统计 |
| | `POST /api/departments` | `admin` | 新增研发部门 |
| **员工管理** | `GET /api/employees` | `admin` | 分页、关键词、部门、风险等级筛选列表 |
| | `GET /api/employees/me` | 登录 | 员工获取本人档案与状态摘要 |
| | `GET /api/employees/{id}` | `admin`/本人 | 单人详情（含最新预测与历史 AI 报告，员工本人隐藏风险分） |
| | `POST /api/employees` | `admin` | 新增员工（自动触发单人风险评估） |
| | `PUT /api/employees/{id}` | `admin` | 编辑员工信息（同步重算风险） |
| | `DELETE /api/employees/{id}` | `admin` | 删除员工及关联预测记录 |
| | `POST /api/employees/import-csv` | `admin` | 批量上传 CSV 导入与清洗校验 |
| | `GET /api/employees/export-csv` | `admin` | 导出筛选后的员工与风险评估结果 CSV |
| **ML 引擎** | `POST /api/ml/train` | `admin` | 触发三模型对比训练 + K-Means 聚类 + 全量刷新预测 |
| | `GET /api/ml/runs` | `admin` | 获取所有历史训练与模型评估对比列表 |
| | `POST /api/ml/runs/{id}/activate` | `admin` | 切换当前激活模型并全量重算风险 |
| | `POST /api/ml/predict/{employee_id}` | `admin` | 单人实时预测与 Top-5 特征归因 |
| | `POST /api/ml/what-if` | `admin` | What-If 留人策略仿真试算 |
| **DeepSeek AI** | `POST /api/ai/retention-plan/{employee_id}` | `admin` | 流式（SSE）生成主管留任面谈方案并落库 |
| | `POST /api/ai/growth-advice` | 登录 | 流式（SSE）生成个人成长与健康作息建议 |
| | `POST /api/ai/chat` | 登录 | 上下文感知多轮人才分析对话（SSE/JSON） |
| | `GET /api/ai/logs` | 登录 | 查询历史 AI 诊断记录（按角色过滤） |
| **BI 驾驶舱** | `GET /api/dashboard/overview` | `admin` | KPI 指标、部门风险分布、聚类分布、PCA 散点、特征重要度 |
| | `GET /api/dashboard/personal` | 登录 | 员工个人工作台雷达图与部门均值对比数据 |

---

## 7. 前端页面与交互规划（Vue 3 + Element Plus + ECharts）

1. **`/login` 登录与注册页**：现代化企业数据风卡片，内置“一键填充体验账号（主管 / 员工）”快捷按钮，方便答辩演示切换视角。
2. **`/dashboard` 全局 BI 驾驶舱（主管）**：4 张核心 KPI 卡片 + 部门离职风险堆叠柱状图 + K-Means PCA 聚类散点图 + 四大画像雷达图 + 全局 Top-10 影响因子横向柱状图 + 加班时长与满意度风险散点图。
3. **`/employees` 研发人才档案管理（主管）**：高级检索、新增/编辑抽屉、CSV 模板下载与批量导入、导出报表、行内快速查看画像。
4. **`/risk-center` 离职风险预警与 What-If 仿真实验室（主管）**：
   - 左侧/顶部：高/中风险员工预警队列（带特征归因标签）；
   - 右侧交互区：选中某位高风险员工，展示 **Top-5 风险诱因条形图** + **What-If 策略滑块面板**（调薪 %、减加班小时、调减项目、晋升开关），实时渲染“干预前 vs 干预后”仪表盘与风险降幅！
5. **`/model-lab` 机器学习模型实验室（主管）**：一键“重新训练三模型 + 聚类”，表格 & ECharts 对比 LogisticRegression / RandomForest / GradientBoosting 的 5 项指标（Accuracy、Precision、Recall、F1、AUC）、混淆矩阵热力图、K-Means 轮廓系数与簇画像特征均值表，支持切换激活模型。
6. **`/ai-advisor` DeepSeek 智能决策顾问（主管/员工自适应）**：
   - 主管模式：选择高风险员工，一键流式生成《一对一留任面谈方案》（Markdown 精美排版 + 历史记录抽屉）+ 团队人才分析对话窗；
   - 员工模式：生成个人成长建议 + 成长问答。
7. **`/my-portal` 个人效能工作台（普通员工）**：展示个人工作负载、代码活跃度、与部门均值对比雷达图、所属正向工作风格提示（完全屏蔽离职风险分数）及 AI 成长建议。

---

## 8. 目录结构规范（`e:\kf\xm\`）

```text
e:\kf\xm\
├── prompts.md                  # 总体开发文档（本文件）
├── README.md                   # 项目启动、环境配置、Git 规范与演示指南
├── .gitignore
├── .env.example
├── docker-compose.yml          # 可选部署方案（MySQL + Backend + Frontend/Nginx）
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── security.py
│   │   ├── models/
│   │   │   └── entities.py
│   │   ├── schemas/
│   │   │   └── dto.py
│   │   ├── routers/
│   │   │   ├── auth.py
│   │   │   ├── departments.py
│   │   │   ├── employees.py
│   │   │   ├── ml.py
│   │   │   ├── ai.py
│   │   │   └── dashboard.py
│   │   ├── services/
│   │   │   ├── ml_engine.py
│   │   │   ├── deepseek_service.py
│   │   │   └── dashboard_service.py
│   │   └── utils/
│   │       └── seed_data.py
│   ├── ml_artifacts/           # 存放训练输出的 .joblib 模型与元信息
│   ├── sql/
│   │   └── init.sql            # 完整带中文注释 DDL 脚本
│   ├── tests/
│   │   ├── test_api.py         # Pytest 自动化接口与业务测试用例（覆盖 TC001~TC012）
│   │   └── benchmark.py        # 响应时间与 QPS 压测脚本（产出答辩 PPT 数据）
│   └── requirements.txt
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── index.html
    └── src/
        ├── api/
        ├── stores/
        ├── router/
        ├── layouts/
        ├── components/
        └── views/
```

---

## 9. 分阶段开发计划与 Git Flow 里程碑

- **远程仓库**：`origin` → `https://github.com/KANEKI7890/TalentPulse-AI.git`
- **分支治理原则**：`main`（稳定发布分支）← `develop`（集成分支）← `feature/*`（按功能拆分的开发分支，使用 `--no-ff` 合并保留清晰拓扑历史，每次里程碑完成同步推送至 GitHub）。

| 阶段 | 分支名称 | 核心任务 | 交付成果 |
| :--- | :--- | :--- | :--- |
| **M1 环境与底座** | `main` → `develop` → `feature/init-scaffold` | 创建 `talent_pulse` 环境；关联 GitHub 仓库与目录；编写 `init.sql`、ORM 模型、500 条仿真数据种子脚本；打通 `/api/health` 与认证 JWT | 数据库建表、种子数据入库、前后端工程骨架可运行并推送首版分支记录 |
| **M2 核心业务与 ML** | `feature/employee-crud`<br>`feature/ml-engine` | 部门与员工 CRUD + CSV 导入导出；实现三模型训练对比、K-Means+PCA、归因排序、What-If 仿真接口 | Swagger 全接口通过、ML 模型训练收敛并落盘 |
| **M3 AI 顾问与前端** | `feature/deepseek-advisor`<br>`feature/frontend-ui` | 接入 DeepSeek 流式 SSE 建议与多轮对话（含降级兜底）；完成前端 7 个页面与全部 ECharts 联动图 | 前后端全功能联调贯通、双角色演示闭环 |
| **M4 测试与交付物** | `feature/tests-docs` → 合并 `develop` → `main` | Pytest 功能用例测试、并发 QPS/RT 压测、代码安全检查（SQL 注入/XSS/CORS）、撰写 `README.md` 与 `docker-compose.yml` | ≥6 次规范提交与合并记录、全套测试报告数据、可交付运行环境 |

---

## 10. 编码与测试红线（供后续执行严格遵守）

1. **禁止明文硬编码密码或 API Key**：代码仓库中只读 `.env`，`.gitignore` 必须排除 `.env`、`node_modules/`、`__pycache__/`、大体积临时文件。
2. **禁止数据泄露与模型作弊**：特征标准化 `StandardScaler` 必须放在 `sklearn.pipeline.Pipeline` 内部仅在 `X_train` 上 `fit`。
3. **权限边界必须由后端强制执行**：不仅前端菜单隐藏，后端接口必须校验 `current_user.role`，防止普通员工越权访问他人风险分或管理接口。
4. **图表与接口均需支持空状态与异常提示**：前端表单校验完整，网络/AI 超时有友好提示，确保答辩现场操作任意按钮不报未捕获异常。
5. **所有接口改动必须同步覆盖测试**：在 `backend/tests/test_api.py` 留存可复现运行结果，直接对应最终训练报告第五章测试用例表。
