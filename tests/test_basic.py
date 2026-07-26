"""
基本功能测试
"""

import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_config():
    """测试配置管理"""
    from src.utils.config_manager import get_config_manager
    
    config = get_config_manager()
    assert config is not None
    assert config.get('email') is not None
    assert config.get('ai') is not None
    print("✓ 配置管理测试通过")
    return True

def test_database():
    """测试数据库"""
    from src.utils.database import get_database
    
    db = get_database()
    assert db is not None
    
    # 测试获取邮件列表
    emails = db.get_emails(limit=10)
    assert isinstance(emails, list)
    print("✓ 数据库测试通过")
    return True

def test_time_manager():
    """测试时间管理"""
    from src.utils.time_manager import get_time_manager
    
    tm = get_time_manager()
    assert tm is not None
    
    # 测试工作时间判断
    is_working = tm.is_working_time()
    assert isinstance(is_working, bool)
    
    # 获取工作时间信息
    info = tm.get_working_hours_info()
    assert 'working_hours' in info
    print("✓ 时间管理测试通过")
    return True

def test_email_classifier():
    """测试邮件分类"""
    from src.email_manager import EmailClassifier
    
    classifier = EmailClassifier()
    assert classifier is not None
    
    # 测试分类
    result = classifier.classify(
        subject="紧急：项目进度报告",
        body="请尽快提交本周的项目进度报告。",
        sender="test@example.com"
    )
    
    assert 'category' in result
    assert 'priority' in result
    print("✓ 邮件分类测试通过")
    return True

def test_report_generator():
    """测试报告生成"""
    from src.reporting import get_report_generator
    
    rg = get_report_generator()
    assert rg is not None
    
    # 生成日报
    report = rg.generate_daily_report()
    assert report is not None
    assert report.get('report_type') == 'daily'
    
    # 格式化报告
    text = rg.format_report_text(report)
    assert isinstance(text, str)
    assert len(text) > 0
    print("✓ 报告生成测试通过")
    return True

def test_email_manager():
    """测试邮件管理器"""
    from src.email_manager import get_email_manager
    
    em = get_email_manager()
    assert em is not None
    
    # 测试获取统计信息
    stats = em.get_statistics()
    assert 'total' in stats
    print("✓ 邮件管理器测试通过")
    return True

def main():
    """运行所有测试"""
    print("="*50)
    print("运行基本功能测试")
    print("="*50)
    print()
    
    tests = [
        test_config,
        test_database,
        test_time_manager,
        test_email_classifier,
        test_report_generator,
        test_email_manager
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} 失败: {e}")
            failed += 1
    
    print()
    print("="*50)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    print("="*50)
    
    return failed == 0

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)