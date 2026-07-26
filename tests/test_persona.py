"""
人物画像和上下文功能测试
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_persona_manager():
    """测试人物画像管理器"""
    from src.utils.persona_manager import get_persona_manager
    
    pm = get_persona_manager()
    assert pm is not None
    
    # 测试获取人物信息
    assert pm.get_name() == '张明'
    assert pm.get_title() == '项目经理'
    assert pm.get_company() == 'XX科技有限公司'
    
    # 测试获取问候语
    greeting = pm.get_greeting('李总')
    assert '李总' in greeting
    print(f"  问候语示例: {greeting}")
    
    # 测试获取签名
    signature = pm.get_signature()
    assert '张明' in signature
    print(f"  签名示例:\n{signature}")
    
    # 测试构建系统提示词
    system_prompt = pm.build_system_prompt()
    assert '张明' in system_prompt
    assert '项目经理' in system_prompt
    print(f"  系统提示词长度: {len(system_prompt)} 字符")
    
    print("✓ 人物画像管理器测试通过")
    return True

def test_context_manager():
    """测试上下文管理器"""
    from src.utils.context_manager import get_context_manager
    
    cm = get_context_manager()
    assert cm is not None
    
    # 测试获取邮件历史
    history = cm.get_email_history('test@example.com')
    assert isinstance(history, list)
    print(f"  历史邮件数量: {len(history)}")
    
    # 测试分析关系
    relationship = cm.analyze_relationship('test@example.com')
    assert 'type' in relationship
    assert 'frequency' in relationship
    print(f"  关系类型: {relationship.get('type')}")
    print(f"  联系频率: {relationship.get('frequency')}")
    
    # 测试获取上下文
    context = cm.get_context_for_reply('test@example.com', '测试主题')
    assert 'history' in context
    assert 'relationship' in context
    print(f"  上下文包含: {list(context.keys())}")
    
    print("✓ 上下文管理器测试通过")
    return True

def test_reply_generation():
    """测试回复生成"""
    from src.utils.persona_manager import get_persona_manager
    from src.utils.context_manager import get_context_manager
    
    pm = get_persona_manager()
    cm = get_context_manager()
    
    # 构建回复提示词
    prompt = pm.build_reply_prompt(
        subject="项目进度确认",
        body="张明你好，请问XX项目目前进度如何？下周三能完成吗？",
        sender="李总",
        history=[],
        relationship={'type': 'regular_contact', 'frequency': 'frequent'}
    )
    
    assert '张明' in prompt
    assert '项目进度确认' in prompt
    print(f"  回复提示词长度: {len(prompt)} 字符")
    
    # 测试备用回复
    from src.ai_service.openai_client import OpenAIClient
    client = OpenAIClient()
    
    fallback = client._generate_fallback_reply('李总', '项目进度确认')
    assert '张明' in fallback
    assert '项目进度确认' in fallback
    print(f"  备用回复示例:\n{fallback[:200]}...")
    
    print("✓ 回复生成测试通过")
    return True

def main():
    """运行测试"""
    print("="*50)
    print("运行人物画像和上下文功能测试")
    print("="*50)
    print()
    
    tests = [
        test_persona_manager,
        test_context_manager,
        test_reply_generation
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
            failed += 1
    
    print()
    print("="*50)
    print(f"测试结果: {passed} 通过, {failed} 失败")
    print("="*50)
    
    return failed == 0

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)