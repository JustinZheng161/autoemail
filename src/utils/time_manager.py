from datetime import datetime, time, timedelta
from typing import List, Dict, Tuple, Optional
from .config_manager import get_config_manager
from .logger import get_logger

logger = get_logger('TimeManager')

class TimeManager:
    """时间管理器，处理工作时间和休息时间逻辑"""
    
    def __init__(self):
        self.config = get_config_manager().get_time_config()
        self._last_reply_time: Dict[str, datetime] = {}
        self._reply_count_cache: Dict[str, int] = {}
        self._cache_reset_time: Optional[datetime] = None
    
    def is_working_time(self, dt: datetime = None) -> bool:
        """检查当前是否在工作时间内"""
        if dt is None:
            dt = datetime.now()
        
        # 检查是否是工作日
        working_days = self.config.get('working_days', [1, 2, 3, 4, 5])
        if dt.isoweekday() not in working_days:
            return False
        
        # 检查是否在工作时间范围内
        working_hours = self.config.get('working_hours', {})
        start_time = self._parse_time(working_hours.get('start', '09:00'))
        end_time = self._parse_time(working_hours.get('end', '18:00'))
        
        current_time = dt.time()
        if not (start_time <= current_time <= end_time):
            return False
        
        # 检查是否在休息时间
        if self._is_rest_time(dt):
            return False
        
        return True
    
    def _is_rest_time(self, dt: datetime) -> bool:
        """检查是否在休息时间内"""
        rest_periods = self.config.get('rest_periods', [])
        current_time = dt.time()
        
        for period in rest_periods:
            start = self._parse_time(period['start'])
            end = self._parse_time(period['end'])
            
            # 处理跨午夜的休息时间
            if start > end:
                if current_time >= start or current_time <= end:
                    return True
            else:
                if start <= current_time <= end:
                    return True
        
        return False
    
    def _parse_time(self, time_str: str) -> time:
        """解析时间字符串"""
        parts = time_str.split(':')
        return time(int(parts[0]), int(parts[1]))
    
    def get_next_working_time(self, dt: datetime = None) -> datetime:
        """获取下一个工作时间点"""
        if dt is None:
            dt = datetime.now()
        
        # 如果当前是工作时间，返回当前时间
        if self.is_working_time(dt):
            return dt
        
        # 向前搜索最多7天
        for i in range(7):
            check_date = dt + timedelta(days=i)
            working_hours = self.config.get('working_hours', {})
            start_time = self._parse_time(working_hours.get('start', '09:00'))
            
            check_datetime = datetime.combine(check_date.date(), start_time)
            
            if self.is_working_time(check_datetime):
                return check_datetime
        
        # 默认返回明天的工作开始时间
        return dt + timedelta(days=1)
    
    def calculate_reply_delay(self, sender: str) -> timedelta:
        """计算回复延迟时间"""
        base_delay = self.config.get('auto_reply_delay_minutes', 5)
        
        # 获取该发件人的上次回复时间
        last_reply = self._last_reply_time.get(sender)
        if last_reply:
            elapsed = datetime.now() - last_reply
            # 如果距离上次回复时间较短，增加延迟
            if elapsed < timedelta(minutes=30):
                return timedelta(minutes=base_delay + 5)
        
        return timedelta(minutes=base_delay)
    
    def can_send_reply(self, sender: str) -> Tuple[bool, Optional[str]]:
        """检查是否可以发送回复"""
        # 检查是否在工作时间
        if not self.is_working_time():
            next_working = self.get_next_working_time()
            return False, f"当前不在工作时间，将在 {next_working.strftime('%Y-%m-%d %H:%M')} 后回复"
        
        # 检查每小时回复限制
        max_per_hour = self.config.get('max_reply_per_hour', 20)
        recent_replies = self._count_recent_replies(timedelta(hours=1))
        
        if recent_replies >= max_per_hour:
            return False, f"已达到每小时回复上限({max_per_hour})"
        
        return True, None
    
    def _count_recent_replies(self, period: timedelta) -> int:
        """统计最近一段时间内的回复数量"""
        now = datetime.now()
        
        # 每小时重置缓存
        if self._cache_reset_time is None or (now - self._cache_reset_time) > timedelta(hours=1):
            self._reply_count_cache.clear()
            self._cache_reset_time = now
        
        # 统计所有发件人的回复数量
        total = 0
        for sender, count in self._reply_count_cache.items():
            total += count
        
        return total
    
    def record_reply(self, sender: str):
        """记录一次回复"""
        self._last_reply_time[sender] = datetime.now()
        self._reply_count_cache[sender] = self._reply_count_cache.get(sender, 0) + 1
    
    def update_last_reply_time(self, sender: str):
        """更新最后回复时间"""
        self._last_reply_time[sender] = datetime.now()
    
    def get_working_hours_info(self) -> Dict[str, any]:
        """获取工作时间信息"""
        return {
            'working_hours': self.config.get('working_hours'),
            'working_days': self.config.get('working_days'),
            'rest_periods': self.config.get('rest_periods'),
            'is_working_time': self.is_working_time(),
            'next_working_time': self.get_next_working_time().isoformat() if not self.is_working_time() else None
        }
    
    def format_time_until_working(self) -> str:
        """格式化距离下次工作时间的描述"""
        if self.is_working_time():
            return "当前是工作时间"
        
        next_time = self.get_next_working_time()
        delta = next_time - datetime.now()
        
        hours = int(delta.total_seconds() // 3600)
        minutes = int((delta.total_seconds() % 3600) // 60)
        
        if hours > 24:
            days = hours // 24
            hours = hours % 24
            return f"距离下次工作时间还有 {days}天 {hours}小时"
        elif hours > 0:
            return f"距离下次工作时间还有 {hours}小时 {minutes}分钟"
        else:
            return f"距离下次工作时间还有 {minutes}分钟"

# 全局时间管理器实例
_time_manager: Optional[TimeManager] = None

def get_time_manager() -> TimeManager:
    """获取时间管理器实例"""
    global _time_manager
    if _time_manager is None:
        _time_manager = TimeManager()
    return _time_manager