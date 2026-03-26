# -*- coding: utf-8 -*-
"""
AI 日报生成器 - 主入口
"""

import asyncio
import argparse
import logging
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from fetcher import RSSFetcher
from analyzer import AIAnalyzer
from generator import HTMLGenerator
from sender import OutputManager
from utils import (
    load_processed_cache,
    save_processed_cache,
    clean_old_cache,
    deduplicate_articles,
    is_article_processed,
    mark_article_processed,
    generate_article_id
)


def setup_logging(config: Dict[str, Any]) -> None:
    """设置日志"""
    log_config = config.get('logging', {})
    log_file = log_config.get('file', 'logs/daily.log')
    log_level = log_config.get('level', 'INFO')
    
    # 创建日志目录
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 配置日志
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )


def load_config(config_path: str = 'config.yaml') -> Dict[str, Any]:
    """加载配置文件"""
    config_file = Path(config_path)
    
    if not config_file.exists():
        raise FileNotFoundError(
            f"配置文件不存在: {config_path}\n"
            f"请复制 config.yaml.example 为 config.yaml 并填入配置"
        )
    
    with open(config_file, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


async def run_daily_generator(
    config: Dict[str, Any],
    dry_run: bool = False
) -> None:
    """
    运行日报生成流程
    
    Args:
        config: 配置字典
        dry_run: 是否为测试模式（不发送邮件）
    """
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 50)
    logger.info("AI 日报生成器启动")
    logger.info(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 50)
    
    # 1. 加载缓存
    cache_config = config.get('cache', {})
    cache_file = cache_config.get('processed_file', 'processed.json')
    retention_days = cache_config.get('retention_days', 30)
    
    cache = load_processed_cache(cache_file)
    cache = clean_old_cache(cache, retention_days)
    logger.info(f"已加载缓存: {len(cache)} 条记录")
    
    # 2. 抓取RSS
    logger.info("\n[步骤1] 抓取RSS源...")
    fetch_config = config.get('fetch', {})
    max_articles_per_feed = fetch_config.get('max_articles_per_feed', 0)
    fetcher = RSSFetcher(timeout=30, max_concurrent=6, max_articles_per_feed=max_articles_per_feed)

    feeds = config.get('rss_feeds', [])
    
    all_articles = await fetcher.fetch_all_feeds(feeds)
    
    if not all_articles:
        logger.error("未抓取到任何文章，程序退出")
        return
    
    logger.info(f"抓取完成: {len(all_articles)} 篇文章")
    
    # 3. 去重
    logger.info("\n[步骤2] 去重处理...")
    dedup_config = config.get('dedup', {})
    similarity_threshold = dedup_config.get('similarity_threshold', 85)
    
    unique_articles = deduplicate_articles(all_articles, similarity_threshold)
    logger.info(f"去重后: {len(unique_articles)} 篇文章")
    
    # 4. 过滤已处理文章
    logger.info("\n[步骤3] 过滤已处理文章...")
    new_articles = [
        a for a in unique_articles
        if not is_article_processed(a['id'], cache)
    ]
    logger.info(f"待处理: {len(new_articles)} 篇新文章")
    
    if not new_articles:
        logger.warning("没有新文章需要处理")
        return
    
    # 5. AI分析
    logger.info("\n[步骤4] AI分析...")
    analyzer = AIAnalyzer(config)
    
    analyzed_articles = await analyzer.analyze_articles(new_articles)
    
    # 6. 筛选排序
    logger.info("\n[步骤5] 筛选排序...")
    top_articles = analyzer.filter_and_sort(analyzed_articles)
    
    if not top_articles:
        logger.warning("没有文章通过筛选")
        return
    
    logger.info(f"筛选后: {len(top_articles)} 篇文章")
    
    # 7. 生成HTML
    logger.info("\n[步骤6] 生成HTML...")
    generator = HTMLGenerator()
    
    stats = {
        'total_fetched': len(all_articles),
        'after_filter': len(top_articles)
    }
    
    html_content = generator.generate_daily_email(top_articles, stats)
    
    # 8. 输出
    logger.info("\n[步骤7] 输出...")
    output_config = config.get('output', {})
    
    # 如果是测试模式，强制使用本地保存
    if dry_run:
        output_config = {
            'mode': 'local',
            'local': {
                'output_dir': './output',
                'filename': 'daily_{date}.html'
            }
        }
    
    output_manager = OutputManager(output_config)
    success = output_manager.output(html_content)
    
    # 9. 更新缓存
    if success:
        logger.info("\n[步骤8] 更新缓存...")
        for article in analyzed_articles:
            mark_article_processed(
                article['id'],
                cache,
                article['title'],
                article['link']
            )
        
        save_processed_cache(cache_file, cache)
        logger.info(f"缓存已更新: {len(cache)} 条记录")
    
    logger.info("\n" + "=" * 50)
    logger.info("日报生成完成")
    logger.info("=" * 50)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='AI 日报生成器')
    parser.add_argument(
        '--config', '-c',
        default='config.yaml',
        help='配置文件路径'
    )
    parser.add_argument(
        '--dry-run', '-d',
        action='store_true',
        help='测试模式（只生成本地HTML，不发送邮件）'
    )
    
    args = parser.parse_args()
    
    try:
        # 加载配置
        config = load_config(args.config)
        
        # 设置日志
        setup_logging(config)
        
        # 运行
        asyncio.run(run_daily_generator(config, dry_run=args.dry_run))
        
    except FileNotFoundError as e:
        print(f"\n❌ 错误: {e}\n")
        return 1
    
    except Exception as e:
        logging.error(f"运行出错: {e}", exc_info=True)
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
