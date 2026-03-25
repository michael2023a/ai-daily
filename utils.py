# -*- coding: utf-8 -*-
"""
工具函数模块
包含：去重、缓存、编码检测、相似度计算等
"""

import json
import hashlib
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import chardet
from fuzzywuzzy import fuzz


def detect_encoding(content: bytes) -> str:
    """自动检测字节内容的编码"""
    result = chardet.detect(content)
    encoding = result.get('encoding', 'utf-8')
    
    # 常见编码映射
    encoding_map = {
        'GB2312': 'GB18030',
        'GB18030': 'GB18030',
        'gb2312': 'GB18030',
        'gb18030': 'GB18030',
    }
    
    return encoding_map.get(encoding, encoding)


def generate_article_id(title: str, link: str) -> str:
    """生成文章唯一ID（用于缓存）"""
    content = f"{title}|{link}"
    return hashlib.md5(content.encode('utf-8')).hexdigest()


def calculate_similarity(title1: str, title2: str) -> int:
    """计算两个标题的相似度（0-100）"""
    # 使用多种算法综合评估
    ratio = fuzz.ratio(title1, title2)
    partial = fuzz.partial_ratio(title1, title2)
    token_sort = fuzz.token_sort_ratio(title1, title2)
    
    # 取最大值
    return max(ratio, partial, token_sort)


def load_processed_cache(cache_file: str) -> Dict[str, Any]:
    """加载已处理文章缓存"""
    cache_path = Path(cache_file)
    
    if not cache_path.exists():
        return {}
    
    try:
        with open(cache_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def save_processed_cache(cache_file: str, cache: Dict[str, Any]) -> None:
    """保存已处理文章缓存"""
    cache_path = Path(cache_file)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(cache_path, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def clean_old_cache(cache: Dict[str, Any], retention_days: int) -> Dict[str, Any]:
    """清理过期的缓存记录"""
    cutoff_date = datetime.now() - timedelta(days=retention_days)
    
    cleaned = {}
    for article_id, data in cache.items():
        try:
            processed_date = datetime.fromisoformat(data.get('processed_at', ''))
            if processed_date > cutoff_date:
                cleaned[article_id] = data
        except Exception:
            # 保留无法解析日期的记录
            cleaned[article_id] = data
    
    return cleaned


def deduplicate_articles(
    articles: List[Dict[str, Any]],
    similarity_threshold: int = 85
) -> List[Dict[str, Any]]:
    """
    去重文章列表
    同一新闻可能在多个源出现，保留最早发布的
    """
    if not articles:
        return []
    
    # 按发布时间排序（早的优先）
    sorted_articles = sorted(
        articles,
        key=lambda x: x.get('published', datetime.now())
    )
    
    unique = []
    
    for article in sorted_articles:
        title = article.get('title', '')
        is_duplicate = False
        
        # 与已选中的文章比较
        for existing in unique:
            existing_title = existing.get('title', '')
            similarity = calculate_similarity(title, existing_title)
            
            if similarity >= similarity_threshold:
                is_duplicate = True
                break
        
        if not is_duplicate:
            unique.append(article)
    
    return unique


def is_article_processed(
    article_id: str,
    cache: Dict[str, Any]
) -> bool:
    """检查文章是否已处理"""
    return article_id in cache


def mark_article_processed(
    article_id: str,
    cache: Dict[str, Any],
    title: str,
    link: str
) -> None:
    """标记文章为已处理"""
    cache[article_id] = {
        'title': title,
        'link': link,
        'processed_at': datetime.now().isoformat()
    }


def format_date(dt: datetime, format_str: str = "%Y-%m-%d %H:%M") -> str:
    """格式化日期"""
    if dt is None:
        return "未知时间"
    return dt.strftime(format_str)


def truncate_text(text: str, max_length: int = 100) -> str:
    """截断文本到指定长度"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."


def clean_html(html_text: str) -> str:
    """清理HTML标签"""
    import re
    clean = re.compile('<.*?>')
    return re.sub(clean, '', html_text)


def get_time_ago(dt: datetime) -> str:
    """获取相对时间描述"""
    if dt is None:
        return "未知"
    
    now = datetime.now()
    diff = now - dt
    
    if diff.days > 0:
        return f"{diff.days}天前"
    elif diff.seconds >= 3600:
        hours = diff.seconds // 3600
        return f"{hours}小时前"
    elif diff.seconds >= 60:
        minutes = diff.seconds // 60
        return f"{minutes}分钟前"
    else:
        return "刚刚"
