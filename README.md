# AeroNetB FastAPI 应用使用说明

本项目是一个基于 FastAPI + SQLAlchemy + SQLite 的简易管理后台，包含用户登录、基础数据模型及一个 Jinja2 模板仪表盘。

## 环境准备
- 操作系统：Windows
- Python：建议 3.10+（确保已安装并在 PATH 中）

可选：启用虚拟环境来隔离依赖。

## 安装依赖
在项目根目录运行：

```powershell
pip install -r requirements.txt
pip install pyinstaller
```

如果你使用虚拟环境，请先激活后再执行上面的命令。

## 运行开发服务器
安装完成后，启动本地开发服务器：

```powershell
python .\main.py
```

启动后访问：
- API 根路径: http://127.0.0.1:8000/
- Swagger 文档: http://127.0.0.1:8000/docs
- 仪表盘页面: http://127.0.0.1:8000/dashboard

首次启动会自动创建数据库文件 `app.db` 并注入一个管理员账号：
- 用户名：`admin`
- 密码：`admin123`

## 主要功能与接口
- 认证
  - POST `/auth/login` 使用表单字段 `username` 和 `password` 登录，返回 `access_token`
  - GET `/me` 使用 `Authorization: Bearer <token>` 获取当前用户信息
- 客户与订单等核心资源（部分）：
  - `POST /clients`（管理员权限）创建客户
  - `GET /clients` 列出客户
  - `GET /clients/{client_id}` 获取客户详情
  - `DELETE /clients/{client_id}`（管理员权限）删除客户
  - `POST /orders`（管理员权限）创建订单；`GET /orders` 列出订单；`GET/DELETE /orders/{order_id}`
  - 组件/员工角色/零件供应商关联：提供 `POST/GET/GET by id/DELETE` 一套接口

详细字段见 `main.py` 和 `models.py` 中的 Pydantic/SQLAlchemy 模型定义。

## 打包为单文件 EXE
本项目已提供 `build_exe.py` 脚本，封装了 PyInstaller 打包并处理静态资源：

```powershell
python .\build_exe.py
```

脚本会执行等价的命令：
- `pyinstaller --onefile --add-data "static;static" --add-data "templates;templates" --hidden-import=passlib.handlers.pbkdf2 main.py --clean`
- 然后将 `static/` 和 `templates/` 目录复制到 `dist/` 下，以确保运行时能够正确加载模板和静态文件。

完成后输出路径：
- 可执行文件：`dist\main.exe`
- 资源目录：`dist\static\`、`dist\templates\`

## 运行 EXE
双击或命令行启动：

```powershell
.\dist\main.exe
```

默认监听 `127.0.0.1:8000`，同开发模式。

## 常见问题
- 启动报错缺少依赖：请确认已执行 `pip install -r requirements.txt` 以及安装了 `pyinstaller`。
- 模板/静态文件加载异常：确保 `dist\static\` 和 `dist\templates\` 已被复制（`build_exe.py` 会自动处理）。
- 登录失败：使用默认管理员账号（`admin`/`admin123`），或者检查 SQLite 文件 `app.db` 是否有写入权限。

## 项目结构
```
AeroNetB Aerospace公司数据库设计文档.md
app.db
build_exe.py
db_clients.py
main.py
models.py
requirements.txt
test_main.http
static/
  styles.css
templates/
  index.html
```

## 许可
此示例代码仅用于演示用途。
