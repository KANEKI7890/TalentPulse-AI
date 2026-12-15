-- ============================================================================
-- TalentPulse AI - 企业研发人才画像与员工离职风险预警平台
-- MySQL 8.4 数据库初始化建表脚本 (DDL)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS `talent_pulse` DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_unicode_ci;

USE `talent_pulse`;

-- 1. 研发部门表
CREATE TABLE IF NOT EXISTS `department` (
    `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '部门主键ID',
    `dept_code` VARCHAR(32) NOT NULL COMMENT '部门编码（唯一）',
    `name` VARCHAR(64) NOT NULL COMMENT '部门名称',
    `manager_name` VARCHAR(64) NOT NULL COMMENT '部门负责人姓名',
    `target_headcount` INT NOT NULL DEFAULT 0 COMMENT '目标编制人数',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_dept_code` (`dept_code`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '研发部门信息表';

-- 2. 研发员工档案与效能特征表
CREATE TABLE IF NOT EXISTS `employee_profile` (
    `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '员工主键ID',
    `emp_no` VARCHAR(32) NOT NULL COMMENT '员工工号（唯一）',
    `name` VARCHAR(64) NOT NULL COMMENT '员工姓名',
    `dept_id` BIGINT NOT NULL COMMENT '所属研发部门ID',
    `job_title` VARCHAR(64) NOT NULL COMMENT '岗位名称',
    `job_level` VARCHAR(16) NOT NULL COMMENT '职级（如P5/P6/P7/P8）',
    `age` INT NOT NULL COMMENT '年龄',
    `tenure_years` DECIMAL(4, 1) NOT NULL COMMENT '司龄（年）',
    `monthly_hours` DECIMAL(5, 1) NOT NULL COMMENT '月均总工时（小时）',
    `overtime_hours` DECIMAL(5, 1) NOT NULL COMMENT '月均加班时长（小时）',
    `project_count` INT NOT NULL DEFAULT 1 COMMENT '并行负责项目数',
    `commit_score` DECIMAL(5, 2) NOT NULL COMMENT '研发代码与任务活跃度评分（0-100）',
    `last_eval_score` DECIMAL(5, 2) NOT NULL COMMENT '最近一次绩效考核评分（0-100）',
    `satisfaction_level` DECIMAL(4, 3) NOT NULL COMMENT '工作满意度指数（0.000-1.000）',
    `monthly_salary` DECIMAL(6, 2) NOT NULL COMMENT '月薪（千元RMB）',
    `years_since_promotion` DECIMAL(4, 1) NOT NULL DEFAULT 0.0 COMMENT '距上次晋升年数',
    `unused_leave_days` INT NOT NULL DEFAULT 0 COMMENT '积压未休年假天数',
    `training_times` INT NOT NULL DEFAULT 0 COMMENT '近一年技术培训与分享次数',
    `is_left_history` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '历史离职样本标记（0在职/1已离职）',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_emp_no` (`emp_no`),
    KEY `idx_emp_dept` (`dept_id`),
    KEY `idx_emp_left` (`is_left_history`),
    CONSTRAINT `fk_emp_dept` FOREIGN KEY (`dept_id`) REFERENCES `department` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '研发员工档案与效能特征表';

-- 3. 系统账号与权限表
CREATE TABLE IF NOT EXISTS `sys_user` (
    `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '用户主键ID',
    `username` VARCHAR(64) NOT NULL COMMENT '登录用户名（唯一）',
    `password_hash` VARCHAR(255) NOT NULL COMMENT 'bcrypt加密密码哈希',
    `role` VARCHAR(20) NOT NULL DEFAULT 'employee' COMMENT '系统角色（admin主管/employee普通员工）',
    `employee_id` BIGINT NULL COMMENT '关联员工档案ID（主管账号可为空）',
    `is_active` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '账号启用状态（1启用/0禁用）',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_username` (`username`),
    KEY `idx_user_emp` (`employee_id`),
    CONSTRAINT `fk_user_emp` FOREIGN KEY (`employee_id`) REFERENCES `employee_profile` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '系统登录账号与RBAC权限表';

-- 4. 机器学习模型训练与评估记录表
CREATE TABLE IF NOT EXISTS `ml_model_run` (
    `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '模型训练批次主键ID',
    `run_tag` VARCHAR(64) NOT NULL COMMENT '训练批次标签（如run_20261201_153000）',
    `algorithm_name` VARCHAR(64) NOT NULL COMMENT '算法名称（LogisticRegression/RandomForest/GradientBoosting）',
    `train_samples` INT NOT NULL COMMENT '训练集样本数量',
    `test_samples` INT NOT NULL COMMENT '测试集样本数量',
    `accuracy` DECIMAL(6, 4) NOT NULL COMMENT '测试集准确率（Accuracy）',
    `precision_score` DECIMAL(6, 4) NOT NULL COMMENT '测试集精确率（Precision）',
    `recall_score` DECIMAL(6, 4) NOT NULL COMMENT '测试集召回率（Recall）',
    `f1_score` DECIMAL(6, 4) NOT NULL COMMENT '测试集F1分数（F1-Score）',
    `roc_auc` DECIMAL(6, 4) NOT NULL COMMENT '测试集ROC-AUC指标',
    `silhouette_score` DECIMAL(6, 4) NOT NULL COMMENT 'K-Means聚类轮廓系数（Silhouette Score）',
    `feature_importances_json` JSON NOT NULL COMMENT '全局特征重要度排序JSON',
    `confusion_matrix_json` JSON NOT NULL COMMENT '测试集混淆矩阵JSON',
    `model_path` VARCHAR(255) NOT NULL COMMENT '持久化joblib模型文件路径',
    `is_active` TINYINT(1) NOT NULL DEFAULT 0 COMMENT '是否为当前线上激活模型（1是/0否）',
    `created_by` BIGINT NULL COMMENT '触发本次训练的用户ID',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '训练完成时间',
    PRIMARY KEY (`id`),
    KEY `idx_ml_active` (`is_active`),
    CONSTRAINT `fk_ml_creator` FOREIGN KEY (`created_by`) REFERENCES `sys_user` (`id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '机器学习模型训练与评估记录表';

-- 5. 员工离职风险预测与人才画像聚类结果表
CREATE TABLE IF NOT EXISTS `risk_prediction` (
    `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '风险预测记录主键ID',
    `employee_id` BIGINT NOT NULL COMMENT '员工ID',
    `model_run_id` BIGINT NOT NULL COMMENT '关联ML训练批次ID',
    `risk_probability` DECIMAL(5, 4) NOT NULL COMMENT '预测离职风险概率（0.0000-1.0000）',
    `risk_level` VARCHAR(16) NOT NULL COMMENT '风险等级（LOW/MEDIUM/HIGH）',
    `cluster_id` INT NOT NULL COMMENT 'K-Means聚类簇编号（0-3）',
    `cluster_label` VARCHAR(32) NOT NULL COMMENT '语义化人才画像标签',
    `pca_x` DECIMAL(8, 4) NOT NULL COMMENT 'PCA二维投影X坐标',
    `pca_y` DECIMAL(8, 4) NOT NULL COMMENT 'PCA二维投影Y坐标',
    `top_factors_json` JSON NOT NULL COMMENT '单人Top-5风险驱动因子归因JSON',
    `predicted_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '预测计算时间',
    PRIMARY KEY (`id`),
    KEY `idx_pred_emp` (`employee_id`),
    KEY `idx_pred_run` (`model_run_id`),
    KEY `idx_pred_level` (`risk_level`),
    CONSTRAINT `fk_pred_emp` FOREIGN KEY (`employee_id`) REFERENCES `employee_profile` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT `fk_pred_run` FOREIGN KEY (`model_run_id`) REFERENCES `ml_model_run` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '员工离职风险预测与聚类画像表';

-- 6. DeepSeek大模型智能诊断与对话日志表
CREATE TABLE IF NOT EXISTS `ai_advice_log` (
    `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT 'AI诊断记录主键ID',
    `employee_id` BIGINT NULL COMMENT '关联员工ID（全局团队分析对话可为空）',
    `user_id` BIGINT NOT NULL COMMENT '发起请求的登录用户ID',
    `scene_type` VARCHAR(32) NOT NULL COMMENT '场景类型（RETENTION_PLAN/GROWTH_ADVICE/QA_CHAT）',
    `prompt_snapshot` TEXT NOT NULL COMMENT '发送给大模型的提示词与上下文快照',
    `response_markdown` MEDIUMTEXT NOT NULL COMMENT '大模型输出的Markdown建议正文',
    `model_name` VARCHAR(64) NOT NULL DEFAULT 'deepseek-chat' COMMENT '使用的模型名称',
    `token_usage` INT NOT NULL DEFAULT 0 COMMENT '本次调用消耗Token总数',
    `latency_ms` INT NOT NULL DEFAULT 0 COMMENT '生成耗时（毫秒）',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_ai_emp` (`employee_id`),
    KEY `idx_ai_user` (`user_id`),
    KEY `idx_ai_scene` (`scene_type`),
    CONSTRAINT `fk_ai_emp` FOREIGN KEY (`employee_id`) REFERENCES `employee_profile` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT `fk_ai_user` FOREIGN KEY (`user_id`) REFERENCES `sys_user` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'DeepSeek大模型诊断与问答日志表';