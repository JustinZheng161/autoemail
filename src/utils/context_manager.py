from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from collections import defaultdict
from .config_manager import get_config_manager
from .database import get_database
from .logger import get_logger

logger = get_logger('ContextManager')

class ContextManager:
    """上下文管理器，管理历史邮件和联系人关系"""
    
    _instance: Optional['ContextManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.config = get_config_manager()
            self.db = get_database()
            self.context_config = self.config.get('context', {})
            
            # 缓存联系人关系
            self._relationship_cache = {}
            self._topic_cache = defaultdict(list)
    
    def get_email_history(self, sender: str, limit: int = None) -> List[Dict[str, Any]]:
        """获取与某人的邮件历史"""
        if not self.context_config.get('include_history', True):
            return []
        
        if limit is None:
            limit = self.context_config.get('history_count', 5)
        
        # 计算时间范围
        days = self.context_config.get('history_time_range_days', 30)
        start_date = datetime.now() - timedelta(days=days)
        
        # 查询历史邮件
        emails = self.db.get_emails(
            filters={'sender': sender},
            limit=limit * 2  # 多查一些，后面过滤
        )
        
        # 格式化历史记录
        history = []
        for email in emails:
            received_at = email.get('received_at')
            if isinstance(received_at, str):
                try:
                    received_at = datetime.fromisoformat(received_at)
                except:
                    received_at = datetime.now()
            
            if received_at and received_at < start_date:
                continue
            
            history.append({
                'id': email.get('id'),
                'subject': email.get('subject', ''),
                'date': received_at.strftime('%Y-%m-%d %H:%M') if received_at else '',
                'direction': 'received',
                'summary': self._generate_summary(email.get('body', '')),
                'category': email.get('category'),
                'status': email.get('status')
            })
        
        # 获取已发送给该联系人的邮件
        sent_emails = self._get_sent_emails(sender, limit)
        for email in sent_emails:
            history.append({
                'id': email.get('id'),
                'subject': email.get('subject', ''),
                'date': email.get('sent_at', ''),
                'direction': 'sent',
                'summary': self._generate_summary(email.get('body', ''))
            })
        
        # 按时间排序
        history.sort(key=lambda x: x.get('date', ''), reverse=True)
        
        return history[:limit]
    
    def _get_sent_emails(self, recipient: str, limit: int = 5) -> List[Dict[str, Any]]:
        """获取已发送的邮件"""
        # 这里简化处理，实际应该有专门的已发送邮件表
        return []
    
    def _generate_summary(self, body: str, max_length: int = 100) -> str:
        """生成邮件摘要"""
        if not body:
            return ""
        
        # 简单截取前N个字符
        summary = body[:max_length].replace('\n', ' ').strip()
        if len(body) > max_length:
            summary += "..."
        
        return summary
    
    def analyze_relationship(self, sender: str) -> Dict[str, Any]:
        """分析与联系人的关系"""
        if not self.context_config.get('analyze_relationship', True):
            return {}
        
        # 检查缓存
        if sender in self._relationship_cache:
            return self._relationship_cache[sender]
        
        # 获取历史邮件
        emails = self.db.get_emails(filters={'sender': sender}, limit=100)
        
        if not emails:
            relationship = {
                'type': 'new_contact',
                'frequency': 'first_time',
                'topics': [],
                'first_contact': None,
                'last_contact': None,
                'total_emails': 0
            }
            self._relationship_cache[sender] = relationship
            return relationship
        
        # 分析联系频率
        total_emails = len(emails)
        if total_emails >= 50:
            frequency = 'very_frequent'
            contact_type = 'close_colleague'
        elif total_emails >= 20:
            frequency = 'frequent'
            contact_type = 'regular_contact'
        elif total_emails >= 5:
            frequency = 'occasional'
            contact_type = 'acquaintance'
        else:
            frequency = 'rare'
            contact_type = 'new_contact'
        
        # 提取主题
        topics = self._extract_topics(emails)
        
        # 获取首次和最近联系时间
        first_contact = emails[-1].get('received_at') if emails else None
        last_contact = emails[0].get('received_at') if emails else None
        
        relationship = {
            'type': contact_type,
            'frequency': frequency,
            'topics': topics,
            'first_contact': first_contact,
            'last_contact': last_contact,
            'total_emails': total_emails
        }
        
        self._relationship_cache[sender] = relationship
        return relationship
    
    def _extract_topics(self, emails: List[Dict[str, Any]], max_topics: int = 5) -> List[str]:
        """提取邮件主题关键词"""
        if not self.context_config.get('track_topics', True):
            return []
        
        # 简单统计主题词频
        topic_count = defaultdict(int)
        
        for email in emails:
            subject = email.get('subject')
            if not subject:
                continue
            
            # 去掉Re: Fwd:等前缀
            clean_subject = subject
            for prefix in ['Re:', 'Fwd:', '回复:', '转发:']:
                if clean_subject.startswith(prefix):
                    clean_subject = clean_subject[len(prefix):].strip()
            
            if clean_subject:
                # 简单分词（按空格和标点）
                words = clean_subject.replace('：', ' ').replace(',', ' ').split()
                for word in words:
                    if len(word) >= 2:  # 忽略单字
                        topic_count[word] += 1
        
        # 返回出现次数最多的主题
        sorted_topics = sorted(topic_count.items(), key=lambda x: x[1], reverse=True)
        return [topic for topic, _ in sorted_topics[:max_topics]]
    
    def get_context_for_reply(self, sender: str, subject: str) -> Dict[str, Any]:
        """获取回复所需的上下文"""
        context = {
            'history': [],
            'relationship': {},
            'related_topics': []
        }
        
        # 获取历史邮件
        context['history'] = self.get_email_history(sender)
        
        # 分析关系
        context['relationship'] = self.analyze_relationship(sender)
        
        # 查找相关主题的邮件
        if self.context_config.get('track_topics', True):
            related_emails = self.db.search_emails(
                keyword=subject.replace('Re:', '').replace('Fwd:', '').strip()[:20],
                fields=['subject']
            )
            context['related_topics'] = [
                {
                    'subject': e.get('subject'),
                    'date': e.get('received_at'),
                    'sender': e.get('sender')
                }
                for e in related_emails[:5]
                if e.get('sender') != sender  # 排除当前发件人的邮件
            ]
        
        return context
    
    def format_history_for_prompt(self, history: List[Dict[str, Any]]) -> str:
        """格式化历史记录用于提示词"""
        if not history:
            return "暂无历史邮件记录"
        
        lines = []
        for i, h in enumerate(history[:5], 1):
            direction = "收到" if h.get('direction') == 'received' else '发送'
            lines.append(f"{i}. [{direction}] {h.get('date', '未知日期')}")
            lines.append(f"   主题：{h.get('subject', '无主题')}")
            if h.get('summary'):
                lines.append(f"   摘要：{h.get('summary')}")
        
        return '\n'.join(lines)
    
    def format_relationship_for_prompt(self, relationship: Dict[str, Any]) -> str:
        """格式化关系信息用于提示词"""
        if not relationship:
            return "首次联系"
        
        type_desc = {
            'close_colleague': '密切合作的同事',
            'regular_contact': '经常联系的人',
            'acquaintance': '认识的人',
            'new_contact': '新联系人'
        }
        
        freq_desc = {
            'very_frequent': '非常频繁',
            'frequent': '频繁',
            'occasional': '偶尔',
            'rare': '很少',
            'first_time': '首次'
        }
        
        lines = [
            f"关系类型：{type_desc.get(relationship.get('type'), '未知')}",
            f"联系频率：{freq_desc.get(relationship.get('frequency'), '未知')}",
            f"总邮件数：{relationship.get('total_emails', 0)}"
        ]
        
        topics = relationship.get('topics', [])
        if topics:
            lines.append(f"常见主题：{', '.join(topics[:3])}")
        
        return '\n'.join(lines)
    
    def clear_cache(self):
        """清除缓存"""
        self._relationship_cache.clear()
        self._topic_cache.clear()
        logger.info("上下文缓存已清除")

# 全局实例
_context_manager: Optional[ContextManager] = None

def get_context_manager() -> ContextManager:
    """获取上下文管理器实例"""
    global _context_manager
    if _context_manager is None:
        _context_manager = ContextManager()
    return _context_manager