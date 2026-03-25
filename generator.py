# -*- coding: utf-8 -*-
"""
HTML 生成模块
使用 Jinja2 模板生成美观的邮件HTML
"""

import logging
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from utils import format_date, get_time_ago

logger = logging.getLogger(__name__)


class HTMLGenerator:
    """HTML生成器"""
    
    def __init__(self, template_dir: str = 'templates'):
        template_path = Path(__file__).parent / template_dir
        self.env = Environment(
            loader=FileSystemLoader(str(template_path)),
            autoescape=True
        )
        
        # 注册自定义过滤器
        self.env.filters['format_date'] = format_date
        self.env.filters['time_ago'] = get_time_ago
    
    def generate_daily_email(
        self,
        articles: List[Dict[str, Any]],
        stats: Dict[str, Any]
    ) -> str:
        """
        生成日报HTML
        
        Args:
            articles: 文章列表（已排序）
            stats: 统计信息
                - total_fetched: 总抓取数
                - after_filter: 筛选后数量
                - date: 日期
        
        Returns:
            HTML字符串
        """
        template = self.env.get_template('daily_email.html')
        
        # 分离Top 3和其他
        top_articles = articles[:3]
        other_articles = articles[3:]
        
        html = template.render(
            top_articles=top_articles,
            other_articles=other_articles,
            stats=stats,
            date=datetime.now().strftime('%Y年%m月%d日')
        )
        
        logger.info(f"生成HTML: {len(articles)} 篇文章")
        
        return html
    
    def save_to_file(self, html: str, output_path: str) -> None:
        """保存HTML到文件"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        logger.info(f"HTML已保存: {output_path}")


def get_default_template() -> str:
    """获取默认HTML模板"""
    return '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI 日报 - {{ date }}</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background-color: #1a1a1a;
            color: #ffffff;
            line-height: 1.6;
        }
        
        .container {
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            padding: 40px 20px;
            background: linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%);
            border-bottom: 2px solid #3b82f6;
            margin-bottom: 40px;
        }
        
        .header h1 {
            font-size: 32px;
            font-weight: 700;
            color: #3b82f6;
            margin-bottom: 10px;
        }
        
        .header p {
            color: #888;
            font-size: 14px;
        }
        
        .section-title {
            font-size: 24px;
            font-weight: 600;
            color: #3b82f6;
            margin: 40px 0 20px;
            padding-left: 15px;
            border-left: 4px solid #3b82f6;
        }
        
        /* Top 3 大卡片样式 */
        .top-articles {
            display: grid;
            gap: 20px;
            margin-bottom: 40px;
        }
        
        .top-card {
            background: #2d2d2d;
            border-radius: 12px;
            padding: 25px;
            border: 1px solid #404040;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .top-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2);
        }
        
        .top-card .rank {
            display: inline-block;
            background: #3b82f6;
            color: #fff;
            font-weight: 700;
            font-size: 14px;
            padding: 4px 12px;
            border-radius: 20px;
            margin-bottom: 12px;
        }
        
        .top-card .title {
            font-size: 20px;
            font-weight: 600;
            color: #fff;
            margin-bottom: 12px;
            text-decoration: none;
            display: block;
        }
        
        .top-card .title:hover {
            color: #3b82f6;
        }
        
        .top-card .summary {
            color: #ccc;
            font-size: 15px;
            margin-bottom: 15px;
        }
        
        .top-card .meta {
            display: flex;
            gap: 15px;
            align-items: center;
            flex-wrap: wrap;
        }
        
        .top-card .tags {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }
        
        .tag {
            background: #404040;
            color: #aaa;
            font-size: 12px;
            padding: 4px 10px;
            border-radius: 4px;
        }
        
        .tag.highlight {
            background: #3b82f6;
            color: #fff;
        }
        
        .score {
            background: #10b981;
            color: #fff;
            font-weight: 600;
            font-size: 12px;
            padding: 4px 10px;
            border-radius: 4px;
        }
        
        .source {
            color: #888;
            font-size: 13px;
        }
        
        /* 列表样式 */
        .article-list {
            display: grid;
            gap: 15px;
        }
        
        .article-item {
            background: #252525;
            border-radius: 8px;
            padding: 20px;
            border-left: 3px solid #3b82f6;
            transition: background 0.2s;
        }
        
        .article-item:hover {
            background: #2a2a2a;
        }
        
        .article-item .title {
            font-size: 16px;
            font-weight: 600;
            color: #fff;
            text-decoration: none;
            display: block;
            margin-bottom: 8px;
        }
        
        .article-item .title:hover {
            color: #3b82f6;
        }
        
        .article-item .summary {
            color: #999;
            font-size: 14px;
            margin-bottom: 10px;
        }
        
        .article-item .meta {
            display: flex;
            gap: 10px;
            align-items: center;
            flex-wrap: wrap;
        }
        
        /* 统计信息 */
        .stats {
            background: #2d2d2d;
            border-radius: 12px;
            padding: 20px;
            margin-top: 40px;
            text-align: center;
        }
        
        .stats p {
            color: #888;
            font-size: 14px;
        }
        
        .footer {
            text-align: center;
            padding: 40px 20px;
            color: #666;
            font-size: 13px;
            margin-top: 40px;
        }
        
        /* 响应式 */
        @media (max-width: 600px) {
            .container {
                padding: 15px;
            }
            
            .header h1 {
                font-size: 24px;
            }
            
            .top-card {
                padding: 20px;
            }
            
            .top-card .title {
                font-size: 18px;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 AI 日报</h1>
            <p>{{ date }}</p>
        </div>
        
        {% if top_articles %}
        <div class="section-title">🔥 今日精选</div>
        <div class="top-articles">
            {% for article in top_articles %}
            <div class="top-card">
                <span class="rank">TOP {{ loop.index }}</span>
                <a href="{{ article.link }}" class="title">{{ article.title }}</a>
                <p class="summary">{{ article.summary }}</p>
                <div class="meta">
                    <div class="tags">
                        {% for tag in article.tags[:3] %}
                        <span class="tag {% if loop.first %}highlight{% endif %}">{{ tag }}</span>
                        {% endfor %}
                    </div>
                    <span class="score">{{ article.total_score }}分</span>
                    <span class="source">{{ article.source_name }} · {{ article.published|time_ago }}</span>
                </div>
            </div>
            {% endfor %}
        </div>
        {% endif %}
        
        {% if other_articles %}
        <div class="section-title">📰 更多资讯</div>
        <div class="article-list">
            {% for article in other_articles %}
            <div class="article-item">
                <a href="{{ article.link }}" class="title">{{ article.title }}</a>
                <p class="summary">{{ article.summary }}</p>
                <div class="meta">
                    <div class="tags">
                        {% for tag in article.tags[:2] %}
                        <span class="tag">{{ tag }}</span>
                        {% endfor %}
                    </div>
                    <span class="score">{{ article.total_score }}分</span>
                    <span class="source">{{ article.source_name }}</span>
                </div>
            </div>
            {% endfor %}
        </div>
        {% endif %}
        
        <div class="stats">
            <p>📊 今日抓取 {{ stats.total_fetched }} 条，筛选后 {{ stats.after_filter }} 条</p>
        </div>
        
        <div class="footer">
            <p>AI 日报生成器 · 数据来源：TechCrunch / Hacker News / 布沙伊洞穴 等</p>
        </div>
    </div>
</body>
</html>'''


if __name__ == '__main__':
    # 测试生成器
    generator = HTMLGenerator()
    
    articles = [
        {
            'title': 'OpenAI发布GPT-5，性能提升10倍',
            'link': 'https://example.com/1',
            'summary': 'OpenAI今天宣布发布新一代大模型GPT-5，在各项基准测试中性能提升显著。',
            'tags': ['大模型', 'OpenAI'],
            'total_score': 9.5,
            'source_name': 'TechCrunch',
            'published': datetime.now()
        },
        {
            'title': 'Google DeepMind推出新的AI系统',
            'link': 'https://example.com/2',
            'summary': 'Google DeepMind推出能够解决复杂数学问题的新AI系统。',
            'tags': ['研究', 'Google'],
            'total_score': 8.2,
            'source_name': 'Hacker News',
            'published': datetime.now()
        }
    ]
    
    stats = {
        'total_fetched': 50,
        'after_filter': 15
    }
    
    html = generator.generate_daily_email(articles, stats)
    print(html[:500])
