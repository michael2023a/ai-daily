# -*- coding: utf-8 -*-
"""
邮件发送模块
支持SMTP发送和本地保存
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class EmailSender:
    """邮件发送器"""
    
    def __init__(self, config: dict):
        self.smtp_server = config.get('smtp_server')
        self.smtp_port = config.get('smtp_port', 587)
        self.smtp_username = config.get('smtp_username')
        self.smtp_password = config.get('smtp_password')
        self.from_addr = config.get('from_addr')
        self.to_addrs = config.get('to_addrs', [])
    
    def send_email(
        self,
        subject: str,
        html_content: str,
        to_addrs: Optional[List[str]] = None
    ) -> bool:
        """
        发送HTML邮件
        
        Args:
            subject: 邮件主题
            html_content: HTML内容
            to_addrs: 收件人列表（可选，默认使用配置）
        
        Returns:
            是否成功
        """
        recipients = to_addrs or self.to_addrs
        
        if not recipients:
            logger.error("未指定收件人")
            return False
        
        try:
            # 创建邮件
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.from_addr
            msg['To'] = ', '.join(recipients)
            
            # 添加HTML内容
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)
            
            # 发送
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.from_addr, recipients, msg.as_string())
            
            logger.info(f"邮件发送成功: {recipients}")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败: {e}")
            return False


class LocalSaver:
    """本地HTML保存器"""
    
    def __init__(self, config: dict):
        self.output_dir = Path(config.get('output_dir', './output'))
        self.filename_template = config.get('filename', 'daily_{date}.html')
    
    def save(self, html_content: str, date: Optional[str] = None) -> str:
        """
        保存HTML到本地文件
        
        Args:
            html_content: HTML内容
            date: 日期字符串（可选）
        
        Returns:
            保存的文件路径
        """
        # 创建输出目录
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成文件名
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        filename = self.filename_template.replace('{date}', date)
        filepath = self.output_dir / filename
        
        # 保存文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"HTML已保存: {filepath}")
        
        return str(filepath)


class OutputManager:
    """输出管理器（统一管理邮件和本地保存）"""
    
    def __init__(self, config: dict):
        self.mode = config.get('mode', 'local')
        
        if self.mode == 'email':
            self.sender = EmailSender(config.get('email', {}))
        else:
            self.saver = LocalSaver(config.get('local', {}))
    
    def output(
        self,
        html_content: str,
        subject: Optional[str] = None
    ) -> bool:
        """
        输出内容
        
        Args:
            html_content: HTML内容
            subject: 邮件主题（邮件模式需要）
        
        Returns:
            是否成功
        """
        if self.mode == 'email':
            if subject is None:
                date = datetime.now().strftime('%Y年%m月%d日')
                subject = f"AI 日报 - {date}"
            
            return self.sender.send_email(subject, html_content)
        
        else:
            filepath = self.saver.save(html_content)
            print(f"\n✅ HTML已保存: {filepath}")
            print(f"📂 在浏览器中打开查看\n")
            return True


if __name__ == '__main__':
    # 测试本地保存
    config = {
        'mode': 'local',
        'local': {
            'output_dir': './output',
            'filename': 'daily_{date}.html'
        }
    }
    
    manager = OutputManager(config)
    
    test_html = '''
    <!DOCTYPE html>
    <html>
    <head><title>测试</title></head>
    <body><h1>测试日报</h1></body>
    </html>
    '''
    
    manager.output(test_html)
