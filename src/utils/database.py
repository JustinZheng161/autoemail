import sqlite3
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
from contextlib import contextmanager
from .config_manager import get_config_manager
from .logger import get_logger

logger = get_logger('Database')

# 允许的列名白名单（防止SQL注入）
ALLOWED_EMAIL_COLUMNS = {
    'id', 'message_id', 'sender', 'recipients', 'subject', 'body', 'html_body',
    'received_at', 'processed_at', 'category', 'priority', 'status',
    'ai_analysis', 'ai_reply', 'reply_sent_at', 'created_at', 'updated_at'
}

ALLOWED_ORDER_COLUMNS = {
    'id', 'sender', 'subject', 'received_at', 'created_at', 'updated_at',
    'category', 'priority', 'status'
}

ALLOWED_SEARCH_FIELDS = {'subject', 'body', 'sender', 'recipients'}


class DatabaseManager:
    """数据库管理器"""
    
    _instance: Optional['DatabaseManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        config = get_config_manager().get_database_config()
        db_path = config.get('path', 'data/emails.db')
        
        # 如果是相对路径，转换为绝对路径（相对于项目根目录）
        if not os.path.isabs(db_path):
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            db_path = os.path.join(project_root, db_path)
        
        # 创建数据目录
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        self.db_path = db_path
        self._create_tables()
    
    @contextmanager
    def _get_connection(self):
        """获取数据库连接（上下文管理器，确保连接关闭）"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _create_tables(self):
        """创建数据库表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 邮件表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS emails (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id TEXT UNIQUE,
                    sender TEXT NOT NULL,
                    recipients TEXT,
                    subject TEXT,
                    body TEXT,
                    html_body TEXT,
                    received_at TIMESTAMP,
                    processed_at TIMESTAMP,
                    category TEXT,
                    priority TEXT DEFAULT 'normal',
                    status TEXT DEFAULT 'unread',
                    ai_analysis TEXT,
                    ai_reply TEXT,
                    reply_sent_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 邮件附件表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS attachments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email_id INTEGER,
                    filename TEXT,
                    content_type TEXT,
                    size INTEGER,
                    data BLOB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (email_id) REFERENCES emails(id)
                )
            ''')
            
            # 处理日志表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS processing_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email_id INTEGER,
                    action TEXT,
                    details TEXT,
                    status TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (email_id) REFERENCES emails(id)
                )
            ''')
            
            # AI交互记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ai_interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email_id INTEGER,
                    request_type TEXT,
                    request_data TEXT,
                    response_data TEXT,
                    tokens_used INTEGER,
                    processing_time REAL,
                    status TEXT,
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (email_id) REFERENCES emails(id)
                )
            ''')
            
            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_emails_sender ON emails(sender)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_emails_received_at ON emails(received_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_emails_category ON emails(category)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_emails_status ON emails(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_emails_priority ON emails(priority)')
            
            conn.commit()
        logger.info("数据库表初始化完成")
    
    def insert_email(self, email_data: Dict[str, Any]) -> int:
        """插入邮件记录"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO emails (message_id, sender, recipients, subject, body, html_body, 
                                  received_at, category, priority, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                email_data.get('message_id'),
                email_data.get('sender'),
                email_data.get('recipients'),
                email_data.get('subject'),
                email_data.get('body'),
                email_data.get('html_body'),
                email_data.get('received_at', datetime.now()),
                email_data.get('category'),
                email_data.get('priority', 'normal'),
                email_data.get('status', 'unread')
            ))
            
            email_id = cursor.lastrowid
            conn.commit()
        
        logger.info(f"邮件已保存: ID={email_id}")
        return email_id
    
    def update_email(self, email_id: int, updates: Dict[str, Any]) -> bool:
        """更新邮件记录"""
        # 验证列名（防止SQL注入）
        safe_updates = {k: v for k, v in updates.items() if k in ALLOWED_EMAIL_COLUMNS}
        if not safe_updates:
            logger.warning(f"更新邮件失败: 无有效列名, ID={email_id}")
            return False
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            set_clause = ', '.join([f"{k} = ?" for k in safe_updates.keys()])
            values = list(safe_updates.values()) + [email_id]
            
            cursor.execute(f'''
                UPDATE emails 
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', values)
            
            success = cursor.rowcount > 0
            conn.commit()
        
        if success:
            logger.info(f"邮件已更新: ID={email_id}")
        return success
    
    def get_email(self, email_id: int) -> Optional[Dict[str, Any]]:
        """获取单个邮件"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM emails WHERE id = ?', (email_id,))
            row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
    
    def get_emails(self, filters: Dict[str, Any] = None, 
                   order_by: str = 'received_at DESC',
                   limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """获取邮件列表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            query = 'SELECT * FROM emails'
            params = []
            
            if filters:
                conditions = []
                for key, value in filters.items():
                    # 验证列名
                    if key in ALLOWED_EMAIL_COLUMNS and value is not None:
                        conditions.append(f"{key} = ?")
                        params.append(value)
                if conditions:
                    query += ' WHERE ' + ' AND '.join(conditions)
            
            # 验证排序列名
            order_parts = order_by.split()
            order_col = order_parts[0]
            if order_col in ALLOWED_ORDER_COLUMNS:
                safe_order = order_by
            else:
                safe_order = 'received_at DESC'
            
            query += f' ORDER BY {safe_order} LIMIT ? OFFSET ?'
            params.extend([limit, offset])
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
    
    def search_emails(self, keyword: str, fields: List[str] = None) -> List[Dict[str, Any]]:
        """搜索邮件"""
        if fields is None:
            fields = ['subject', 'body', 'sender']
        
        # 验证字段名
        safe_fields = [f for f in fields if f in ALLOWED_SEARCH_FIELDS]
        if not safe_fields:
            safe_fields = ['subject', 'body', 'sender']
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            conditions = [f"{field} LIKE ?" for field in safe_fields]
            query = f"SELECT * FROM emails WHERE {' OR '.join(conditions)}"
            params = [f'%{keyword}%'] * len(safe_fields)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
    
    def get_email_stats(self, start_date: datetime = None, 
                        end_date: datetime = None) -> Dict[str, Any]:
        """获取邮件统计信息"""
        date_filter = ''
        date_params = []
        
        if start_date and end_date:
            date_filter = ' WHERE received_at BETWEEN ? AND ?'
            date_params = [start_date, end_date]
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 总数统计
            cursor.execute(f'SELECT COUNT(*) as total FROM emails{date_filter}', date_params)
            total = cursor.fetchone()['total']
            
            # 按状态统计
            cursor.execute(f'''
                SELECT status, COUNT(*) as count 
                FROM emails 
                {date_filter}
                GROUP BY status
            ''', date_params)
            status_stats = {row['status']: row['count'] for row in cursor.fetchall()}
            
            # 按分类统计
            category_filter = date_filter + (' AND' if date_filter else ' WHERE') + ' category IS NOT NULL' if date_filter else ' WHERE category IS NOT NULL'
            cursor.execute(f'''
                SELECT category, COUNT(*) as count 
                FROM emails 
                {category_filter}
                GROUP BY category
            ''', date_params)
            category_stats = {row['category']: row['count'] for row in cursor.fetchall()}
            
            # 按优先级统计
            cursor.execute(f'''
                SELECT priority, COUNT(*) as count 
                FROM emails 
                {date_filter}
                GROUP BY priority
            ''', date_params)
            priority_stats = {row['priority']: row['count'] for row in cursor.fetchall()}
        
        return {
            'total': total,
            'by_status': status_stats,
            'by_category': category_stats,
            'by_priority': priority_stats
        }
    
    def add_processing_log(self, email_id: int, action: str, 
                          details: str, status: str = 'success'):
        """添加处理日志"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO processing_logs (email_id, action, details, status)
                VALUES (?, ?, ?, ?)
            ''', (email_id, action, details, status))
            conn.commit()
    
    def add_ai_interaction(self, email_id: int, request_type: str,
                          request_data: str, response_data: str,
                          tokens_used: int = 0, processing_time: float = 0,
                          status: str = 'success', error_message: str = None):
        """添加AI交互记录"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO ai_interactions 
                (email_id, request_type, request_data, response_data, 
                 tokens_used, processing_time, status, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (email_id, request_type, request_data, response_data,
                  tokens_used, processing_time, status, error_message))
            conn.commit()
    
    def get_pending_emails(self, limit: int = 50) -> List[Dict[str, Any]]:
        """获取待处理邮件"""
        return self.get_emails(
            filters={'status': 'unread'},
            limit=limit
        )
    
    def get_unreplied_emails(self, limit: int = 50) -> List[Dict[str, Any]]:
        """获取未回复邮件"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM emails 
                WHERE status != 'unread' 
                AND reply_sent_at IS NULL 
                AND ai_reply IS NOT NULL
                ORDER BY received_at DESC 
                LIMIT ?
            ''', (limit,))
            rows = cursor.fetchall()
        
        return [dict(row) for row in rows]
    
    def get_emails_by_sender(self, sender: str, limit: int = 50) -> List[Dict[str, Any]]:
        """获取指定发件人的邮件"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM emails 
                WHERE sender = ?
                ORDER BY received_at DESC 
                LIMIT ?
            ''', (sender, limit))
            rows = cursor.fetchall()
        
        return [dict(row) for row in rows]


# 全局数据库实例
def get_database() -> DatabaseManager:
    """获取数据库管理器实例"""
    return DatabaseManager()