from typing import Dict, Any, Optional, List
from datetime import datetime
import json

from .openai_client import OpenAIClient
from ..utils.config_manager import get_config_manager
from ..utils.logger import get_logger
from ..utils.database import get_database

logger = get_logger('AIService')

class AIService:
    """AI服务管理器"""
    
    _instance: Optional['AIService'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.client = OpenAIClient()
            self.db = get_database()
            self.config = get_config_manager()
            
            self._enabled = True
            self._processing_queue = []
    
    def enable(self):
        """启用AI服务"""
        self._enabled = True
        logger.info("AI服务已启用")
    
    def disable(self):
        """禁用AI服务"""
        self._enabled = False
        logger.info("AI服务已禁用")
    
    @property
    def is_enabled(self) -> bool:
        """检查AI服务是否启用"""
        return self._enabled
    
    def analyze_email(self, email_id: int) -> Dict[str, Any]:
        """分析邮件"""
        if not self._enabled:
            return {'error': 'AI服务已禁用'}
        
        email_data = self.db.get_email(email_id)
        if not email_data:
            return {'error': '邮件不存在'}
        
        start_time = datetime.now()
        
        try:
            # 调用AI分析
            result = self.client.analyze_email(
                subject=email_data.get('subject', ''),
                body=email_data.get('body', ''),
                sender=email_data.get('sender', '')
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 记录AI交互
            self.db.add_ai_interaction(
                email_id=email_id,
                request_type='analyze',
                request_data=json.dumps({
                    'subject': email_data.get('subject'),
                    'sender': email_data.get('sender')
                }),
                response_data=json.dumps(result),
                tokens_used=result.get('usage', {}).get('total_tokens', 0),
                processing_time=processing_time,
                status='success' if 'error' not in result else 'error',
                error_message=result.get('error')
            )
            
            # 更新邮件AI分析结果
            if 'error' not in result:
                self.db.update_email(email_id, {
                    'ai_analysis': json.dumps(result.get('analysis', {}), ensure_ascii=False)
                })
            
            logger.info(f"邮件分析完成: ID={email_id}, 耗时={processing_time:.2f}秒")
            return result
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 记录错误
            self.db.add_ai_interaction(
                email_id=email_id,
                request_type='analyze',
                request_data='',
                response_data='',
                processing_time=processing_time,
                status='error',
                error_message=str(e)
            )
            
            logger.error(f"邮件分析失败: {e}")
            return {'error': str(e)}
    
    def generate_reply(self, email_id: int, context: str = "") -> str:
        """生成邮件回复"""
        if not self._enabled:
            return "AI服务已禁用，无法生成回复"
        
        email_data = self.db.get_email(email_id)
        if not email_data:
            return "邮件不存在"
        
        start_time = datetime.now()
        
        try:
            # 获取AI分析结果作为上下文
            analysis = email_data.get('ai_analysis')
            if analysis:
                try:
                    analysis_data = json.loads(analysis)
                    context = f"邮件分析结果：{json.dumps(analysis_data, ensure_ascii=False)}\n{context}"
                except:
                    pass
            
            # 生成回复
            reply = self.client.generate_reply(
                subject=email_data.get('subject', ''),
                body=email_data.get('body', ''),
                sender=email_data.get('sender', ''),
                context=context
            )
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 记录AI交互
            self.db.add_ai_interaction(
                email_id=email_id,
                request_type='generate_reply',
                request_data=json.dumps({
                    'subject': email_data.get('subject'),
                    'context': context[:500] if context else ''
                }),
                response_data=reply[:1000],
                processing_time=processing_time,
                status='success'
            )
            
            # 更新邮件回复
            self.db.update_email(email_id, {
                'ai_reply': reply
            })
            
            logger.info(f"回复生成完成: ID={email_id}, 耗时={processing_time:.2f}秒")
            return reply
            
        except Exception as e:
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # 记录错误
            self.db.add_ai_interaction(
                email_id=email_id,
                request_type='generate_reply',
                request_data='',
                response_data='',
                processing_time=processing_time,
                status='error',
                error_message=str(e)
            )
            
            logger.error(f"回复生成失败: {e}")
            return f"生成回复时出现错误：{str(e)}"
    
    def process_email(self, email_id: int) -> Dict[str, Any]:
        """处理单个邮件（分析+生成回复）"""
        result = {
            'email_id': email_id,
            'analysis': None,
            'reply': None,
            'success': False
        }
        
        try:
            # 分析邮件
            analysis_result = self.analyze_email(email_id)
            result['analysis'] = analysis_result
            
            if 'error' not in analysis_result:
                # 生成回复
                reply = self.generate_reply(email_id)
                result['reply'] = reply
                result['success'] = True
            
        except Exception as e:
            result['error'] = str(e)
            logger.error(f"处理邮件失败: {e}")
        
        return result
    
    def batch_process_emails(self, email_ids: List[int] = None,
                            limit: int = 50) -> List[Dict[str, Any]]:
        """批量处理邮件"""
        results = []
        
        # 获取待处理邮件
        if email_ids is None:
            emails = self.db.get_pending_emails(limit=limit)
            email_ids = [e['id'] for e in emails]
        
        for email_id in email_ids:
            result = self.process_email(email_id)
            results.append(result)
            
            # 更新邮件状态
            if result['success']:
                self.db.update_email(email_id, {'status': 'processed'})
        
        logger.info(f"批量处理完成: {len(results)} 封邮件")
        return results
    
    def get_email_summary(self, email_ids: List[int]) -> str:
        """获取邮件摘要"""
        emails = []
        for email_id in email_ids:
            email_data = self.db.get_email(email_id)
            if email_data:
                emails.append(email_data)
        
        if not emails:
            return "没有找到邮件"
        
        return self.client.summarize_emails(emails)
    
    def extract_key_info(self, email_id: int) -> Dict[str, Any]:
        """提取邮件关键信息"""
        email_data = self.db.get_email(email_id)
        if not email_data:
            return {'error': '邮件不存在'}
        
        text = f"主题：{email_data.get('subject', '')}\n内容：{email_data.get('body', '')}"
        return self.client.extract_key_info(text)
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """获取AI服务使用统计"""
        return self.client.get_usage_stats()
    
    def test_connection(self) -> bool:
        """测试AI服务连接"""
        return self.client.test_connection()
    
    def update_config(self, new_config: Dict[str, Any]):
        """更新AI配置"""
        self.config.update({'ai': new_config})
        # 重新初始化客户端
        self.client = OpenAIClient()
        logger.info("AI配置已更新")

# 全局AI服务实例
_ai_service: Optional[AIService] = None

def get_ai_service() -> AIService:
    """获取AI服务实例"""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService()
    return _ai_service