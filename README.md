# AI 日报生成器

自动抓取 AI 新闻源，使用 AI 分析筛选，生成精美的 HTML 日报。

## 功能特性

- ✅ **6 个 RSS 源**：TechCrunch、Hacker News、布沙伊洞穴等
- ✅ **异步并发抓取**：高效获取所有新闻源
- ✅ **AI 智能筛选**：Kimi/Gemini 双后端，多维度打分
- ✅ **智能去重**：基于标题相似度，保留最早发布
- ✅ **中文优化**：自动编码检测，中文源加分
- ✅ **缓存机制**：避免重复分析，节省 API 费用
- ✅ **美观 HTML**：深色主题，响应式布局，移动端友好
- ✅ **双输出模式**：邮件发送或本地保存

## 快速开始

### 1. 安装依赖

```bash
cd ai_daily
pip install -r requirements.txt
```

### 2. 配置文件

复制配置模板：

```bash
cp config.yaml.example config.yaml
```

编辑 `config.yaml`，填入必要信息：

```yaml
# 选择 AI 后端（kimi 或 gemini）
ai_backend: kimi

# Kimi API 配置
kimi:
  api_key: "your_kimi_api_key"  # 替换为你的 API Key
  base_url: "https://api.moonshot.cn/v1"
  model: "moonshot-v1-8k"

# 或者使用 Gemini
gemini:
  api_key: "your_gemini_api_key"
  model: "gemini-pro"

# 输出模式（email 或 local）
output:
  mode: local  # 测试时使用 local
```

### 3. 运行测试

```bash
# 测试模式（不发送邮件，只生成本地 HTML）
python main.py --dry-run

# 或
python main.py -d
```

生成的 HTML 文件在 `output/daily_{date}.html`，用浏览器打开即可预览。

### 4. 正式运行

配置好邮件设置后：

```bash
# 使用邮件模式
python main.py
```

## 配置说明

### AI 后端配置

**Kimi（推荐，国内访问稳定）：**

```yaml
ai_backend: kimi
kimi:
  api_key: "sk-xxx"
  base_url: "https://api.moonshot.cn/v1"
  model: "moonshot-v1-8k"
```

获取 API Key：https://platform.moonshot.cn

**Gemini：**

```yaml
ai_backend: gemini
gemini:
  api_key: "xxx"
  model: "gemini-pro"
```

获取 API Key：https://makersuite.google.com/app/apikey

### 评分配置

```yaml
scoring:
  # 最低分数阈值（低于此分数不进入日报）
  min_score: 5
  
  # 时效性加分（24小时内发布）
  timeliness_bonus: 2
  
  # 中文源加分
  chinese_source_bonus: 1

content:
  # 日报条目数量
  top_n: 15
  
  # 摘要字数
  summary_length: 50
```

### 邮件配置

```yaml
output:
  mode: email
  email:
    smtp_server: "smtp.gmail.com"
    smtp_port: 587
    smtp_username: "your_email@gmail.com"
    smtp_password: "your_app_password"  # Gmail 需要应用专用密码
    from_addr: "your_email@gmail.com"
    to_addrs:
      - "recipient@example.com"
```

**Gmail 应用专用密码：**
1. Google 账户 → 安全性 → 两步验证
2. 搜索"应用专用密码" → 生成新密码
3. 使用生成的密码（不是 Gmail 登录密码）

## 项目结构

```
ai_daily/
├── config.yaml           # 配置文件
├── config.yaml.example   # 配置模板
├── main.py               # 主入口
├── fetcher.py            # RSS 抓取
├── analyzer.py           # AI 分析
├── generator.py          # HTML 生成
├── sender.py             # 邮件发送
├── utils.py              # 工具函数
├── templates/
│   └── daily_email.html  # HTML 模板
├── logs/
│   └── daily.log         # 运行日志
├── output/               # 输出目录
├── processed.json        # 已处理文章缓存
├── requirements.txt      # 依赖列表
└── README.md             # 本文档
```

## 定时运行

### 使用 cron（Linux/macOS）

```bash
# 编辑 crontab
crontab -e

# 每天早上 8 点运行
0 8 * * * cd /path/to/ai_daily && python main.py >> logs/cron.log 2>&1
```

### 使用 Windows 任务计划

1. 打开"任务计划程序"
2. 创建基本任务
3. 设置触发器：每天早上 8:00
4. 操作：启动程序
   - 程序：`python`
   - 参数：`main.py`
   - 起始位置：`C:\path\to\ai_daily`

## 故障排查

### 1. 编码错误

中文 RSS 源可能出现编码问题，已内置自动检测。如仍有问题：

```python
# 在 utils.py 中手动指定编码
encoding_map = {
    'GB2312': 'GB18030',
    # 添加其他映射
}
```

### 2. API 调用失败

检查：
- API Key 是否正确
- 网络是否能访问对应服务
- 是否超出配额限制

### 3. 邮件发送失败

检查：
- SMTP 服务器地址和端口
- Gmail 用户需要使用应用专用密码
- 防火墙是否阻止 SMTP 端口

### 4. 查看日志

```bash
tail -f logs/daily.log
```

## 自定义扩展

### 添加新的 RSS 源

编辑 `config.yaml`：

```yaml
rss_feeds:
  - name: "新的AI新闻站"
    url: "https://example.com/feed.xml"
    language: "zh"  # 或 "en"
    need_full_content: false  # 是否需要抓取完整正文
```

### 修改 HTML 模板

编辑 `templates/daily_email.html`，使用 Jinja2 语法：

```html
{% for article in top_articles %}
  <h2>{{ article.title }}</h2>
  <p>{{ article.summary }}</p>
{% endfor %}
```

### 调整评分规则

在 `analyzer.py` 中修改 `_calculate_score` 方法。

## API 费用估算

- 每篇文章分析：~500 tokens
- 每天 50 篇新文章：~25,000 tokens
- Kimi 定价：¥12/百万 tokens → 每天约 ¥0.3
- Gemini 定价：免费额度足够

## 注意事项

1. **API Key 安全**：不要将 `config.yaml` 提交到公开仓库
2. **请求频率**：内置了延迟避免 API 限流
3. **缓存清理**：定期清理 `processed.json` 避免文件过大
4. **网络依赖**：需要稳定的网络访问 RSS 和 AI API

## License

MIT
