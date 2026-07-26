"""
综合测试 - 边界条件和边缘案例
"""

import sys
import os
import tempfile
import json
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_config_validation():
    """测试配置验证"""
    from src.utils.config_manager import get_config_manager
    
    config = get_config_manager()
    validation = config.validate()
    
    assert 'valid' in validation
    assert 'errors' in validation
    assert 'warnings' in validation
    
    # 默认配置应该有警告
    assert len(validation['warnings']) > 0
    print(f"  配置警告: {validation['warnings']}")
    print("✓ 配置验证测试通过")
    return True


def test_database_edge_cases():
    """测试数据库边界条件"""
    from src.utils.database import get_database
    
    db = get_database()
    
    # 测试插入空数据
    try:
        email_id = db.insert_email({
            'sender': 'test@example.com',
            'subject': None,
            'body': None
        })
        assert email_id > 0
        print(f"  空数据插入成功: ID={email_id}")
    except Exception as e:
        print(f"  空数据插入失败: {e}")
    
    # 测试更新不存在的邮件
    result = db.update_email(99999, {'status': 'read'})
    assert result == False
    print("  更新不存在的邮件返回False")
    
    # 测试获取不存在的邮件
    email = db.get_email(99999)
    assert email is None
    print("  获取不存在的邮件返回None")
    
    # 测试SQL注入防护
    result = db.update_email(1, {"'; DROP TABLE emails; --": "hack"})
    assert result == False
    print("  SQL注入防护有效")
    
    # 测试搜索空关键词
    results = db.search_emails("")
    assert isinstance(results, list)
    print(f"  空关键词搜索返回: {len(results)} 条")
    
    # 测试统计
    stats = db.get_email_stats()
    assert 'total' in stats
    assert 'by_status' in stats
    print(f"  统计数据: {stats['total']} 封邮件")
    
    print("✓ 数据库边界条件测试通过")
    return True


def test_time_manager_edge_cases():
    """测试时间管理器边界条件"""
    from src.utils.time_manager import TimeManager
    from datetime import datetime
    
    tm = TimeManager()
    
    # 测试工作时间判断
    # 工作日工作时间
    workday_work = datetime(2024, 1, 15, 10, 0)  # 周一10:00
    assert tm.is_working_time(workday_work) == True
    print("  周一10:00是工作时间")
    
    # 工作日休息时间
    workday_rest = datetime(2024, 1, 15, 12, 30)  # 周一12:30
    assert tm.is_working_time(workday_rest) == False
    print("  周一12:30是休息时间")
    
    # 周末
    weekend = datetime(2024, 1, 13, 10, 0)  # 周六10:00
    assert tm.is_working_time(weekend) == False
    print("  周六10:00不是工作时间")
    
    # 非工作时间
    night = datetime(2024, 1, 15, 23, 0)  # 周一23:00
    assert tm.is_working_time(night) == False
    print("  周一23:00不是工作时间")
    
    # 测试回复限制
    can_send, reason = tm.can_send_reply("test@example.com")
    print(f"  可以发送回复: {can_send}, 原因: {reason}")
    
    # 测试记录回复
    tm.record_reply("test@example.com")
    print("  回复记录成功")
    
    # 测试格式化时间
    time_info = tm.format_time_until_working()
    print(f"  时间信息: {time_info}")
    
    print("✓ 时间管理器边界条件测试通过")
    return True


def test_persona_manager_edge_cases():
    """测试人物画像管理器边界条件"""
    from src.utils.persona_manager import get_persona_manager
    
    pm = get_persona_manager()
    
    # 测试获取人物信息
    name = pm.get_name()
    assert name is not None
    print(f"  姓名: {name}")
    
    # 测试问候语
    greeting = pm.get_greeting()
    assert greeting is not None
    print(f"  问候语: {greeting}")
    
    # 测试带名字的问候语
    greeting_with_name = pm.get_greeting("张三")
    assert "张三" in greeting_with_name
    print(f"  带名字问候语: {greeting_with_name}")
    
    # 测试空名字问候语
    greeting_empty = pm.get_greeting("")
    assert greeting_empty is not None
    print(f"  空名字问候语: {greeting_empty}")
    
    # 测试结束语
    closing = pm.get_closing()
    assert closing is not None
    print(f"  结束语: {closing}")
    
    # 测试扩展属性
    pm.set_extended_attribute("test_key", "test_value")
    value = pm.get_extended_attribute("test_key")
    assert value == "test_value"
    print("  扩展属性设置和获取成功")
    
    # 测试系统提示词
    prompt = pm.build_system_prompt()
    assert name in prompt
    print(f"  系统提示词长度: {len(prompt)} 字符")
    
    print("✓ 人物画像管理器边界条件测试通过")
    return True


def test_i18n_edge_cases():
    """测试国际化边界条件"""
    from src.utils.i18n import get_i18n, t, SUPPORTED_LANGUAGES
    
    i18n = get_i18n()
    
    # 测试获取翻译
    text = i18n.get('app_name')
    assert text is not None
    print(f"  app_name: {text}")
    
    # 测试不存在的key
    text = i18n.get('nonexistent_key')
    assert text == 'nonexistent_key'
    print("  不存在的key返回原值")
    
    # 测试格式化参数
    text = i18n.get('greeting_morning')
    assert text is not None
    print(f"  问候语: {text}")
    
    # 测试支持的语言
    languages = i18n.get_supported_languages()
    assert len(languages) > 0
    print(f"  支持的语言: {list(languages.keys())}")
    
    # 测试当前语言
    current = i18n.get_current_language_name()
    assert current is not None
    print(f"  当前语言: {current}")
    
    # 测试t函数
    text = t('app_name')
    assert text is not None
    print(f"  t('app_name'): {text}")
    
    print("✓ 国际化边界条件测试通过")
    return True


def test_email_classifier_edge_cases():
    """测试邮件分类器边界条件"""
    from src.email_manager import EmailClassifier
    
    classifier = EmailClassifier()
    
    # 测试空邮件
    result = classifier.classify("", "", "")
    assert 'category' in result
    assert 'priority' in result
    print(f"  空邮件分类: {result}")
    
    # 测试紧急邮件
    result = classifier.classify("紧急：项目问题", "请立即处理", "boss@company.com")
    assert result['priority'] == 'high'
    print(f"  紧急邮件分类: {result}")
    
    # 测试普通邮件
    result = classifier.classify("周报", "本周工作汇报", "colleague@company.com")
    assert result['category'] is not None
    print(f"  普通邮件分类: {result}")
    
    # 测试垃圾邮件
    result = classifier.classify("促销优惠", "限时折扣", "marketing@store.com")
    print(f"  营销邮件分类: {result}")
    
    print("✓ 邮件分类器边界条件测试通过")
    return True


def test_report_generator_edge_cases():
    """测试报告生成器边界条件"""
    from src.reporting import get_report_generator
    
    rg = get_report_generator()
    
    # 测试生成日报
    report = rg.generate_daily_report()
    assert report is not None
    assert report.get('report_type') == 'daily'
    print(f"  日报生成成功: {report.get('date')}")
    
    # 测试格式化文本报告
    text = rg.format_report_text(report)
    assert isinstance(text, str)
    assert len(text) > 0
    print(f"  文本报告长度: {len(text)} 字符")
    
    # 测试格式化HTML报告
    html = rg.format_report_html(report)
    assert isinstance(html, str)
    assert '<html>' in html
    print(f"  HTML报告长度: {len(html)} 字符")
    
    # 测试生成周报
    weekly = rg.generate_weekly_report()
    assert weekly is not None
    assert weekly.get('report_type') == 'weekly'
    print(f"  周报生成成功: {weekly.get('period')}")
    
    print("✓ 报告生成器边界条件测试通过")
    return True


def test_context_manager_edge_cases():
    """测试上下文管理器边界条件"""
    from src.utils.context_manager import get_context_manager
    
    cm = get_context_manager()
    
    # 测试获取历史
    history = cm.get_email_history("nonexistent@example.com")
    assert isinstance(history, list)
    print(f"  历史记录: {len(history)} 条")
    
    # 测试分析关系
    relationship = cm.analyze_relationship("nonexistent@example.com")
    assert 'type' in relationship
    print(f"  关系类型: {relationship.get('type')}")
    
    # 测试获取上下文
    context = cm.get_context_for_reply("test@example.com", "测试主题")
    assert 'history' in context
    assert 'relationship' in context
    print(f"  上下文: {list(context.keys())}")
    
    # 测试格式化历史
    formatted = cm.format_history_for_prompt(history)
    assert isinstance(formatted, str)
    print(f"  格式化历史: {formatted[:50]}...")
    
    # 测试格式化关系
    formatted = cm.format_relationship_for_prompt(relationship)
    assert isinstance(formatted, str)
    print(f"  格式化关系: {formatted[:50]}...")
    
    # 测试清除缓存
    cm.clear_cache()
    print("  缓存清除成功")
    
    print("✓ 上下文管理器边界条件测试通过")
    return True


def test_ai_service_edge_cases():
    """测试AI服务边界条件"""
    from src.ai_service import get_ai_service
    
    ai = get_ai_service()
    
    # 测试启用/禁用
    ai.disable()
    assert ai.is_enabled == False
    print("  AI服务已禁用")
    
    ai.enable()
    assert ai.is_enabled == True
    print("  AI服务已启用")
    
    # 测试使用统计
    stats = ai.get_usage_stats()
    assert 'request_count' in stats
    print(f"  使用统计: {stats}")
    
    print("✓ AI服务边界条件测试通过")
    return True


def main():
    """运行所有测试"""
    print("="*60)
    print("综合测试 - 边界条件和边缘案例")
    print("="*60)
    print()
    
    tests = [
        test_config_validation,
        test_database_edge_cases,
        test_time_manager_edge_cases,
        test_persona_manager_edge_cases,
        test_i18n_edge_cases,
        test_email_classifier_edge_cases,
        test_report_generator_edge_cases,
        test_context_manager_edge_cases,
        test_ai_service_edge_cases
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            print(f"\n运行 {test.__name__}...")
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} 失败: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    print()
    print("="*60)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    print("="*60)
    
    return failed == 0


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)