# AutoEmail - 自动化邮件管理程序

一个基于Python的智能邮件管理系统，支持自动接收、分类、AI分析和智能回复。

## 功能特性

### 1. 邮件管理
- 自动接收和分类邮件
- 结构化邮件数据库存储
- 支持按时间、发件人、主题等多维度检索

### 2. AI智能处理
- 集成OpenAI API进行邮件分析
- 自动提取关键信息和识别邮件意图
- 智能生成类人化回复

### 3. 人物画像系统
- 可配置的个人形象和回复风格
- 支持自定义人物特征和语言风格
- 自动根据时间段调整问候语

### 4. 多语言支持
- 支持中文、英文、日文、韩文等多语言
- 可自定义翻译和回复语言

### 5. 时间管理
- 工作时间智能控制
- 休息时间自动排除
- 回复频率限制

### 6. 汇报系统
- 支持日报、周报、月报生成
- 邮件统计和分析报告
- 支持文本和HTML格式导出

### 7. 日志与监控
- 详细的操作日志记录
- AI交互记录
- 错误追踪和排查

## 安装

### 1. 克隆仓库

```bash
git clone https://github.com/JustinZheng161/autoemail.git
cd autoemail
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置设置

复制示例配置文件并修改：

```bash
cp config/settings.example.json config/settings.json
```

编辑 `config/settings.json`，填入以下信息：

- **邮箱配置**：IMAP/SMTP服务器地址、用户名、密码
- **AI配置**：OpenAI API密钥
- **人物画像**：你的姓名、职位、公司等信息

## 使用方法

### 测试连接

```bash
python run.py --test
```

### 交互模式

```bash
python run.py --mode interactive
```

### 自动处理模式

```bash
python run.py --mode auto
```

### 离线统计（不登录、不发送）

如果只需核对本地邮件数据库，请用独立的只读命令。它只依赖 Python 3.11+
标准库，不加载账户配置，不连接服务，也不会创建数据库或写入邮件。区间含
起始时间、不含结束时间；日期会按记录中的时区归一到 UTC：

```bash
python report_local.py snapshots/emails-export.db \
  --start 2026-12-01T00:00:00+08:00 --end 2027-01-01T00:00:00+08:00
```

先把已停止写入的库导出为单独的 SQLite 副本，并在**副本**上设
`PRAGMA journal_mode=DELETE;`。不要把运行中的库或 WAL 模式库的主文件
直接复制作为输入，未合并的记录可能仍在 WAL 中。查看工具不会修改副本或
创建日志文件；检测到日志文件、WAL 格式或读取期间副本变化时，不输出报告。

旧记录没有时区时默认按 UTC 解读；若确定该库使用北京时间写入旧记录，追加
`--naive-offset +08:00`。无效日期不计入任何时间段，报告会单列全库无效日期数量。
输出默认是 JSON。追加 `--format html > local-report.html` 可生成离线网页。
默认不包含发件人和主题；只在本地需要这些信息时加 `--include-details`。
如需保存带详情的报告，请限制文件访问权限。

本命令与原有联网流程分离。仓库旧的批量发送辅助方法未通过本次验证，也不需要
开启；下面的旧命令仍需单独核对，不属于离线统计功能。

### 原有报告命令

```bash
# 日报
python run.py --mode report --report-type daily

# 周报
python run.py --mode report --report-type weekly

# 月报
python run.py --mode report --report-type monthly
```

### 搜索邮件

```bash
python run.py --search "关键词"
```

## 配置说明

### 邮箱配置

```json
{
  "email": {
    "imap_server": "imap.example.com",
    "imap_port": 993,
    "smtp_server": "smtp.example.com",
    "smtp_port": 587,
    "username": "your_email@example.com",
    "password": "your_password",
    "use_ssl": true
  }
}
```

### AI配置

```json
{
  "ai": {
    "api_endpoint": "https://api.openai.com/v1/chat/completions",
    "api_key": "your_api_key",
    "model": "gpt-3.5-turbo"
  }
}
```

### 人物画像配置

```json
{
  "persona": {
    "name": "Your Name",
    "title": "Your Title",
    "company": "Your Company",
    "language_style": "professional_friendly",
    "tone": "warm",
    "reply_language": "auto"
  }
}
```

### 语言风格选项

| 选项 | 说明 |
|------|------|
| `professional_friendly` | 专业但友好 |
| `formal` | 正式严谨 |
| `casual` | 轻松随意 |
| `concise` | 简洁明了 |

### 语气选项

| 选项 | 说明 |
|------|------|
| `warm` | 温暖关心 |
| `neutral` | 中立客观 |
| `enthusiastic` | 热情积极 |
| `calm` | 沉稳冷静 |

### 回复语言选项

| 选项 | 说明 |
|------|------|
| `auto` | 自动检测对方语言 |
| `zh` | 固定使用中文 |
| `en` | 固定使用英文 |

## 项目结构

```
autoemail/
├── config/
│   ├── settings.example.json  # 示例配置（可上传）
│   └── settings.json          # 实际配置（已gitignore）
├── src/
│   ├── main.py                # 主程序
│   ├── email_manager/         # 邮件管理模块
│   │   ├── email_receiver.py
│   │   ├── email_sender.py
│   │   ├── email_classifier.py
│   │   └── email_manager.py
│   ├── ai_service/            # AI服务模块
│   │   ├── ai_client.py
│   │   ├── openai_client.py
│   │   └── ai_service.py
│   ├── reporting/             # 汇报系统
│   │   └── report_generator.py
│   └── utils/                 # 工具模块
│       ├── config_manager.py
│       ├── database.py
│       ├── logger.py
│       ├── time_manager.py
│       ├── persona_manager.py
│       ├── context_manager.py
│       └── i18n.py
├── tests/                     # 测试文件
├── run.py                     # 启动脚本
├── requirements.txt
└── README.md
```

## 常见问题

### Q: 如何获取OpenAI API密钥？

A: 访问 [OpenAI官网](https://platform.openai.com/) 注册账号并创建API密钥。

### Q: 如何配置企业邮箱？

A: 请联系你的IT部门获取IMAP/SMTP服务器地址和端口。常见配置：
- **Gmail**: `imap.gmail.com:993`, `smtp.gmail.com:587`
- **Outlook**: `outlook.office365.com:993`, `smtp.office365.com:587`
- **QQ邮箱**: `imap.qq.com:993`, `smtp.qq.com:587`

### Q: 如何自定义回复风格？

A: 编辑 `config/settings.json` 中的 `persona` 部分，修改 `language_style`、`tone` 等参数。

### Q: 如何添加自定义翻译？

A: 在 `config/settings.json` 中添加 `custom_translations`：

```json
{
  "custom_translations": {
    "zh_CN": {
      "custom_key": "自定义翻译内容"
    }
  }
}
```

## 贡献

欢迎提交Issue和Pull Request！

## 许可证

MIT License
