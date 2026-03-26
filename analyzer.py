# -*- coding: utf-8 -*-
"""
AI 分析模块
支持 Kimi 和 Gemini 双后端
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path

from openai import AsyncOpenAI
from google import genai

logger = logging.getLogger(__name__)


class AIAnalyzer:
    """AI分析器，支持Kimi和Gemini"""
    
    def __init__(self, config: Dict[str, Any]):
        self.backend = config.get('ai_backend', 'kimi')
        self.scoring_config = config.get('scoring', {})
        self.content_config = config.get('content', {})
        
        # 初始化后端
        if self.backend == 'kimi':
            kimi_config = config.get('kimi', {})
            self.client = AsyncOpenAI(
                api_key=kimi_config.get('api_key'),
                base_url=kimi_config.get('base_url')
            )
            self.model = kimi_config.get('model', 'kimi-k2.5')
            
        elif self.backend == 'gemini':
            gemini_config = config.get('gemini', {})
            self.gemini_client = genai.Client(api_key=gemini_config.get('api_key'))
            self.model = gemini_config.get('model', 'gemini-3-flash-preview')
        
        logger.info(f"AI后端初始化: {self.backend}")
    
    async def analyze_article(self, article: Dict[str, Any]) -> Dict[str, Any]:
        """
        分析单篇文章
        返回：分数、标签、摘要
        """
        title = article.get('title', '')
        summary = article.get('summary', '')
        content = article.get('content', '')
        source_lang = article.get('source_language', 'en')
        published = article.get('published')
        
        # 构建分析文本
        analysis_text = f"标题: {title}\n\n"
        if summary:
            analysis_text += f"摘要: {summary}\n\n"
        if content and len(content) > 100:
            analysis_text += f"正文片段: {content[:1000]}\n"
        
        # 构建提示词
        prompt = f"""你是一个AI新闻分析专家。请分析以下新闻，按要求输出JSON。

新闻内容：
{analysis_text}

请输出JSON格式的分析结果：
{{
  "tech_breakthrough": <1-10分，技术突破性，新模型/算法/架构>,
  "business_impact": <1-10分，商业影响力，大厂发布/大额融资>,
  "summary": "<50字中文摘要>",
  "tags": ["标签1", "标签2"],
  "category": "<分类：大模型|产品|融资|研究|政策>"
}}

要求：
1. 评分要客观，普通新闻3-5分，重要新闻6-8分，突破性新闻9-10分
2. 摘要要精炼，突出核心信息
3. 标签从以下选择：大模型、产品、融资、研究、政策、开源、应用
4. 只输出JSON，不要其他内容"""

        try:
            # 调用AI
            if self.backend == 'kimi':
                result = await self._call_kimi(prompt)
            else:
                result = await self._call_gemini(prompt)
            
            # 解析结果
            analysis = self._parse_analysis(result)
            
            # 计算总分
            score = self._calculate_score(
                analysis,
                published,
                source_lang
            )
            
            analysis['total_score'] = score
            
            return analysis
            
        except Exception as e:
            logger.error(f"AI分析失败: {title[:50]} - {e}")
            return {
                'tech_breakthrough': 3,
                'business_impact': 3,
                'summary': '分析失败',
                'tags': ['其他'],
                'category': '其他',
                'total_score': 3
            }
    
    async def _call_kimi(self, prompt: str) -> str:
        """调用Kimi API"""
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        return response.choices[0].message.content
    
    async def _call_gemini(self, prompt: str) -> str:
        """调用Gemini API"""
        response = await self.gemini_client.aio.models.generate_content(
            model=self.model,
            contents=prompt
        )
        return response.text
    
    def _parse_analysis(self, result: str) -> Dict[str, Any]:
        """解析AI返回的分析结果"""
        try:
            # 尝试提取JSON
            import re
            json_match = re.search(r'\{.*\}', result, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                return {
                    'tech_breakthrough': 3,
                    'business_impact': 3,
                    'summary': result[:50],
                    'tags': ['其他'],
                    'category': '其他'
                }
        except json.JSONDecodeError:
            logger.warning(f"JSON解析失败: {result[:100]}")
            return {
                'tech_breakthrough': 3,
                'business_impact': 3,
                'summary': result[:50],
                'tags': ['其他'],
                'category': '其他'
            }
    
    def _calculate_score(
        self,
        analysis: Dict[str, Any],
        published: Optional[datetime],
        source_lang: str
    ) -> float:
        """计算总分"""
        tech = analysis.get('tech_breakthrough', 3)
        business = analysis.get('business_impact', 3)
        
        weights = self.scoring_config
        tech_weight = weights.get('tech_breakthrough_weight', 1.0)
        business_weight = weights.get('business_impact_weight', 1.0)
        timeliness_weight = weights.get('timeliness_weight', 1.0)
        
        score = (
            tech * tech_weight +
            business * business_weight
        )
        
        # 时效性加分
        if published:
            now = datetime.now()
            hours_ago = (now - published).total_seconds() / 3600
            
            if hours_ago <= 24:
                timeliness_score = 10
            elif hours_ago <= 48:
                timeliness_score = 8
            elif hours_ago <= 72:
                timeliness_score = 6
            else:
                timeliness_score = 4
            
            score += timeliness_score * timeliness_weight
            
            # 24小时内额外加分
            if hours_ago <= 24:
                bonus = weights.get('timeliness_bonus', 2)
                score += bonus
        
        # 中文源加分
        if source_lang == 'zh':
            bonus = weights.get('chinese_source_bonus', 1)
            score += bonus
        
        return round(score, 2)
    
    async def analyze_articles(
        self,
        articles: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """批量分析文章"""
        logger.info(f"开始AI分析 {len(articles)} 篇文章")
        
        results = []
        for i, article in enumerate(articles):
            try:
                analysis = await self.analyze_article(article)
                
                # 合并结果
                result = {**article, **analysis}
                results.append(result)
                
                logger.info(f"分析进度: {i+1}/{len(articles)} - {article['title'][:30]}")
                
                # 避免API限流
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"分析失败: {article['title'][:30]} - {e}")
                continue
        
        logger.info(f"分析完成: {len(results)} 篇")
        return results
    
    def filter_and_sort(
        self,
        articles: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """筛选并排序文章"""
        min_score = self.scoring_config.get('min_score', 5)
        top_n = self.content_config.get('top_n', 15)
        
        # 按分数筛选
        filtered = [
            a for a in articles
            if a.get('total_score', 0) >= min_score
        ]
        
        # 按分数排序
        sorted_articles = sorted(
            filtered,
            key=lambda x: x.get('total_score', 0),
            reverse=True
        )
        
        # 取Top N
        top_articles = sorted_articles[:top_n]
        
        logger.info(f"筛选结果: {len(articles)} -> {len(filtered)} -> {len(top_articles)}")
        
        return top_articles


async def test_analyzer():
    """测试分析器"""
    config = {
        'ai_backend': 'kimi',
        'kimi': {
            'api_key': 'test',
            'base_url': 'https://api.moonshot.cn/v1'
        },
        'scoring': {},
        'content': {}
    }
    
    analyzer = AIAnalyzer(config)
    
    article = {
        'title': 'OpenAI发布GPT-5',
        'summary': 'OpenAI宣布发布新一代大模型GPT-5...',
        'source_language': 'en',
        'published': datetime.now()
    }
    
    result = await analyzer.analyze_article(article)
    print(result)


if __name__ == '__main__':
    asyncio.run(test_analyzer())
