# 数据库初始化

- 数据库名：`db_fruit_recognition`（符合 db_ 前缀）
- 密码：123456（连接 MySQL 时使用）

执行方式（在 MySQL 客户端或命令行）：

```bash
mysql -u root -p123456 < sql/init_db.sql
```

或在 MySQL 中先创建库再执行：

```sql
SOURCE /path/to/fruit_recognition_cnnsys/sql/init_db.sql;
```

测试账号：
- 管理员：admin / 123456
- 普通用户：user1 / 123456
