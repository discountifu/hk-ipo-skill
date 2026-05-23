# 🇭🇰 港股打新 Skill (HK IPO Alert)

自动查询正在招股的港股 IPO，整合富途 OpenAPI + 致富证券数据源，输出包含认购倍数、市盈率的打新提醒报告。

## ✨ 功能特性

- 🔍 **自动查询**：通过富途 OpenAPI 获取港股 IPO 列表
- 📊 **数据整合**：从致富证券抓取认购倍数、市盈率等补充数据
- 🔥 **热度排序**：按认购倍数降序排列，一眼看出热门新股
- ⏰ **截止提醒**：用 🔴🟡🟢 标识认购截止紧急程度
- 🤫 **静默退出**：无 IPO 时不输出，适合 cron 定时任务
- 🔄 **自动启停**：自动检测并启动 OpenD 服务

## 📁 项目结构

```
hk-ipo-skill/
├── README.md                          # 本文档
├── scripts/
│   ├── hk_ipo_alert.py               # 主脚本：港股打新提醒
│   └── get_ipo_list.py               # 工具脚本：IPO 列表查询
└── docs/
    └── chiefgroup_ipo_scraping.md    # 致富证券数据抓取技术文档
```

## 🚀 快速开始

### 前置条件

1. **Python 3.8+**
2. **富途账号**（[注册](https://www.futunn.com/)）
3. **FutuOpenD**（富途 OpenAPI 网关）
4. **futu-api** Python SDK

### 第一步：安装 FutuOpenD

FutuOpenD 是富途 OpenAPI 的网关服务，所有 API 请求都通过它转发。

#### 下载 FutuOpenD

| 平台 | 下载链接 |
|------|---------|
| Windows | https://www.futunn.com/download/fetch-lasted-link?name=opend-windows |
| macOS | https://www.futunn.com/download/fetch-lasted-link?name=opend-macos |
| Ubuntu | https://www.futunn.com/download/fetch-lasted-link?name=opend-ubuntu |
| CentOS | https://www.futunn.com/download/fetch-lasted-link?name=opend-centos |

#### 安装步骤

**Windows：**
1. 下载 7z 压缩包，解压后运行 `Futu_OpenD_x.x.xxxx.exe` 安装程序
2. 按向导完成安装

**macOS：**
```bash
# 下载
curl -L -o opend-macos.tar.gz "https://www.futunn.com/download/fetch-lasted-link?name=opend-macos"
# 解压
tar xzf opend-macos.tar.gz
# 挂载 DMG 并安装
hdiutil attach Futu_OpenD_*.dmg
cp -r /Volumes/Futu_OpenD_*/Futu_OpenD.app /Applications/
hdiutil detach /Volumes/Futu_OpenD_*
```

**Linux (Ubuntu/Debian)：**
```bash
# 下载
curl -L -o opend-ubuntu.tar.gz "https://www.futunn.com/download/fetch-lasted-link?name=opend-ubuntu"
# 解压
tar xzf opend-ubuntu.tar.gz
# 安装 deb 包
sudo dpkg -i futuopend_*.deb
# 安装依赖（如缺少）
sudo apt install -f
```

**Linux (CentOS/RHEL)：**
```bash
# 下载
curl -L -o opend-centos.tar.gz "https://www.futunn.com/download/fetch-lasted-link?name=opend-centos"
# 解压
tar xzf opend-centos.tar.gz
# 安装 rpm 包
sudo rpm -i futuopend_*.rpm
# 安装依赖
sudo yum install libXScrnSaver
```

**无头服务器 (Headless Linux)：**

如果没有图形界面，使用命令行版 FutuOpenD + XML 配置：

```bash
# 下载并解压
curl -L -o opend-linux.tar.gz "https://www.futunn.com/download/fetch-lasted-link?name=opend-ubuntu"
tar xzf opend-linux.tar.gz

# 创建配置文件
cat > FutuOpenD.xml << 'EOF'
<?xml version="1.0" encoding="utf-8"?>
<Config>
    <_id>1</_id>
    <login_account>你的账号</login_account>
    <login_pwd>你的密码</login_pwd>
    <login_pwd_md5></login_pwd_md5>
    <language>zh_CN</language>
    <enable_ipo>1</enable_ipo>
</Config>
EOF

# 设置 LD_LIBRARY_PATH 并启动
export LD_LIBRARY_PATH=.:$LD_LIBRARY_PATH
./FutuOpenD -cfg_file FutuOpenD.xml &
```

#### 登录配置

1. 启动 FutuOpenD（GUI 版双击图标，命令行版直接运行）
2. 输入富途账号密码登录
3. 首次登录需完成问卷评估与协议确认
4. 确认 API 端口默认为 `11111`

**默认配置：**

| 配置项 | 默认值 | 说明 |
|--------|-------|------|
| 监听地址 | `127.0.0.1` | 本机访问 |
| API 端口 | `11111` | API 协议端口 |

### 第二步：安装 Python SDK

```bash
pip install futu-api
```

**版本要求：** `futu-api >= 10.4.6408`

**Ubuntu 24.04+ 注意：**

由于 PEP 668 限制，需要使用以下方式安装：

```bash
# 方式一：使用 --break-system-packages
pip3 install --break-system-packages futu-api

# 方式二：使用虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate
pip install futu-api
```

### 第三步：验证连接

```python
from futu import *

quote_ctx = OpenQuoteContext(host='127.0.0.1', port=11111, ai_type=1)
ret, data = quote_ctx.get_global_state()
if ret == RET_OK:
    print('✅ OpenD 连接成功！')
    print(f"  服务器版本: {data['server_ver']}")
    print(f"  行情登录: {data['qot_logined']}")
    print(f"  交易登录: {data['trd_logined']}")
    print(f"  港股市场: {data['market_hk']}")
else:
    print('❌ 连接失败:', data)
quote_ctx.close()
```

### 第四步：运行打新提醒

```bash
python scripts/hk_ipo_alert.py
```

**输出示例：**

```
📊 **港股打新提醒** (05/23)

🔴 **STRATO** (HK.02723)
  招股价：10.00 HKD
  每手：500 股 | 入场费：5050.42 HKD
  🔥 认购倍数：**234.59x**
  📈 市盈率：-23.13
  上市：2026-05-28 | 截止：2026-05-24
  ⚠️ **明天截止认购！**

🟡 **NADO** (HK.01234)
  招股价：5.50 ~ 6.80 HKD
  每手：1000 股 | 入场费：6868.55 HKD
  🔥 认购倍数：**45.23x**
  上市：2026-05-30 | 截止：2026-05-26
  ⏳ 剩余 3 天

共 2 只新股正在招股
```

## ⚙️ 环境变量配置

| 变量名 | 默认值 | 说明 |
|--------|-------|------|
| `FUTU_OPEND_HOST` | `127.0.0.1` | OpenD 监听地址 |
| `FUTU_OPEND_PORT` | `11111` | OpenD API 端口 |
| `FUTU_LOGIN_ACCOUNT` | - | 富途登录账号 |
| `FUTU_LOGIN_PWD` | - | 富途登录密码 |
| `FUTU_SECURITY_FIRM` | - | 券商标识（如 `FUTUSECURITIES`） |

示例：
```bash
export FUTU_OPEND_HOST=192.168.1.100
export FUTU_OPEND_PORT=11111
python scripts/hk_ipo_alert.py
```

## 🕐 定时任务配置

### 使用 cron（Linux/macOS）

```bash
# 每天早上 9:30（北京时间）运行
30 1 * * * cd /path/to/hk-ipo-skill && python3 scripts/hk_ipo_alert.py >> /var/log/hk_ipo.log 2>&1
```

### 使用 systemd timer（Linux）

创建 service 文件 `/etc/systemd/system/hk-ipo-alert.service`：
```ini
[Unit]
Description=HK IPO Alert

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /path/to/hk-ipo-skill/scripts/hk_ipo_alert.py
```

创建 timer 文件 `/etc/systemd/system/hk-ipo-alert.timer`：
```ini
[Unit]
Description=Run HK IPO Alert daily

[Timer]
OnCalendar=*-*-* 09:30:00
Persistent=true

[Install]
WantedBy=timers.target
```

启用：
```bash
sudo systemctl enable --now hk-ipo-alert.timer
```

## 📡 数据源说明

### 富途 OpenAPI

- **接口**：`get_ipo_list(Market.HK)`
- **提供数据**：股票代码、名称、招股价区间、每手股数、入场费、招股/上市日期
- **限制**：每 30 秒最多 60 次请求
- **文档**：https://openapi.futunn.com/futu-api-doc/

### 致富证券 (chiefgroup.com.hk)

- **列表页**：`https://www.chiefgroup.com.hk/cn/securities/hk-ipo/dp`
- **详情页**：`https://www.chiefgroup.com.hk/cn/securities/hk-ipo-detail/dp?symbol={code}`
- **提供数据**：认购倍数、市盈率、一手中籤率、申请人数
- **特点**：服务端渲染 HTML，无需浏览器，`urllib` 直接抓取

### 代码格式转换

富途 API 使用 `HK.02723` 格式，致富证券使用纯数字 `2723`。匹配逻辑：

```python
code_num = re.sub(r'^HK\.', '', futu_code).lstrip("0") or "0"
# "HK.02723" → "2723"
# "HK.00901" → "901"
```

## 🔧 常见问题

### OpenD 连接失败

```
❌ OpenD 服务无法启动，请手动检查
```

**解决方案：**
1. 确认 FutuOpenD 已启动并登录成功
2. 检查端口是否被占用：`lsof -i :11111`
3. 检查防火墙设置
4. 无头服务器确认 `LD_LIBRARY_PATH` 已设置

### 无 IPO 数据

脚本静默退出无输出，说明当前没有正在招股的港股 IPO。这是正常行为。

### 认购倍数获取失败

致富证券网站可能临时不可用，脚本会降级运行（不显示认购倍数，其他数据正常）。

### futu-api 版本过低

```
ImportError: cannot import name 'OpenQuoteContext'
```

升级 SDK：
```bash
pip install --upgrade futu-api
```

### Ubuntu 24.04 pip 安装报错

```
error: externally-managed-environment
```

使用虚拟环境或添加 `--break-system-packages` 参数。

## 📖 相关文档

- [富途 OpenAPI 官方文档](https://openapi.futunn.com/futu-api-doc/)
- [FutuOpenD 安装指南](https://openapi.futunn.com/futu-api-doc/opend/opend.html)
- [致富证券 IPO 页面](https://www.chiefgroup.com.hk/cn/securities/hk-ipo/dp)
- [致富证券数据抓取技术文档](docs/chiefgroup_ipo_scraping.md)

## 📄 License

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
