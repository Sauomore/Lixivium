
---
## 📁 项目结构

```
lixivium/
├── frontend/                    # React 前端
│   ├── src/
│   │   ├── components/          # UI 组件
│   │   │   ├── Canvas/          # 拖拽画布（React Flow）
│   │   │   ├── Sidebar/         # 左侧组件栏
│   │   │   ├── CodeEditor/      # 代码预览（Monaco Editor）
│   │   │   ├── DataTable/       # 数据预览表格
│   │   │   └── History/         # 操作历史面板
│   │   ├── stores/              # 状态管理
│   │   │   ├── workflowStore.ts # 画布操作流
│   │   │   └── dataStore.ts     # 数据状态
│   │   ├── types/               # TypeScript 类型
│   │   └── App.tsx
│   ├── package.json
│   └── electron/                # 桌面版（Electron）
│
├── backend/                     # FastAPI 后端
│   ├── api/                     # 路由
│   │   ├── routes/
│   │   └── websocket/           # 实时数据预览用
│   ├── engine/                  # ⭐ 核心引擎
│   │   ├── ir/                  # 中间表示层
│   │   │   ├── nodes/           # 清洗节点类型定义
│   │   │   └── graph.py         # 操作图
│   │   ├── codegen/             # 代码生成器
│   │   │   ├── pandas_gen.py    # → Pandas
│   │   │   ├── sql_gen.py       # → SQL
│   │   │   └── pyspark_gen.py   # → PySpark
│   │   └── executor/            # 执行引擎（实时预览）
│   ├── services/
│   ├── models/
│   └── main.py
│
├── shared/                      # 前后端共享的类型定义
│   └── types/
│       ├── nodes.ts             # 清洗组件类型
│       └── workflow.ts          # 画布工作流格式
│
├── scripts/                     # 项目工具脚本
├── tests/
├── docker-compose.yml
└── README.md
```

---

## 🛠️ 技术栈

| 层 | 技术选型 | 理由 |
|----|---------|------|
| **前端框架** | React + TypeScript | 生态最成熟 |
| **画布** | **React Flow** | 拖拽节点、连线，完美适配 |
| **代码编辑器** | **Monaco Editor** | VS Code 内核，语法高亮自带 |
| **状态管理** | **Zustand** | 轻量、简单，比 Redux 省事 |
| **UI 组件** | **Ant Design** | 表格、表单、弹窗开箱即用 |
| **数据预览表格** | **AG Grid**  | 百万级数据流畅滚动 |
| **桌面封装** | **Electron**（Phase 2） | MVP 先走 Web |
| **后端框架** | **FastAPI** | 异步、自动生成 API 文档 |
| **数据引擎** | **DuckDB** | 百万行预览内存友好 |
| **代码生成** | **Jinja2 模板** | 生成 Pandas/SQL 脚本清晰可控 |
| **数据库** | SQLite（MVP） | 存储用户的工作流配置 |
| **打包** | Docker | 一键部署 |

---


## ⚠️ 核心难度提醒

最难的模块是 **engine/ir/** 和 **codegen/**，建议先画清楚：

```
用户拖拽 "删除空值" 节点
    ↓
IR 层生成：
  CleanNode
    ↓
Pandas 生成器输出：
  df.dropna()
    ↓
前端显示代码
```