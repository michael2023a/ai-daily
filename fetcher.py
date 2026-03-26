# -*- coding: utf-8 -*-
"""
RSS 抓取模块
异步并发抓取RSS，处理编码，提取正文
"""

import asyncio
import aiohttp
import feedparser
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging
import trafilatura

from utils import detect_encoding, generate_article_id

logger = logging.getLogger(__name__)


class RSSFetcher:
    """RSS异步抓取器"""
    
    def __init__(self, timeout: int = 30, max_concurrent: int = 6, max_articles_per_feed: int = 0):
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.max_articles_per_feed = max_articles_per_feed  # 0 表示不限制
    
    async def fetch_url(self, url: str) -> Optional[bytes]:
        """异步获取URL内容"""
        async with self.semaphore:
            try:
                async with aiohttp.ClientSession(timeout=self.timeout) as session:
                    async with session.get(url) as response:
                        if response.status == 200:
                            return await response.read()
                        else:
                            logger.error(f"HTTP {response.status}: {url}")
                            return None
            except Exception as e:
                logger.error(f"请求失败 {url}: {e}")
                return None
    
    async def fetch_full_content(self, url: str) -> Optional[str]:
        """
        抓取网页完整正文（用于Hacker News等只有标题的RSS）
        使用 trafilatura 提取正文
        """
        try:
            content = await self.fetch_url(url)
            if content is None:
                return None
            
            # 检测编码
            encoding = detect_encoding(content)
            
            # 解码
            try:
                html = content.decode(encoding, errors='ignore')
            except Exception:
                html = content.decode('utf-8', errors='ignore')
            
            # 提取正文
            text = trafilatura.extract(
                html,
                include_comments=False,
                include_formatting=False,
                favor_precision=True
            )
            
            return text if text else None
            
        except Exception as e:
            logger.error(f"提取正文失败 {url}: {e}")
            return None
    
    def parse_rss_feed(self, content: bytes, feed_url: str) -> List[Dict[str, Any]]:
        """解析RSS内容"""
        try:
            # 检测编码
            encoding = detect_encoding(content)
            
            # 解码
            try:
                text = content.decode(encoding, errors='ignore')
            except Exception:
                text = content.decode('utf-8', errors='ignore')
            
            # 解析RSS
            feed = feedparser.parse(text)
            
            if feed.bozo:
                logger.warning(f"RSS解析警告 {feed_url}: {feed.bozo_exception}")
            
            articles = []
            
            for entry in feed.entries:
                try:
                    # 提取基本信息
                    title = entry.get('title', '')
                    link = entry.get('link', '')
                    
                    # 发布时间
                    published = None
                    if hasattr(entry, 'published_parsed') and entry.published_parsed:
                        published = datetime(*entry.published_parsed[:6])
                    elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                        published = datetime(*entry.updated_parsed[:6])
                    
                    # 摘要
                    summary = entry.get('summary', '') or entry.get('description', '')
                    
                    # 正文内容
                    content_text = entry.get('content', [{}])[0].get('value', '') if entry.get('content') else ''
                    
                    article = {
                        'title': title,
                        'link': link,
                        'published': published,
                        'summary': summary,
                        'content': content_text,
                        'id': generate_article_id(title, link),
                        'feed_url': feed_url
                    }
                    
                    articles.append(article)
                    
                except Exception as e:
                    logger.error(f"解析条目失败: {e}")
                    continue
            
            return articles
            
        except Exception as e:
            logger.error(f"解析RSS失败 {feed_url}: {e}")
            return []
    
    async def fetch_feed(
        self,
        feed_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """抓取单个RSS源"""
        name = feed_config.get('name', 'Unknown')
        url = feed_config.get('url')
        need_full_content = feed_config.get('need_full_content', False)
        language = feed_config.get('language', 'en')
        
        logger.info(f"开始抓取: {name} ({url})")
        
        # 抓取RSS
        content = await self.fetch_url(url)
        if content is None:
            logger.error(f"抓取失败: {name}")
            return []
        
        # 解析RSS
        articles = self.parse_rss_feed(content, url)
        
        # 标记来源信息
        for article in articles:
            article['source_name'] = name
            article['source_language'] = language
        
        # 如果需要抓取完整正文
        if need_full_content:
            logger.info(f"提取完整正文: {name} ({len(articles)} 篇)")
            
            for article in articles:
                link = article.get('link')
                if link:
                    full_content = await self.fetch_full_content(link)
                    if full_content:
                        article['content'] = full_content
                    # 避免请求过快
                    await asyncio.sleep(0.5)
        
        # 限制文章数量
        if self.max_articles_per_feed > 0 and len(articles) > self.max_articles_per_feed:
            articles = articles[:self.max_articles_per_feed]
            logger.info(f"限制文章数: {name} -> {len(articles)} 篇")
            
        logger.info(f"抓取完成: {name} ({len(articles)} 篇)")
        return articles
    
    async def fetch_all_feeds(
        self,
        feed_configs: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """并发抓取所有RSS源"""
        logger.info(f"开始并发抓取 {len(feed_configs)} 个RSS源")
        
        tasks = [self.fetch_feed(config) for config in feed_configs]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        all_articles = []
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"抓取出错: {result}")
            elif isinstance(result, list):
                all_articles.extend(result)
        
        logger.info(f"总计抓取 {len(all_articles)} 篇文章")
        return all_articles


async def test_fetcher():
    """测试抓取器"""
    fetcher = RSSFetcher()
    
    # 测试单个RSS
    articles = await fetcher.fetch_feed({
        'name': 'TechCrunch AI',
        'url': 'https://techcrunch.com/category/artificial-intelligence/feed/',
        'language': 'en'
    })
    
    print(f"抓取到 {len(articles)} 篇文章")
    for article in articles[:3]:
        print(f"- {article['title']}")


if __name__ == '__main__':
    asyncio.run(test_fetcher())
