import json
import os
from typing import Dict, Any, Optional
from pathlib import Path

class ConfigManager:
    """配置管理器，负责加载和管理应用配置"""
    
    def __init__(self, config_path: str = None):
        self.config_path = config_path or os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            'config', 'settings.json'
        )
        self._config = None
        self.load()
    
    def load(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = json.load(f)
            return self._config
        except FileNotFoundError:
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"配置文件格式错误: {e}")
    
    def get(self, key: str, default=None) -> Any:
        """获取配置值，支持点号分隔的嵌套键"""
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any) -> None:
        """设置配置值"""
        keys = key.split('.')
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
    
    def save(self) -> None:
        """保存配置到文件"""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)
    
    def update(self, updates: Dict[str, Any]) -> None:
        """批量更新配置"""
        for key, value in updates.items():
            self.set(key, value)
        self.save()
    
    def get_email_config(self) -> Dict[str, Any]:
        """获取邮件配置"""
        return self.get('email', {})
    
    def get_ai_config(self) -> Dict[str, Any]:
        """获取AI配置"""
        return self.get('ai', {})
    
    def get_time_config(self) -> Dict[str, Any]:
        """获取时间管理配置"""
        return self.get('time_management', {})
    
    def get_reporting_config(self) -> Dict[str, Any]:
        """获取汇报配置"""
        return self.get('reporting', {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self.get('logging', {})
    
    def get_database_config(self) -> Dict[str, Any]:
        """获取数据库配置"""
        return self.get('database', {})
    
    def get_persona_config(self) -> Dict[str, Any]:
        """获取人物画像配置"""
        return self.get('persona', {})
    
    def get_context_config(self) -> Dict[str, Any]:
        """获取上下文配置"""
        return self.get('context', {})
    
    def validate(self) -> Dict[str, Any]:
        """验证配置"""
        errors = []
        warnings = []
        
        # 验证邮箱配置
        email_config = self.get_email_config()
        if not email_config.get('imap_server') or email_config.get('imap_server') == 'imap.example.com':
            warnings.append("邮箱IMAP服务器未配置或使用默认值")
        if not email_config.get('smtp_server') or email_config.get('smtp_server') == 'smtp.example.com':
            warnings.append("邮箱SMTP服务器未配置或使用默认值")
        if not email_config.get('username') or email_config.get('username') == 'your_email@example.com':
            warnings.append("邮箱用户名未配置或使用默认值")
        if not email_config.get('password') or email_config.get('password') == 'your_password':
            warnings.append("邮箱密码未配置或使用默认值")
        
        # 验证AI配置
        ai_config = self.get_ai_config()
        if not ai_config.get('api_key') or ai_config.get('api_key') == 'your_api_key':
            warnings.append("AI API密钥未配置或使用默认值")
        if not ai_config.get('api_endpoint'):
            errors.append("AI API端点未配置")
        
        # 验证人物画像配置
        persona_config = self.get_persona_config()
        if not persona_config.get('name') or persona_config.get('name') == '张明':
            warnings.append("人物姓名使用默认值，请修改为真实姓名")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }

# 全局配置实例
_config_manager: Optional[ConfigManager] = None

def get_config_manager() -> ConfigManager:
    """获取全局配置管理器实例"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager

def reload_config() -> ConfigManager:
    """重新加载配置"""
    global _config_manager
    _config_manager = ConfigManager()
    return _config_manager