import sys
import os
import argparse
import signal
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.email_manager import get_email_manager
from src.ai_service import get_ai_service
from src.reporting import get_report_generator
from src.utils.config_manager import get_config_manager
from src.utils.logger import get_logger

logger = get_logger('Main')

class EmailManagerApp:
    """邮件管理器应用主类"""
    
    def __init__(self):
        self.email_manager = get_email_manager()
        self.ai_service = get_ai_service()
        self.report_generator = get_report_generator()
        self.config = get_config_manager()
        
        self._running = False
        
        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info("收到停止信号，正在关闭...")
        self.stop()
        sys.exit(0)
    
    def start(self, auto_process: bool = True):
        """启动应用"""
        logger.info("="*50)
        logger.info("邮件管理器启动")
        logger.info("="*50)
        
        self._running = True
        
        # 显示配置信息
        self._show_config()
        
        # 启动邮件管理器
        self.email_manager.start(auto_process=auto_process)
        
        logger.info("邮件管理器已启动，等待处理邮件...")
        logger.info("按 Ctrl+C 停止程序")
        
        # 主循环
        try:
            while self._running:
                import time
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def stop(self):
        """停止应用"""
        logger.info("正在停止邮件管理器...")
        self._running = False
        self.email_manager.stop()
        logger.info("邮件管理器已停止")
    
    def _show_config(self):
        """显示配置信息"""
        email_config = self.config.get_email_config()
        ai_config = self.config.get_ai_config()
        time_config = self.config.get_time_config()
        
        logger.info(f"邮箱服务器: {email_config.get('imap_server')}")
        logger.info(f"AI模型: {ai_config.get('model')}")
        logger.info(f"工作时间: {time_config.get('working_hours', {}).get('start')} - {time_config.get('working_hours', {}).get('end')}")
        logger.info(f"AI服务状态: {'启用' if self.ai_service.is_enabled else '禁用'}")
    
    def check_emails(self):
        """手动检查邮件"""
        logger.info("手动检查新邮件...")
        emails = self.email_manager.check_new_emails()
        logger.info(f"发现 {len(emails)} 封新邮件")
        return emails
    
    def process_emails(self):
        """处理邮件（分析+回复）"""
        logger.info("开始处理邮件...")
        results = self.ai_service.batch_process_emails()
        
        success_count = sum(1 for r in results if r.get('success'))
        logger.info(f"处理完成: {success_count}/{len(results)} 成功")
        
        return results
    
    def generate_report(self, report_type: str = 'daily'):
        """生成报告"""
        logger.info(f"生成{report_type}报告...")
        
        if report_type == 'daily':
            report = self.report_generator.generate_daily_report()
        elif report_type == 'weekly':
            report = self.report_generator.generate_weekly_report()
        elif report_type == 'monthly':
            report = self.report_generator.generate_monthly_report()
        else:
            report = self.report_generator.generate_daily_report()
        
        # 格式化报告
        text_report = self.report_generator.format_report_text(report)
        print("\n" + text_report)
        
        return report
    
    def search_emails(self, keyword: str):
        """搜索邮件"""
        logger.info(f"搜索邮件: {keyword}")
        results = self.email_manager.search_emails(keyword)
        logger.info(f"找到 {len(results)} 封邮件")
        return results
    
    def get_statistics(self):
        """获取统计信息"""
        stats = self.email_manager.get_statistics()
        return stats
    
    def test_connections(self):
        """测试连接"""
        logger.info("测试邮件连接...")
        email_status = self.email_manager.test_connections()
        
        logger.info("测试AI服务连接...")
        ai_status = self.ai_service.test_connection()
        
        return {
            'email_imap': email_status.get('imap', False),
            'email_smtp': email_status.get('smtp', False),
            'ai_service': ai_status
        }
    
    def interactive_mode(self):
        """交互模式"""
        print("\n" + "="*50)
        print("邮件管理器 - 交互模式")
        print("="*50)
        print("\n可用命令:")
        print("  1. check    - 检查新邮件")
        print("  2. process  - 处理邮件")
        print("  3. report   - 生成报告")
        print("  4. search   - 搜索邮件")
        print("  5. stats    - 查看统计")
        print("  6. test     - 测试连接")
        print("  7. config   - 显示配置")
        print("  8. start    - 启动自动处理")
        print("  9. stop     - 停止自动处理")
        print("  10. quit    - 退出程序")
        print("")
        
        while True:
            try:
                # 检查是否在交互式终端
                if not sys.stdin.isatty():
                    logger.warning("非交互式终端，退出交互模式")
                    break
                
                command = input("\n请输入命令: ").strip().lower()
                
                if command in ['check', '1']:
                    self.check_emails()
                elif command in ['process', '2']:
                    self.process_emails()
                elif command in ['report', '3']:
                    report_type = input("报告类型 (daily/weekly/monthly): ").strip()
                    if not report_type:
                        report_type = 'daily'
                    self.generate_report(report_type)
                elif command in ['search', '4']:
                    keyword = input("搜索关键词: ").strip()
                    if keyword:
                        self.search_emails(keyword)
                elif command in ['stats', '5']:
                    stats = self.get_statistics()
                    print(f"\n统计信息: {stats}")
                elif command in ['test', '6']:
                    results = self.test_connections()
                    print(f"\n连接测试结果: {results}")
                elif command in ['config', '7']:
                    self._show_config()
                    validation = self.config.validate()
                    if validation['warnings']:
                        print("\n配置警告:")
                        for warning in validation['warnings']:
                            print(f"  - {warning}")
                elif command in ['start', '8']:
                    self.email_manager.start(auto_process=True)
                    print("自动处理已启动")
                elif command in ['stop', '9']:
                    self.email_manager.stop()
                    print("自动处理已停止")
                elif command in ['quit', 'exit', 'q', '10']:
                    self.stop()
                    break
                else:
                    print("未知命令，请重试")
                    
            except EOFError:
                print("\n检测到输入结束，退出程序")
                self.stop()
                break
            except KeyboardInterrupt:
                print("\n程序已停止")
                self.stop()
                break
            except Exception as e:
                logger.error(f"命令执行失败: {e}")
                print(f"错误: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='自动化邮件管理程序')
    
    parser.add_argument('--mode', choices=['auto', 'interactive', 'check', 'process', 'report'],
                       default='interactive',
                       help='运行模式: auto(自动处理), interactive(交互模式), check(检查邮件), process(处理邮件), report(生成报告)')
    
    parser.add_argument('--report-type', choices=['daily', 'weekly', 'monthly'],
                       default='daily',
                       help='报告类型')
    
    parser.add_argument('--search', type=str,
                       help='搜索关键词')
    
    parser.add_argument('--test', action='store_true',
                       help='测试连接')
    
    parser.add_argument('--no-ai', action='store_true',
                       help='禁用AI服务')
    
    args = parser.parse_args()
    
    # 创建应用实例
    app = EmailManagerApp()
    
    # 禁用AI服务
    if args.no_ai:
        app.ai_service.disable()
    
    # 根据模式运行
    if args.test:
        results = app.test_connections()
        print(f"连接测试结果: {results}")
    elif args.search:
        results = app.search_emails(args.search)
        print(f"搜索结果: {len(results)} 封邮件")
        for email in results[:10]:
            print(f"  - {email.get('subject', '无主题')} (来自: {email.get('sender', '未知')})")
    elif args.mode == 'auto':
        app.start(auto_process=True)
    elif args.mode == 'interactive':
        app.interactive_mode()
    elif args.mode == 'check':
        app.check_emails()
    elif args.mode == 'process':
        app.process_emails()
    elif args.mode == 'report':
        app.generate_report(args.report_type)


if __name__ == '__main__':
    main()