from typing import List, Dict, Any, Optional
from datetime import datetime
import schedule
import time
import threading

from .email_receiver import EmailReceiver
from .email_sender import EmailSender
from .email_classifier import EmailClassifier
from ..utils.config_manager import get_config_manager
from ..utils.logger import get_logger
from ..utils.database import get_database
from ..utils.time_manager import get_time_manager

logger = get_logger('EmailManager')

class EmailManager:
    """邮件管理器主类"""
    
    _instance: Optional['EmailManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.receiver = EmailReceiver()
            self.sender = EmailSender()
            self.classifier = EmailClassifier()
            self.db = get_database()
            self.time_manager = get_time_manager()
            self.config = get_config_manager()
            
            self._running = False
            self._scheduler_thread = None
            self._lock = threading.Lock()
            self._callbacks = {
                'on_email_received': [],
                'on_email_classified': [],
                'on_email_replied': [],
                'on_error': []
            }
    
    def start(self, auto_process: bool = True):
        """启动邮件管理器"""
        logger.info("邮件管理器启动中...")
        
        self._running = True
        
        if auto_process:
            # 启动定时任务
            self._start_scheduler()
        
        logger.info("邮件管理器已启动")
    
    def stop(self):
        """停止邮件管理器"""
        logger.info("邮件管理器停止中...")
        
        self._running = False
        
        # 清除定时任务
        schedule.clear()
        
        # 断开连接
        with self._lock:
            self.receiver.disconnect()
            self.sender.disconnect()
        
        # 停止调度器
        if self._scheduler_thread and self._scheduler_thread.is_alive():
            self._scheduler_thread.join(timeout=5)
            self._scheduler_thread = None
        
        logger.info("邮件管理器已停止")
    
    def _start_scheduler(self):
        """启动定时任务调度器"""
        # 防止重复启动
        if self._scheduler_thread and self._scheduler_thread.is_alive():
            logger.warning("调度器已在运行")
            return
        
        # 清除之前的任务
        schedule.clear()
        
        def run_scheduler():
            # 每5分钟检查新邮件
            schedule.every(5).minutes.do(self._safe_check_new_emails)
            
            # 每10分钟处理待回复邮件
            schedule.every(10).minutes.do(self._safe_process_pending_replies)
            
            while self._running:
                try:
                    schedule.run_pending()
                except Exception as e:
                    logger.error(f"调度器执行异常: {e}")
                time.sleep(1)
        
        self._scheduler_thread = threading.Thread(
            target=run_scheduler,
            daemon=True,
            name="EmailScheduler"
        )
        self._scheduler_thread.start()
        
        logger.info("定时任务调度器已启动")
    
    def _safe_check_new_emails(self):
        """安全地检查新邮件（带锁）"""
        with self._lock:
            try:
                return self.check_new_emails()
            except Exception as e:
                logger.error(f"定时检查邮件失败: {e}")
                return []
    
    def _safe_process_pending_replies(self):
        """安全地处理待回复邮件（带锁）"""
        with self._lock:
            try:
                return self.process_pending_replies()
            except Exception as e:
                logger.error(f"定时处理回复失败: {e}")
    
    def check_new_emails(self) -> List[Dict[str, Any]]:
        """检查新邮件"""
        try:
            # 获取未读邮件
            emails = self.receiver.fetch_emails(limit=50, unseen_only=True)
            
            processed_emails = []
            for email_data in emails:
                # 保存到数据库
                email_data['status'] = 'unread'
                email_id = self.db.insert_email(email_data)
                email_data['id'] = email_id
                
                # 分类邮件
                classification = self.classifier.classify(
                    subject=email_data.get('subject', ''),
                    body=email_data.get('body', ''),
                    sender=email_data.get('sender', '')
                )
                
                # 更新邮件分类信息
                self.db.update_email(email_id, {
                    'category': classification['category'],
                    'priority': classification['priority']
                })
                
                email_data['classification'] = classification
                processed_emails.append(email_data)
                
                # 触发回调
                self._trigger_callbacks('on_email_received', email_data)
                self._trigger_callbacks('on_email_classified', {
                    'email': email_data,
                    'classification': classification
                })
                
                # 记录处理日志
                self.db.add_processing_log(
                    email_id=email_id,
                    action='receive_and_classify',
                    details=f"分类: {classification['category']}, 优先级: {classification['priority']}"
                )
            
            logger.info(f"处理了 {len(processed_emails)} 封新邮件")
            return processed_emails
            
        except Exception as e:
            logger.error(f"检查新邮件失败: {e}")
            self._trigger_callbacks('on_error', {'error': str(e)})
            return []
    
    def process_pending_replies(self):
        """处理待回复邮件"""
        try:
            # 获取未回复但已分析的邮件
            emails = self.db.get_unreplied_emails(limit=20)
            
            for email_data in emails:
                # 检查是否可以发送回复
                can_send, reason = self.time_manager.can_send_reply(
                    email_data['sender']
                )
                
                if can_send and email_data.get('ai_reply'):
                    # 发送回复
                    success = self.sender.send_reply(
                        to=email_data['sender'],
                        subject=email_data['subject'],
                        body=email_data['ai_reply'],
                        original_message_id=email_data.get('message_id')
                    )
                    
                    if success:
                        # 更新邮件状态
                        self.db.update_email(email_data['id'], {
                            'status': 'replied',
                            'reply_sent_at': datetime.now()
                        })
                        
                        # 触发回调
                        self._trigger_callbacks('on_email_replied', email_data)
                        
                        logger.info(f"已回复邮件: {email_data['subject']}")
                    
        except Exception as e:
            logger.error(f"处理待回复邮件失败: {e}")
            self._trigger_callbacks('on_error', {'error': str(e)})
    
    def get_emails(self, filters: Dict[str, Any] = None,
                   limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """获取邮件列表"""
        return self.db.get_emails(filters=filters, limit=limit, offset=offset)
    
    def search_emails(self, keyword: str) -> List[Dict[str, Any]]:
        """搜索邮件"""
        return self.db.search_emails(keyword)
    
    def get_email(self, email_id: int) -> Optional[Dict[str, Any]]:
        """获取单个邮件"""
        return self.db.get_email(email_id)
    
    def update_email_status(self, email_id: int, status: str) -> bool:
        """更新邮件状态"""
        return self.db.update_email(email_id, {'status': status})
    
    def manual_reply(self, email_id: int, reply_content: str) -> bool:
        """手动回复邮件"""
        if not reply_content or not reply_content.strip():
            logger.warning("回复内容为空")
            return False
        
        email_data = self.db.get_email(email_id)
        if not email_data:
            logger.warning(f"邮件不存在: ID={email_id}")
            return False
        
        success = self.sender.send_reply(
            to=email_data['sender'],
            subject=email_data['subject'],
            body=reply_content,
            original_message_id=email_data.get('message_id')
        )
        
        if success:
            self.db.update_email(email_id, {
                'status': 'replied',
                'ai_reply': reply_content,
                'reply_sent_at': datetime.now()
            })
        
        return success
    
    def get_statistics(self, start_date: datetime = None,
                      end_date: datetime = None) -> Dict[str, Any]:
        """获取邮件统计信息"""
        return self.db.get_email_stats(start_date, end_date)
    
    def register_callback(self, event: str, callback):
        """注册回调函数"""
        if event in self._callbacks:
            self._callbacks[event].append(callback)
        else:
            logger.warning(f"未知的回调事件: {event}")
    
    def _trigger_callbacks(self, event: str, data: Any):
        """触发回调函数"""
        for callback in self._callbacks.get(event, []):
            try:
                callback(data)
            except Exception as e:
                logger.error(f"回调函数执行失败: {e}")
    
    def test_connections(self) -> Dict[str, bool]:
        """测试邮件连接"""
        with self._lock:
            return {
                'imap': self.receiver.connect(),
                'smtp': self.sender.test_connection()
            }
    
    def get_working_time_info(self) -> Dict[str, Any]:
        """获取工作时间信息"""
        return self.time_manager.get_working_hours_info()

# 全局邮件管理器实例
_email_manager: Optional[EmailManager] = None

def get_email_manager() -> EmailManager:
    """获取邮件管理器实例"""
    global _email_manager
    if _email_manager is None:
        _email_manager = EmailManager()
    return _email_manager