"""
自动化邮件管理程序

功能模块:
- email_manager: 邮件接收、分类、存储和发送
- ai_service: AI内容分析和回复生成
- reporting: 邮件处理报告生成
- utils: 工具类（配置、日志、数据库、时间管理）
"""

__version__ = '1.0.0'
__author__ = 'Email Manager Team'

from .email_manager import EmailManager, get_email_manager
from .ai_service import AIService, get_ai_service
from .reporting import ReportGenerator, get_report_generator
from .utils import (
    ConfigManager, get_config_manager,
    Logger, get_logger,
    DatabaseManager, get_database,
    TimeManager, get_time_manager
)

__all__ = [
    'EmailManager',
    'get_email_manager',
    'AIService',
    'get_ai_service',
    'ReportGenerator',
    'get_report_generator',
    'ConfigManager',
    'get_config_manager',
    'Logger',
    'get_logger',
    'DatabaseManager',
    'get_database',
    'TimeManager',
    'get_time_manager'
]