import re
from typing import Dict, List, Optional, Tuple
from ..utils.logger import get_logger

logger = get_logger('EmailClassifier')

class EmailClassifier:
    """邮件分类器"""
    
    # 预定义分类规则
    CATEGORY_RULES = {
        'urgent': {
            'keywords': ['紧急', 'urgent', 'asap', '立即', '马上', 'emergency'],
            'priority': 'high',
            'patterns': [r'(?i)urgent|紧急|asap']
        },
        'work': {
            'keywords': ['项目', 'project', '任务', 'meeting', '会议', '工作'],
            'priority': 'normal',
            'patterns': [r'(?i)project|meeting|会议|项目']
        },
        'finance': {
            'keywords': ['发票', 'invoice', '付款', 'payment', '账单', 'bill', '报销'],
            'priority': 'normal',
            'patterns': [r'(?i)invoice|payment|发票|付款']
        },
        'notification': {
            'keywords': ['通知', 'notification', '提醒', 'reminder', 'alert'],
            'priority': 'low',
            'patterns': [r'(?i)notification|alert|reminder|通知']
        },
        'marketing': {
            'keywords': ['促销', 'sale', 'offer', 'discount', '优惠', '推广'],
            'priority': 'low',
            'patterns': [r'(?i)promotion|sale|offer|discount|促销']
        },
        'support': {
            'keywords': ['支持', 'support', '帮助', 'help', '问题', 'issue', 'bug'],
            'priority': 'normal',
            'patterns': [r'(?i)support|help|issue|bug|问题']
        },
        'personal': {
            'keywords': ['个人', 'personal', '私人', 'private'],
            'priority': 'low',
            'patterns': [r'(?i)personal|private|个人']
        }
    }
    
    # 优先级规则
    PRIORITY_RULES = {
        'high': {
            'keywords': ['紧急', 'urgent', 'asap', '重要', 'important', 'critical'],
            'patterns': [r'(?i)urgent|紧急|important|重要|critical']
        },
        'low': {
            'keywords': ['newsletter', '订阅', 'subscription', '更新', 'update'],
            'patterns': [r'(?i)newsletter|subscription|订阅']
        }
    }
    
    def __init__(self):
        self.custom_rules = {}
    
    def classify(self, subject: str, body: str, sender: str = "") -> Dict[str, str]:
        """对邮件进行分类"""
        text = f"{subject} {body}".lower()
        
        # 检测分类
        category = self._detect_category(text, sender)
        
        # 检测优先级
        priority = self._detect_priority(text, subject)
        
        # 检测是否需要人工处理
        needs_human = self._needs_human_review(text, category)
        
        result = {
            'category': category,
            'priority': priority,
            'needs_human_review': needs_human
        }
        
        logger.info(f"邮件分类结果: {result}")
        return result
    
    def _detect_category(self, text: str, sender: str) -> str:
        """检测邮件分类"""
        # 先检查自定义规则
        for category, rules in self.custom_rules.items():
            if self._matches_rules(text, rules):
                return category
        
        # 检查预定义规则
        best_match = None
        best_score = 0
        
        for category, rules in self.CATEGORY_RULES.items():
            score = self._calculate_match_score(text, rules)
            if score > best_score:
                best_score = score
                best_match = category
        
        return best_match or 'general'
    
    def _detect_priority(self, text: str, subject: str) -> str:
        """检测邮件优先级"""
        # 高优先级检测
        for rule in self.PRIORITY_RULES['high']['keywords']:
            if rule.lower() in text:
                return 'high'
        
        for pattern in self.PRIORITY_RULES['high']['patterns']:
            if re.search(pattern, subject):
                return 'high'
        
        # 低优先级检测
        for rule in self.PRIORITY_RULES['low']['keywords']:
            if rule.lower() in text:
                return 'low'
        
        for pattern in self.PRIORITY_RULES['low']['patterns']:
            if re.search(pattern, subject):
                return 'low'
        
        return 'normal'
    
    def _needs_human_review(self, text: str, category: str) -> bool:
        """判断是否需要人工审核"""
        # 紧急邮件需要人工审核
        if category == 'urgent':
            return True
        
        # 包含敏感词需要人工审核
        sensitive_words = ['密码', 'password', '账号', 'account', '安全', 'security']
        for word in sensitive_words:
            if word in text:
                return True
        
        return False
    
    def _matches_rules(self, text: str, rules: Dict) -> bool:
        """检查是否匹配规则"""
        # 检查关键词
        for keyword in rules.get('keywords', []):
            if keyword.lower() in text:
                return True
        
        # 检查正则表达式
        for pattern in rules.get('patterns', []):
            if re.search(pattern, text):
                return True
        
        return False
    
    def _calculate_match_score(self, text: str, rules: Dict) -> int:
        """计算匹配分数"""
        score = 0
        
        # 关键词匹配
        for keyword in rules.get('keywords', []):
            if keyword.lower() in text:
                score += 2
        
        # 正则表达式匹配
        for pattern in rules.get('patterns', []):
            if re.search(pattern, text):
                score += 3
        
        return score
    
    def add_custom_rule(self, category: str, keywords: List[str] = None,
                       patterns: List[str] = None, priority: str = 'normal'):
        """添加自定义分类规则"""
        self.custom_rules[category] = {
            'keywords': keywords or [],
            'patterns': patterns or [],
            'priority': priority
        }
        logger.info(f"已添加自定义分类规则: {category}")
    
    def get_category_description(self, category: str) -> str:
        """获取分类描述"""
        descriptions = {
            'urgent': '紧急邮件',
            'work': '工作相关',
            'finance': '财务相关',
            'notification': '通知提醒',
            'marketing': '营销推广',
            'support': '技术支持',
            'personal': '个人邮件',
            'general': '一般邮件'
        }
        return descriptions.get(category, '未分类')
    
    def get_priority_label(self, priority: str) -> str:
        """获取优先级标签"""
        labels = {
            'high': '高优先级',
            'normal': '普通',
            'low': '低优先级'
        }
        return labels.get(priority, '普通')