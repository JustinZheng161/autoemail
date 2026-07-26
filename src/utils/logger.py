import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional
from .config_manager import get_config_manager

class Logger:
    """日志管理器"""
    
    _instance: Optional['Logger'] = None
    _initialized: bool = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not Logger._initialized:
            self._setup_logger()
            Logger._initialized = True
    
    def _setup_logger(self):
        """设置日志配置"""
        config = get_config_manager().get_logging_config()
        
        # 创建日志目录
        log_file = config.get('file', 'logs/email_manager.log')
        
        # 如果是相对路径，转换为绝对路径（相对于项目根目录）
        if not os.path.isabs(log_file):
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            log_file = os.path.join(project_root, log_file)
        
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        # 配置根日志记录器
        self.logger = logging.getLogger('EmailManager')
        self.logger.setLevel(getattr(logging, config.get('level', 'INFO')))
        
        # 清除现有处理器
        self.logger.handlers.clear()
        
        # 文件处理器
        max_bytes = config.get('max_size_mb', 10) * 1024 * 1024
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=config.get('backup_count', 5),
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        
        # 控制台处理器
        if config.get('console_output', True):
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            self.logger.addHandler(console_handler)
        
        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
    
    def get_logger(self, name: str = None) -> logging.Logger:
        """获取日志记录器"""
        if name:
            return logging.getLogger(f'EmailManager.{name}')
        return self.logger
    
    def debug(self, message: str, module: str = None):
        """记录调试信息"""
        self.get_logger(module).debug(message)
    
    def info(self, message: str, module: str = None):
        """记录信息"""
        self.get_logger(module).info(message)
    
    def warning(self, message: str, module: str = None):
        """记录警告"""
        self.get_logger(module).warning(message)
    
    def error(self, message: str, module: str = None):
        """记录错误"""
        self.get_logger(module).error(message)
    
    def critical(self, message: str, module: str = None):
        """记录严重错误"""
        self.get_logger(module).critical(message)
    
    def exception(self, message: str, module: str = None):
        """记录异常信息"""
        self.get_logger(module).exception(message)

# 全局日志实例
def get_logger(name: str = None) -> logging.Logger:
    """获取日志记录器的便捷函数"""
    return Logger().get_logger(name)