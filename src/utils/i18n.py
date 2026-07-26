"""
国际化模块 - 多语言支持
"""

from typing import Dict, Any, Optional
from .config_manager import get_config_manager
from .logger import get_logger

logger = get_logger('I18n')

# 支持的语言
SUPPORTED_LANGUAGES = {
    'zh_CN': '简体中文',
    'zh_TW': '繁體中文',
    'en': 'English',
    'ja': '日本語',
    'ko': '한국어'
}

# 语言包
LANGUAGE_PACKS = {
    'zh_CN': {
        # 通用
        'app_name': '邮件管理器',
        'success': '成功',
        'error': '错误',
        'warning': '警告',
        'info': '信息',
        
        # 问候语
        'greeting_morning': '早上好',
        'greeting_noon': '中午好',
        'greeting_afternoon': '下午好',
        'greeting_evening': '晚上好',
        
        # 结束语
        'closing_best_regards': '此致\n敬礼',
        'closing_sincerely': '顺祝商祺',
        'closing_warm_regards': '祝好',
        'closing_thanks': '谢谢',
        'closing_cheers': '祝一切顺利',
        
        # 邮件相关
        'email_received': '收到邮件',
        'email_sent': '邮件已发送',
        'email_replied': '已回复',
        'email_forwarded': '已转发',
        'email_deleted': '已删除',
        'email_archived': '已归档',
        
        # 状态
        'status_unread': '未读',
        'status_read': '已读',
        'status_processed': '已处理',
        'status_replied': '已回复',
        'status_pending': '待处理',
        
        # 优先级
        'priority_high': '高',
        'priority_normal': '普通',
        'priority_low': '低',
        
        # 分类
        'category_urgent': '紧急',
        'category_work': '工作',
        'category_finance': '财务',
        'category_notification': '通知',
        'category_marketing': '营销',
        'category_support': '支持',
        'category_personal': '个人',
        'category_general': '一般',
        
        # 时间
        'time_today': '今天',
        'time_yesterday': '昨天',
        'time_this_week': '本周',
        'time_last_week': '上周',
        'time_this_month': '本月',
        
        # 工作时间
        'working_time': '工作时间',
        'rest_time': '休息时间',
        'next_working_time': '下次工作时间',
        
        # 报告
        'report_daily': '日报',
        'report_weekly': '周报',
        'report_monthly': '月报',
        'report_generated': '报告已生成',
        
        # 命令
        'cmd_check': '检查新邮件',
        'cmd_process': '处理邮件',
        'cmd_report': '生成报告',
        'cmd_search': '搜索邮件',
        'cmd_stats': '查看统计',
        'cmd_test': '测试连接',
        'cmd_config': '显示配置',
        'cmd_start': '启动自动处理',
        'cmd_stop': '停止自动处理',
        'cmd_quit': '退出程序',
        
        # 消息
        'msg_no_email': '暂无邮件',
        'msg_processing': '处理中...',
        'msg_completed': '处理完成',
        'msg_connection_ok': '连接成功',
        'msg_connection_failed': '连接失败',
        'msg_config_warning': '配置警告',
        'msg_enter_command': '请输入命令',
        'msg_enter_keyword': '请输入关键词',
        'msg_report_type': '报告类型',
        
        # 回复模板
        'reply_received': '已收到您的邮件',
        'reply_will_process': '会尽快处理',
        'reply_contact_if_urgent': '如有紧急事宜，请随时联系',
        'reply_thanks': '感谢您的邮件',
        'reply_regarding': '关于',
    },
    
    'en': {
        # General
        'app_name': 'Email Manager',
        'success': 'Success',
        'error': 'Error',
        'warning': 'Warning',
        'info': 'Info',
        
        # Greetings
        'greeting_morning': 'Good morning',
        'greeting_noon': 'Good afternoon',
        'greeting_afternoon': 'Good afternoon',
        'greeting_evening': 'Good evening',
        
        # Closings
        'closing_best_regards': 'Best regards',
        'closing_sincerely': 'Sincerely',
        'closing_warm_regards': 'Warm regards',
        'closing_thanks': 'Thanks',
        'closing_cheers': 'Cheers',
        
        # Email
        'email_received': 'Email received',
        'email_sent': 'Email sent',
        'email_replied': 'Replied',
        'email_forwarded': 'Forwarded',
        'email_deleted': 'Deleted',
        'email_archived': 'Archived',
        
        # Status
        'status_unread': 'Unread',
        'status_read': 'Read',
        'status_processed': 'Processed',
        'status_replied': 'Replied',
        'status_pending': 'Pending',
        
        # Priority
        'priority_high': 'High',
        'priority_normal': 'Normal',
        'priority_low': 'Low',
        
        # Categories
        'category_urgent': 'Urgent',
        'category_work': 'Work',
        'category_finance': 'Finance',
        'category_notification': 'Notification',
        'category_marketing': 'Marketing',
        'category_support': 'Support',
        'category_personal': 'Personal',
        'category_general': 'General',
        
        # Time
        'time_today': 'Today',
        'time_yesterday': 'Yesterday',
        'time_this_week': 'This week',
        'time_last_week': 'Last week',
        'time_this_month': 'This month',
        
        # Working hours
        'working_time': 'Working hours',
        'rest_time': 'Rest time',
        'next_working_time': 'Next working time',
        
        # Reports
        'report_daily': 'Daily',
        'report_weekly': 'Weekly',
        'report_monthly': 'Monthly',
        'report_generated': 'Report generated',
        
        # Commands
        'cmd_check': 'Check new emails',
        'cmd_process': 'Process emails',
        'cmd_report': 'Generate report',
        'cmd_search': 'Search emails',
        'cmd_stats': 'View statistics',
        'cmd_test': 'Test connection',
        'cmd_config': 'Show config',
        'cmd_start': 'Start auto processing',
        'cmd_stop': 'Stop auto processing',
        'cmd_quit': 'Quit',
        
        # Messages
        'msg_no_email': 'No emails',
        'msg_processing': 'Processing...',
        'msg_completed': 'Completed',
        'msg_connection_ok': 'Connection successful',
        'msg_connection_failed': 'Connection failed',
        'msg_config_warning': 'Config warning',
        'msg_enter_command': 'Enter command',
        'msg_enter_keyword': 'Enter keyword',
        'msg_report_type': 'Report type',
        
        # Reply templates
        'reply_received': 'I have received your email',
        'reply_will_process': 'will process it soon',
        'reply_contact_if_urgent': 'Please feel free to contact me if urgent',
        'reply_thanks': 'Thank you for your email',
        'reply_regarding': 'Regarding',
    },
    
    'ja': {
        # 一般
        'app_name': 'メールマネージャー',
        'success': '成功',
        'error': 'エラー',
        'warning': '警告',
        'info': '情報',
        
        # 挨拶
        'greeting_morning': 'おはようございます',
        'greeting_noon': 'こんにちは',
        'greeting_afternoon': 'こんにちは',
        'greeting_evening': 'こんばんは',
        
        # 結び
        'closing_best_regards': '敬具',
        'closing_sincerely': '敬具',
        'closing_warm_regards': 'よろしくお願いいたします',
        'closing_thanks': 'ありがとうございます',
        'closing_cheers': 'よろしく',
        
        # メール
        'email_received': 'メール受信',
        'email_sent': 'メール送信済み',
        'email_replied': '返信済み',
        'email_forwarded': '転送済み',
        'email_deleted': '削除済み',
        'email_archived': 'アーカイブ済み',
        
        # ステータス
        'status_unread': '未読',
        'status_read': '既読',
        'status_processed': '処理済み',
        'status_replied': '返信済み',
        'status_pending': '保留中',
        
        # 優先度
        'priority_high': '高',
        'priority_normal': '通常',
        'priority_low': '低',
        
        # カテゴリ
        'category_urgent': '緊急',
        'category_work': '仕事',
        'category_finance': '財務',
        'category_notification': '通知',
        'category_marketing': 'マーケティング',
        'category_support': 'サポート',
        'category_personal': '個人',
        'category_general': '一般',
        
        # 時間
        'time_today': '今日',
        'time_yesterday': '昨日',
        'time_this_week': '今週',
        'time_last_week': '先週',
        'time_this_month': '今月',
        
        # 勤務時間
        'working_time': '勤務時間',
        'rest_time': '休憩時間',
        'next_working_time': '次の勤務時間',
        
        # レポート
        'report_daily': '日報',
        'report_weekly': '週報',
        'report_monthly': '月報',
        'report_generated': 'レポート生成完了',
        
        # コマンド
        'cmd_check': '新着メール確認',
        'cmd_process': 'メール処理',
        'cmd_report': 'レポート生成',
        'cmd_search': 'メール検索',
        'cmd_stats': '統計表示',
        'cmd_test': '接続テスト',
        'cmd_config': '設定表示',
        'cmd_start': '自動処理開始',
        'cmd_stop': '自動処理停止',
        'cmd_quit': '終了',
        
        # メッセージ
        'msg_no_email': 'メールなし',
        'msg_processing': '処理中...',
        'msg_completed': '完了',
        'msg_connection_ok': '接続成功',
        'msg_connection_failed': '接続失敗',
        'msg_config_warning': '設定警告',
        'msg_enter_command': 'コマンドを入力',
        'msg_enter_keyword': 'キーワードを入力',
        'msg_report_type': 'レポートタイプ',
        
        # 返信テンプレート
        'reply_received': 'メールを受信しました',
        'reply_will_process': 'すぐに処理いたします',
        'reply_contact_if_urgent': '緊急の場合はお気軽にご連絡ください',
        'reply_thanks': 'メールありがとうございます',
        'reply_regarding': '件名',
    }
}


class I18n:
    """国际化管理器"""
    
    _instance: Optional['I18n'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.config = get_config_manager()
            self._language = self.config.get('language', 'zh_CN')
            self._custom_translations = self.config.get('custom_translations', {})
    
    @property
    def language(self) -> str:
        """获取当前语言"""
        return self._language
    
    @language.setter
    def language(self, lang: str):
        """设置语言"""
        if lang in SUPPORTED_LANGUAGES:
            self._language = lang
            self.config.update({'language': lang})
            logger.info(f"语言已切换为: {SUPPORTED_LANGUAGES[lang]}")
        else:
            logger.warning(f"不支持的语言: {lang}")
    
    def get(self, key: str, **kwargs) -> str:
        """获取翻译文本"""
        text = None
        
        # 先检查当前语言的自定义翻译
        lang_custom = self._custom_translations.get(self._language, {})
        if key in lang_custom:
            text = lang_custom[key]
        # 再检查通用自定义翻译（无语言前缀）
        elif key in self._custom_translations and isinstance(self._custom_translations[key], str):
            text = self._custom_translations[key]
        # 检查语言包
        elif key in LANGUAGE_PACKS.get(self._language, {}):
            text = LANGUAGE_PACKS[self._language][key]
        # 回退到中文
        elif key in LANGUAGE_PACKS.get('zh_CN', {}):
            text = LANGUAGE_PACKS['zh_CN'][key]
        else:
            text = key
        
        # 格式化参数
        if kwargs and text:
            try:
                text = text.format(**kwargs)
            except (KeyError, IndexError, ValueError):
                pass
        
        return text
    
    def t(self, key: str, **kwargs) -> str:
        """翻译的简写"""
        return self.get(key, **kwargs)
    
    def get_greeting(self, sender_name: str = None) -> str:
        """获取问候语"""
        from datetime import datetime
        hour = datetime.now().hour
        
        if hour < 12:
            greeting_key = 'greeting_morning'
        elif hour < 14:
            greeting_key = 'greeting_noon'
        elif hour < 18:
            greeting_key = 'greeting_afternoon'
        else:
            greeting_key = 'greeting_evening'
        
        greeting = self.get(greeting_key)
        
        if sender_name:
            greeting += f"，{sender_name}"
        
        return greeting
    
    def get_closing(self, style: str = 'best_regards') -> str:
        """获取结束语"""
        key = f'closing_{style}'
        return self.get(key)
    
    def add_custom_translation(self, key: str, text: str, lang: str = None):
        """添加自定义翻译"""
        if lang is None:
            lang = self._language
        
        if lang not in self._custom_translations:
            self._custom_translations[lang] = {}
        
        self._custom_translations[lang][key] = text
        self.config.update({'custom_translations': self._custom_translations})
    
    def get_supported_languages(self) -> Dict[str, str]:
        """获取支持的语言列表"""
        return SUPPORTED_LANGUAGES.copy()
    
    def get_current_language_name(self) -> str:
        """获取当前语言名称"""
        return SUPPORTED_LANGUAGES.get(self._language, self._language)


# 全局实例
_i18n: Optional[I18n] = None

def get_i18n() -> I18n:
    """获取国际化管理器实例"""
    global _i18n
    if _i18n is None:
        _i18n = I18n()
    return _i18n

def t(key: str, **kwargs) -> str:
    """翻译的全局简写"""
    return get_i18n().get(key, **kwargs)