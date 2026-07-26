import requests
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
import time

from ..utils.config_manager import get_config_manager
from ..utils.logger import get_logger

logger = get_logger('AIClient')

class AIClient(ABC):
    """AI客户端基类"""
    
    def __init__(self):
        self.config = get_config_manager().get_ai_config()
        self.api_endpoint = self.config.get('api_endpoint')
        self.api_key = self.config.get('api_key')
        self.model = self.config.get('model', 'gpt-3.5-turbo')
        self.max_tokens = self.config.get('max_tokens', 500)
        self.temperature = self.config.get('temperature', 0.7)
        self.timeout = self.config.get('request_timeout', 30)
        self.max_retries = self.config.get('max_retries', 3)
        
        self._request_count = 0
        self._last_request_time = None
        self._rate_limit_remaining = None
        self._rate_limit_reset = None
    
    @abstractmethod
    def chat_completion(self, messages: List[Dict[str, str]], 
                       **kwargs) -> Dict[str, Any]:
        """发送聊天完成请求"""
        pass
    
    @abstractmethod
    def analyze_email(self, subject: str, body: str,
                     sender: str = "") -> Dict[str, Any]:
        """分析邮件内容"""
        pass
    
    @abstractmethod
    def generate_reply(self, subject: str, body: str,
                      sender: str, context: str = "") -> str:
        """生成回复内容"""
        pass
    
    def _make_request(self, endpoint: str, data: Dict[str, Any],
                     headers: Dict[str, str] = None) -> Dict[str, Any]:
        """发送HTTP请求"""
        if headers is None:
            headers = {}
        
        headers.update({
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        })
        
        for attempt in range(self.max_retries):
            try:
                # 检查速率限制
                self._check_rate_limit()
                
                response = requests.post(
                    endpoint,
                    headers=headers,
                    json=data,
                    timeout=self.timeout
                )
                
                # 更新速率限制信息
                self._update_rate_limit(response.headers)
                
                if response.status_code == 200:
                    self._request_count += 1
                    self._last_request_time = datetime.now()
                    return response.json()
                elif response.status_code == 429:
                    # 速率限制，等待后重试
                    retry_after = int(response.headers.get('Retry-After', 60))
                    logger.warning(f"速率限制，等待 {retry_after} 秒后重试")
                    time.sleep(retry_after)
                    continue
                else:
                    logger.error(f"API请求失败: {response.status_code} - {response.text}")
                    if attempt == self.max_retries - 1:
                        raise Exception(f"API请求失败: {response.status_code}")
                    
            except requests.exceptions.Timeout:
                logger.warning(f"请求超时，第 {attempt + 1} 次重试")
                if attempt == self.max_retries - 1:
                    raise Exception("请求超时")
            except requests.exceptions.RequestException as e:
                logger.error(f"请求异常: {e}")
                if attempt == self.max_retries - 1:
                    raise
        
        raise Exception("请求失败，已达到最大重试次数")
    
    def _check_rate_limit(self):
        """检查速率限制"""
        if self._rate_limit_remaining is not None and self._rate_limit_remaining <= 0:
            if self._rate_limit_reset:
                wait_time = (self._rate_limit_reset - datetime.now()).total_seconds()
                if wait_time > 0:
                    logger.info(f"等待速率限制重置: {wait_time} 秒")
                    time.sleep(wait_time)
    
    def _update_rate_limit(self, headers: Dict[str, str]):
        """更新速率限制信息"""
        remaining = headers.get('X-RateLimit-Remaining')
        reset = headers.get('X-RateLimit-Reset')
        
        if remaining:
            self._rate_limit_remaining = int(remaining)
        if reset:
            self._rate_limit_reset = datetime.fromtimestamp(int(reset))
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """获取使用统计"""
        return {
            'request_count': self._request_count,
            'last_request_time': self._last_request_time.isoformat() if self._last_request_time else None,
            'rate_limit_remaining': self._rate_limit_remaining
        }
    
    def test_connection(self) -> bool:
        """测试AI服务连接"""
        try:
            response = self.chat_completion([
                {"role": "user", "content": "Hello"}
            ])
            return True
        except Exception as e:
            logger.error(f"AI服务连接测试失败: {e}")
            return False