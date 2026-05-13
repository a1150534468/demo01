# 销售数据统计系统

前后端分离的销售数据可视化系统。

## 项目结构

```
sales-stat/
├── backend/              # Spring Boot 后端
│   ├── pom.xml
│   ├── sql/              # 数据库脚本
│   │   ├── 01_schema.sql
│   │   ├── 02_test_data.sql
│   │   ├── 03_large_data_gen.py
│   │   ├── 04_rebuild_monthly_stat.py
│   │   └── 05_add_covering_indexes.sql
│   └── src/              # Java 源码
│
├── frontend/             # Vue 3 前端
│   ├── src/
│   ├── vite.config.js
│   └── package.json
│
└── docs/                 # 文档
    └── plans/
```

## 快速启动

### 后端

```bash
cd backend
mvn spring-boot:run
# 或打包运行
mvn package -DskipTests
java -jar target/sales-stat-1.0.0.jar
```

### 前端

```bash
cd frontend
npm install
npm run dev
```

## 技术栈

- **后端**: Spring Boot 3.2 + MyBatis 3.0 + MySQL 8
- **前端**: Vue 3 + Element Plus + ECharts
- **数据库**: MySQL 8（千万级测试数据）
