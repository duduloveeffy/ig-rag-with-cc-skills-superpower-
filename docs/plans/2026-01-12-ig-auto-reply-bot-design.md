# Instagram 自动回复机器人设计文档

## 概述

构建一个基于 Instagram Graph API 的私信自动回复机器人，用于客服和营销场景。采用关键词优先匹配 + GPT 兜底的回复策略。

## 需求总结

| 项目 | 内容 |
|------|------|
| 核心功能 | Instagram 私信自动回复 |
| 使用场景 | 客服 + 营销 |
| 回复策略 | 关键词优先匹配，GPT 兜底 |
| 账号类型 | 商业账号（官方 API） |
| 技术栈 | Python (FastAPI) + React |
| 部署方式 | Webhook 模式（实时） |
| 未来规划 | 接入公司知识库 |

## 整体架构

```
┌─────────────┐    私信     ┌─────────────────────────┐
│  IG 用户    │ ──────────▶ │   Instagram             │
└─────────────┘             └───────────┬─────────────┘
                                        │
                                        ▼
                            ┌─────────────────────────┐
                            │  Meta Graph API         │
                            │  (Instagram Messaging)  │
                            └───────────┬─────────────┘
                                        │
                      Webhook 推送      │      调用 API 发回复
                      (实时)            ▼             ▲
                            ┌─────────────────────────┴───┐
                            │      后端 (FastAPI)          │
                            │                             │
                            │  1. 接收 Webhook 消息        │
                            │  2. 关键词匹配               │
                            │  3. 无匹配 → 调用 GPT        │
                            │  4. 通过 Graph API 回复      │
                            └──────┬──────────────┬───────┘
                                   │              │
                    ┌──────────────┘              └──────────────┐
                    ▼                                            ▼
           ┌─────────────────┐                        ┌──────────────────┐
           │   PostgreSQL    │                        │   OpenAI API     │
           │  - 关键词规则    │                        │   (GPT 兜底)     │
           │  - 消息记录     │                        └──────────────────┘
           │  - 账号配置     │
           └─────────────────┘
                    ▲
                    │
           ┌─────────────────┐
           │  前端 (React)   │
           │  管理后台        │
           └─────────────────┘
```

### 技术选型

- **后端**: FastAPI (Python 3.11+)
- **前端**: React + Ant Design
- **数据库**: PostgreSQL
- **异步队列**: Celery + Redis
- **AI**: OpenAI GPT-3.5/4

## 数据库设计

### 关键词规则表 (keywords)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| keyword | VARCHAR | 关键词 |
| match_type | ENUM | 匹配方式：exact/contains/regex |
| reply_content | TEXT | 回复内容 |
| priority | INT | 优先级，数字越大越先匹配 |
| is_active | BOOLEAN | 是否启用 |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

### 消息记录表 (messages)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| ig_user_id | VARCHAR | Instagram 用户 ID |
| ig_username | VARCHAR | 用户名 |
| direction | ENUM | in 收到 / out 发出 |
| content | TEXT | 消息内容 |
| reply_source | ENUM | keyword / gpt / manual |
| keyword_id | UUID | 关联的关键词规则 (可空) |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

### 系统配置表 (settings)

| 字段 | 类型 | 说明 |
|------|------|------|
| key | VARCHAR | 配置键 |
| value | TEXT | 配置值 (加密存储敏感信息) |
| updated_at | TIMESTAMP | 更新时间 |

## 后端 API 设计

### 路由结构

```
/api
├── /webhook
│   └── POST /instagram      # Meta Webhook 回调入口
│
├── /keywords                 # 关键词管理
│   ├── GET    /             # 获取所有关键词规则
│   ├── POST   /             # 新增关键词规则
│   ├── PUT    /{id}         # 修改关键词规则
│   └── DELETE /{id}         # 删除关键词规则
│
├── /messages                 # 消息记录
│   ├── GET    /             # 获取消息列表（分页、筛选）
│   └── GET    /conversations # 按用户聚合的对话列表
│
└── /settings                 # 系统配置
    ├── GET    /             # 获取所有配置
    └── PUT    /             # 更新配置
```

### Webhook 处理流程

```python
# POST /api/webhook/instagram

1. 验证请求签名（Meta 要求）
2. 解析消息内容
3. 查询关键词表，按优先级匹配
   - 匹配到 → 取对应 reply_content
   - 没匹配 → 调用 OpenAI 生成回复
4. 调用 Graph API 发送回复
5. 存入 messages 表
6. 返回 200（Meta 要求 5 秒内响应）
```

## 前端后台设计

### 页面结构

```
/admin
├── /login                    # 登录页
├── /dashboard                # 仪表盘（今日消息、命中率、GPT调用）
├── /keywords                 # 关键词管理
├── /messages                 # 消息记录（对话列表 + 聊天详情）
└── /settings                 # 系统设置
```

### MVP 优先级

1. 关键词管理（核心功能）
2. 消息记录查看
3. 系统设置页
4. Dashboard 仪表盘（后期）

### UI 规范

- 组件库：Ant Design
- 风格：简洁实用
- 响应式支持

## 部署架构

```
┌─────────────────────────────────────────────────┐
│              云服务器 / PaaS                     │
│                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │   Nginx     │  │   FastAPI   │  │ Celery  │ │
│  │   反向代理   │─▶│   后端      │─▶│ 异步队列 │ │
│  │   HTTPS     │  │             │  │ (GPT)   │ │
│  └─────────────┘  └─────────────┘  └─────────┘ │
│                          │                      │
│                   ┌──────┴──────┐               │
│                   │ PostgreSQL  │               │
│                   │ + Redis     │               │
│                   └─────────────┘               │
│                                                 │
│  ┌─────────────────────────────────────────┐   │
│  │   前端静态文件 (React build)             │   │
│  └─────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

### 部署选项

- **Railway / Render** - 简单快速，自带 HTTPS，适合 MVP
- **AWS / 阿里云** - 更灵活，适合后期扩展

## 安全措施

1. **Webhook 签名验证** - 防止伪造请求
2. **API Key 加密存储** - 敏感信息不明文存储
3. **后台登录鉴权** - JWT Token
4. **HTTPS 强制** - 所有通信加密

## 异步处理

- 使用 Celery + Redis 处理 GPT 调用
- Webhook 收到消息立即返回 200
- 后台异步处理回复，避免超时

## 未来扩展

- 接入公司知识库（RAG）
- 多 Instagram 账号支持
- 更多回复渠道（评论、Story）
- 数据分析与报表