# 水果识别系统 (Flask + CNN)

基于 Flask、MySQL8、Bootstrap5 和卷积神经网络的水果识别与销售管理系统。

## 功能概览

- **用户与权限**：管理员 / 普通用户，登录、注册、用户管理（仅管理员）
- **仪表盘**：水果种类饼图、产地柱状图、近7日销售折线图
- **词云图**：按类型/产地生成水果词云
- **水果管理**：水果类型与水果的增删改查，图片上传与预览
- **水果识别**：单张/批量上传、摄像头拍照，CNN 识别，结果录入与记录
- **统计分析**：销售分布、产地分布、省份统计、消费排名
- **水果商城**：商品展示、购物车、结算、订单列表与详情

## 环境与依赖

- Python 3.8+
- MySQL 8
- 见 `requirements.txt`

## 数据库

- 库名：`db_fruit_recognition`（符合 db_ 前缀）
- 连接密码：`123456`
- 初始化：执行 `sql/init_db.sql`（建表 + 测试数据）

```bash
mysql -u root -p123456 < sql/init_db.sql
```

测试账号：`admin` / `123456`（管理员），`user1` / `123456`（普通用户）。

## 运行

```bash
# 安装依赖
pip install -r requirements.txt

# 设置环境（可选）
set FLASK_ENV=development

# 启动
python app.py
```

访问 http://127.0.0.1:5000 ，未登录会跳转登录页；登录后可访问仪表盘、商城、识别、统计、词云等。

## 项目结构

- `app.py`：Flask 入口
- `config.py`：配置（MySQL 等）
- `templates/`：HTML5 页面（Bootstrap5）
- `static/uploads/`：上传图片
- `static/checkpoints/`：CNN 模型权重（可选，无则使用默认类别）
- `models/`：数据模型与 CNN 模型
- `routes/`：蓝本（auth, admin, fruit, recognition, stats, shop, wordcloud, dashboard）
- `utils/`：上传、装饰器等
- `sql/`：建表与测试数据

## 说明

- 所有涉及上传图片的页面均支持选择后预览与保存后展示。
- 摄像头识别需 HTTPS 或 localhost，并授权浏览器使用摄像头。
- CNN 模型可放置于 `static/checkpoints/fruit_cnn.pt`；无权重时系统使用数据库中的水果名称作为类别并返回合理默认结果。
