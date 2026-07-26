from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json

from ..utils.config_manager import get_config_manager
from ..utils.logger import get_logger
from ..utils.database import get_database

logger = get_logger('ReportGenerator')

class ReportGenerator:
    """报告生成器"""
    
    def __init__(self):
        self.config = get_config_manager().get_reporting_config()
        self.db = get_database()
    
    def generate_daily_report(self, date: datetime = None) -> Dict[str, Any]:
        """生成日报"""
        if date is None:
            date = datetime.now()
        
        start_date = date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=1)
        
        report = {
            'report_type': 'daily',
            'date': date.strftime('%Y-%m-%d'),
            'generated_at': datetime.now().isoformat(),
            'statistics': self._get_statistics(start_date, end_date),
            'top_senders': self._get_top_senders(start_date, end_date),
            'category_distribution': self._get_category_distribution(start_date, end_date),
            'priority_distribution': self._get_priority_distribution(start_date, end_date),
            'processing_summary': self._get_processing_summary(start_date, end_date),
            'ai_usage': self._get_ai_usage_stats(start_date, end_date),
            'key_emails': self._get_key_emails(start_date, end_date)
        }
        
        logger.info(f"日报生成完成: {date.strftime('%Y-%m-%d')}")
        return report
    
    def generate_weekly_report(self, end_date: datetime = None) -> Dict[str, Any]:
        """生成周报"""
        if end_date is None:
            end_date = datetime.now()
        
        start_date = end_date - timedelta(days=7)
        
        report = {
            'report_type': 'weekly',
            'period': f"{start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}",
            'generated_at': datetime.now().isoformat(),
            'statistics': self._get_statistics(start_date, end_date),
            'daily_breakdown': self._get_daily_breakdown(start_date, end_date),
            'top_senders': self._get_top_senders(start_date, end_date, limit=10),
            'category_trends': self._get_category_trends(start_date, end_date),
            'response_time_stats': self._get_response_time_stats(start_date, end_date),
            'ai_performance': self._get_ai_performance(start_date, end_date),
            'recommendations': self._generate_recommendations(start_date, end_date)
        }
        
        logger.info(f"周报生成完成: {start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}")
        return report
    
    def generate_monthly_report(self, year: int = None, month: int = None) -> Dict[str, Any]:
        """生成月报"""
        now = datetime.now()
        if year is None:
            year = now.year
        if month is None:
            month = now.month
        
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        report = {
            'report_type': 'monthly',
            'period': f"{year}年{month}月",
            'generated_at': datetime.now().isoformat(),
            'statistics': self._get_statistics(start_date, end_date),
            'weekly_breakdown': self._get_weekly_breakdown(start_date, end_date),
            'top_senders': self._get_top_senders(start_date, end_date, limit=15),
            'category_analysis': self._get_category_analysis(start_date, end_date),
            'response_efficiency': self._get_response_efficiency(start_date, end_date),
            'ai_insights': self._get_ai_insights(start_date, end_date),
            'month_over_month': self._get_month_over_month_comparison(year, month)
        }
        
        logger.info(f"月报生成完成: {year}年{month}月")
        return report
    
    def generate_custom_report(self, start_date: datetime, end_date: datetime,
                              report_sections: List[str] = None) -> Dict[str, Any]:
        """生成自定义报告"""
        if report_sections is None:
            report_sections = ['statistics', 'senders', 'categories', 'processing']
        
        report = {
            'report_type': 'custom',
            'period': f"{start_date.strftime('%Y-%m-%d')} 至 {end_date.strftime('%Y-%m-%d')}",
            'generated_at': datetime.now().isoformat()
        }
        
        if 'statistics' in report_sections:
            report['statistics'] = self._get_statistics(start_date, end_date)
        
        if 'senders' in report_sections:
            report['top_senders'] = self._get_top_senders(start_date, end_date)
        
        if 'categories' in report_sections:
            report['category_distribution'] = self._get_category_distribution(start_date, end_date)
        
        if 'processing' in report_sections:
            report['processing_summary'] = self._get_processing_summary(start_date, end_date)
        
        if 'ai' in report_sections:
            report['ai_usage'] = self._get_ai_usage_stats(start_date, end_date)
        
        logger.info(f"自定义报告生成完成")
        return report
    
    def _get_statistics(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """获取统计数据"""
        stats = self.db.get_email_stats(start_date, end_date)
        
        # 计算处理率
        total = stats.get('total', 0)
        processed = stats.get('by_status', {}).get('processed', 0) + \
                   stats.get('by_status', {}).get('replied', 0)
        
        stats['processing_rate'] = (processed / total * 100) if total > 0 else 0
        
        return stats
    
    def _get_top_senders(self, start_date: datetime, end_date: datetime,
                        limit: int = 5) -> List[Dict[str, Any]]:
        """获取最活跃的发件人"""
        # 这里简化处理，实际应该从数据库查询
        emails = self.db.get_emails(
            filters={},
            limit=1000
        )
        
        sender_count = {}
        for email in emails:
            sender = email.get('sender', 'unknown')
            sender_count[sender] = sender_count.get(sender, 0) + 1
        
        # 排序并返回前N个
        sorted_senders = sorted(sender_count.items(), key=lambda x: x[1], reverse=True)
        return [{'sender': s, 'count': c} for s, c in sorted_senders[:limit]]
    
    def _get_category_distribution(self, start_date: datetime,
                                  end_date: datetime) -> Dict[str, int]:
        """获取分类分布"""
        stats = self.db.get_email_stats(start_date, end_date)
        return stats.get('by_category', {})
    
    def _get_priority_distribution(self, start_date: datetime,
                                  end_date: datetime) -> Dict[str, int]:
        """获取优先级分布"""
        stats = self.db.get_email_stats(start_date, end_date)
        return stats.get('by_priority', {})
    
    def _get_processing_summary(self, start_date: datetime,
                               end_date: datetime) -> Dict[str, Any]:
        """获取处理摘要"""
        emails = self.db.get_emails(limit=1000)
        
        total = len(emails)
        unread = sum(1 for e in emails if e.get('status') == 'unread')
        processed = sum(1 for e in emails if e.get('status') in ['processed', 'replied'])
        replied = sum(1 for e in emails if e.get('status') == 'replied')
        
        return {
            'total': total,
            'unread': unread,
            'processed': processed,
            'replied': replied,
            'pending': total - processed
        }
    
    def _get_ai_usage_stats(self, start_date: datetime,
                           end_date: datetime) -> Dict[str, Any]:
        """获取AI使用统计"""
        # 简化处理
        return {
            'total_requests': 0,
            'analysis_count': 0,
            'reply_generation_count': 0,
            'average_response_time': 0
        }
    
    def _get_key_emails(self, start_date: datetime,
                       end_date: datetime) -> List[Dict[str, Any]]:
        """获取重要邮件"""
        emails = self.db.get_emails(
            filters={'priority': 'high'},
            limit=10
        )
        
        return [{
            'id': e.get('id'),
            'subject': e.get('subject'),
            'sender': e.get('sender'),
            'received_at': e.get('received_at'),
            'status': e.get('status')
        } for e in emails]
    
    def _get_daily_breakdown(self, start_date: datetime,
                            end_date: datetime) -> List[Dict[str, Any]]:
        """获取每日明细"""
        breakdown = []
        current = start_date
        
        while current < end_date:
            day_start = current.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            stats = self._get_statistics(day_start, day_end)
            breakdown.append({
                'date': current.strftime('%Y-%m-%d'),
                'total': stats.get('total', 0),
                'processed': stats.get('by_status', {}).get('processed', 0)
            })
            
            current += timedelta(days=1)
        
        return breakdown
    
    def _get_category_trends(self, start_date: datetime,
                            end_date: datetime) -> Dict[str, List]:
        """获取分类趋势"""
        # 简化处理
        return {}
    
    def _get_response_time_stats(self, start_date: datetime,
                                end_date: datetime) -> Dict[str, Any]:
        """获取响应时间统计"""
        return {
            'average_response_hours': 0,
            'fastest_response_hours': 0,
            'slowest_response_hours': 0
        }
    
    def _get_ai_performance(self, start_date: datetime,
                           end_date: datetime) -> Dict[str, Any]:
        """获取AI性能统计"""
        return {
            'accuracy_rate': 0,
            'user_satisfaction': 0,
            'automation_rate': 0
        }
    
    def _generate_recommendations(self, start_date: datetime,
                                 end_date: datetime) -> List[str]:
        """生成建议"""
        recommendations = []
        
        stats = self._get_statistics(start_date, end_date)
        
        if stats.get('by_status', {}).get('unread', 0) > 50:
            recommendations.append("有大量未读邮件积压，建议增加处理频率")
        
        if stats.get('processing_rate', 0) < 50:
            recommendations.append("邮件处理率较低，建议启用自动回复功能")
        
        return recommendations
    
    def _get_weekly_breakdown(self, start_date: datetime,
                             end_date: datetime) -> List[Dict[str, Any]]:
        """获取每周明细"""
        breakdown = []
        current = start_date
        
        while current < end_date:
            week_end = min(current + timedelta(days=7), end_date)
            stats = self._get_statistics(current, week_end)
            
            breakdown.append({
                'week_start': current.strftime('%Y-%m-%d'),
                'week_end': week_end.strftime('%Y-%m-%d'),
                'total': stats.get('total', 0),
                'processed': stats.get('by_status', {}).get('processed', 0)
            })
            
            current = week_end
        
        return breakdown
    
    def _get_category_analysis(self, start_date: datetime,
                              end_date: datetime) -> Dict[str, Any]:
        """获取分类分析"""
        distribution = self._get_category_distribution(start_date, end_date)
        
        total = sum(distribution.values())
        analysis = {}
        
        for category, count in distribution.items():
            analysis[category] = {
                'count': count,
                'percentage': (count / total * 100) if total > 0 else 0
            }
        
        return analysis
    
    def _get_response_efficiency(self, start_date: datetime,
                                end_date: datetime) -> Dict[str, Any]:
        """获取响应效率"""
        return {
            'same_day_response_rate': 0,
            'within_24h_response_rate': 0,
            'average_response_time_hours': 0
        }
    
    def _get_ai_insights(self, start_date: datetime,
                        end_date: datetime) -> Dict[str, Any]:
        """获取AI洞察"""
        return {
            'common_topics': [],
            'sentiment_distribution': {},
            'urgency_patterns': {}
        }
    
    def _get_month_over_month_comparison(self, year: int, month: int) -> Dict[str, Any]:
        """获取月度对比"""
        # 计算上个月
        if month == 1:
            prev_year, prev_month = year - 1, 12
        else:
            prev_year, prev_month = year, month - 1
        
        current_stats = self._get_statistics(
            datetime(year, month, 1),
            datetime(year, month + 1, 1) if month < 12 else datetime(year + 1, 1, 1)
        )
        
        prev_stats = self._get_statistics(
            datetime(prev_year, prev_month, 1),
            datetime(prev_year, prev_month + 1, 1) if prev_month < 12 else datetime(prev_year + 1, 1, 1)
        )
        
        current_total = current_stats.get('total', 0)
        prev_total = prev_stats.get('total', 0)
        
        growth_rate = ((current_total - prev_total) / prev_total * 100) if prev_total > 0 else 0
        
        return {
            'current_month': current_total,
            'previous_month': prev_total,
            'growth_rate': growth_rate
        }
    
    def format_report_text(self, report: Dict[str, Any]) -> str:
        """格式化报告为文本"""
        report_type = report.get('report_type', 'unknown')
        period = report.get('period', report.get('date', ''))
        
        lines = [
            f"{'='*50}",
            f"邮件处理报告 - {report_type.upper()}",
            f"时间范围: {period}",
            f"生成时间: {report.get('generated_at', '')}",
            f"{'='*50}",
            ""
        ]
        
        # 统计信息
        stats = report.get('statistics', {})
        if stats:
            lines.append("【统计概览】")
            lines.append(f"  总邮件数: {stats.get('total', 0)}")
            lines.append(f"  处理率: {stats.get('processing_rate', 0):.1f}%")
            
            by_status = stats.get('by_status', {})
            for status, count in by_status.items():
                lines.append(f"  {status}: {count}")
            lines.append("")
        
        # 分类分布
        categories = report.get('category_distribution', {})
        if categories:
            lines.append("【分类分布】")
            for category, count in categories.items():
                lines.append(f"  {category}: {count}")
            lines.append("")
        
        # 重要邮件
        key_emails = report.get('key_emails', [])
        if key_emails:
            lines.append("【重要邮件】")
            for email in key_emails[:5]:
                lines.append(f"  - {email.get('subject', '无主题')} (来自: {email.get('sender', '未知')})")
            lines.append("")
        
        # 建议
        recommendations = report.get('recommendations', [])
        if recommendations:
            lines.append("【改进建议】")
            for i, rec in enumerate(recommendations, 1):
                lines.append(f"  {i}. {rec}")
        
        return '\n'.join(lines)
    
    def format_report_html(self, report: Dict[str, Any]) -> str:
        """格式化报告为HTML"""
        report_type = report.get('report_type', 'unknown')
        period = report.get('period', report.get('date', ''))
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>邮件处理报告 - {report_type}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        h2 {{ color: #666; border-bottom: 1px solid #ddd; padding-bottom: 5px; }}
        .stat-box {{ background: #f5f5f5; padding: 10px; margin: 10px 0; border-radius: 5px; }}
        .stat-value {{ font-size: 24px; font-weight: bold; color: #2196F3; }}
        table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #2196F3; color: white; }}
        tr:nth-child(even) {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <h1>邮件处理报告</h1>
    <p><strong>报告类型:</strong> {report_type}</p>
    <p><strong>时间范围:</strong> {period}</p>
    <p><strong>生成时间:</strong> {report.get('generated_at', '')}</p>
    
    <h2>统计概览</h2>
    <div class="stat-box">
        <div class="stat-value">{report.get('statistics', {}).get('total', 0)}</div>
        <div>总邮件数</div>
    </div>
    
    <h2>分类分布</h2>
    <table>
        <tr><th>分类</th><th>数量</th></tr>
"""
        
        for category, count in report.get('category_distribution', {}).items():
            html += f"        <tr><td>{category}</td><td>{count}</td></tr>\n"
        
        html += """
    </table>
    
    <h2>重要邮件</h2>
    <table>
        <tr><th>主题</th><th>发件人</th><th>时间</th></tr>
"""
        
        for email in report.get('key_emails', [])[:10]:
            html += f"        <tr><td>{email.get('subject', '')}</td><td>{email.get('sender', '')}</td><td>{email.get('received_at', '')}</td></tr>\n"
        
        html += """
    </table>
</body>
</html>
"""
        return html

# 全局报告生成器实例
_report_generator: Optional[ReportGenerator] = None

def get_report_generator() -> ReportGenerator:
    """获取报告生成器实例"""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator