from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import os
from .config_manager import get_config_manager
from .logger import get_logger

logger = get_logger('PersonaManager')

class PersonaManager:
    """人物画像管理器"""
    
    _instance: Optional['PersonaManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.config = get_config_manager()
            self._persona = self.config.get('persona', {})
            self._custom_persona = {}
            self._load_custom_persona()
    
    def _load_custom_persona(self):
        """加载自定义人物画像文件"""
        custom_file = self._persona.get('custom_persona_file')
        if custom_file and os.path.exists(custom_file):
            try:
                with open(custom_file, 'r', encoding='utf-8') as f:
                    self._custom_persona = json.load(f)
                logger.info(f"已加载自定义人物画像: {custom_file}")
            except Exception as e:
                logger.error(f"加载自定义人物画像失败: {e}")
    
    def get_persona(self) -> Dict[str, Any]:
        """获取人物画像"""
        persona = self._persona.copy()
        persona.update(self._custom_persona)
        persona.update(self._persona.get('extended_attributes', {}))
        return persona
    
    def get_name(self) -> str:
        """获取姓名"""
        return self._custom_persona.get('name', self._persona.get('name', ''))
    
    def get_title(self) -> str:
        """获取职位"""
        return self._custom_persona.get('title', self._persona.get('title', ''))
    
    def get_company(self) -> str:
        """获取公司"""
        return self._custom_persona.get('company', self._persona.get('company', ''))
    
    def get_department(self) -> str:
        """获取部门"""
        return self._custom_persona.get('department', self._persona.get('department', ''))
    
    def get_signature(self) -> str:
        """获取签名"""
        return self._custom_persona.get('signature', self._persona.get('signature', ''))
    
    def get_personality_traits(self) -> List[str]:
        """获取性格特征"""
        return self._custom_persona.get('personality_traits', 
               self._persona.get('personality_traits', []))
    
    def get_language_style(self) -> str:
        """获取语言风格"""
        return self._custom_persona.get('language_style', 
               self._persona.get('language_style', 'professional_friendly'))
    
    def get_tone(self) -> str:
        """获取语气"""
        return self._custom_persona.get('tone', self._persona.get('tone', 'warm'))
    
    def get_reply_language(self) -> str:
        """获取回复语言"""
        return self._custom_persona.get('reply_language', 
               self._persona.get('reply_language', 'auto'))
    
    def get_greeting(self, sender_name: str = None) -> str:
        """获取问候语"""
        style = self._persona.get('greeting_style', 'time_based')
        hour = datetime.now().hour
        
        if style == 'time_based':
            if hour < 12:
                greeting = "早上好"
            elif hour < 14:
                greeting = "中午好"
            elif hour < 18:
                greeting = "下午好"
            else:
                greeting = "晚上好"
        elif style == 'formal':
            greeting = "您好"
        else:
            greeting = "你好"
        
        if sender_name:
            # 去掉可能的先生/女士后缀
            clean_name = sender_name.replace('先生', '').replace('女士', '').strip()
            if clean_name:
                greeting += f"，{clean_name}"
        
        return greeting
    
    def get_closing(self) -> str:
        """获取结束语"""
        style = self._persona.get('reply_habits', {}).get('closing_style', 'best_regards')
        
        closings = {
            'best_regards': '此致\n敬礼',
            'sincerely': '顺祝商祺',
            'warm_regards': '祝好',
            'thanks': '谢谢',
            'cheers': '祝一切顺利'
        }
        
        return closings.get(style, '此致\n敬礼')
    
    def get_extended_attribute(self, key: str, default=None) -> Any:
        """获取扩展属性"""
        extended = self._persona.get('extended_attributes', {})
        return extended.get(key, self._custom_persona.get(key, default))
    
    def set_extended_attribute(self, key: str, value: Any):
        """设置扩展属性"""
        if 'extended_attributes' not in self._persona:
            self._persona['extended_attributes'] = {}
        self._persona['extended_attributes'][key] = value
        self.config.update({'persona': self._persona})
        logger.info(f"已设置扩展属性: {key}")
    
    def build_system_prompt(self) -> str:
        """构建系统提示词"""
        name = self.get_name()
        title = self.get_title()
        company = self.get_company()
        department = self.get_department()
        traits = '、'.join(self.get_personality_traits())
        style = self.get_language_style()
        tone = self.get_tone()
        reply_lang = self.get_reply_language()
        
        # 语言风格描述
        style_desc = {
            'professional_friendly': '专业但友好，既保持专业度又让人感到亲切',
            'formal': '正式、严谨，使用敬语',
            'casual': '轻松、随意，像朋友间聊天',
            'concise': '简洁明了，直奔主题'
        }
        
        # 语气描述
        tone_desc = {
            'warm': '温暖、关心他人',
            'neutral': '中立、客观',
            'enthusiastic': '热情、积极',
            'calm': '沉稳、冷静'
        }
        
        # 回复语言要求
        lang_requirement = ""
        if reply_lang == 'auto':
            lang_requirement = "根据对方邮件的语言自动选择回复语言"
        elif reply_lang == 'zh':
            lang_requirement = "使用中文回复"
        elif reply_lang == 'en':
            lang_requirement = "使用英文回复"
        else:
            lang_requirement = f"使用{reply_lang}回复"
        
        # 获取扩展属性描述
        extended_desc = ""
        extended = self._persona.get('extended_attributes', {})
        if extended:
            extended_desc = "\n【额外信息】\n"
            for key, value in extended.items():
                extended_desc += f"- {key}: {value}\n"
        
        prompt = f"""你是一个邮件回复助手，需要以{name}的身份撰写邮件回复。

【人物信息】
- 姓名：{name}
- 职位：{title}
- 部门：{department}
- 公司：{company}
- 性格特征：{traits}
{extended_desc}
【回复风格要求】
1. 语言风格：{style_desc.get(style, style)}
2. 语气基调：{tone_desc.get(tone, tone)}
3. 回复语言：{lang_requirement}
4. 回复要像真人写的，避免机械感和模板化
5. 使用自然的口语化表达，但保持专业性
6. 根据邮件内容调整回复的正式程度
7. 适当使用语气词（如"好的"、"没问题"、"收到"等）
8. 回复长度适中，不要太长也不要太短
9. 如果是熟悉的人，可以用更亲切的语气
10. 如果是第一次联系，保持适当的礼貌距离

【注意事项】
- 不要使用"作为AI"、"作为助手"等表述
- 不要过度使用感叹号
- 段落之间要有适当的换行
- 结尾要有合适的问候语
- 如果邮件内容涉及具体问题，要给出实质性回复
- 如果是感谢邮件，要真诚回应
- 如果是请求邮件，要明确说明后续安排"""
        
        return prompt
    
    def build_reply_prompt(self, subject: str, body: str, sender: str,
                          history: List[Dict] = None, relationship: Dict = None) -> str:
        """构建回复提示词"""
        greeting = self.get_greeting(sender)
        closing = self.get_closing()
        
        prompt = f"""请以{self.get_name()}的身份回复以下邮件：

【邮件信息】
发件人：{sender}
主题：{subject}
内容：
{body}

"""
        
        # 添加历史邮件上下文
        if history:
            prompt += "【历史邮件记录】\n"
            for i, h in enumerate(history[-5:], 1):  # 最近5封
                direction = "收" if h.get('direction') == 'received' else '发'
                prompt += f"{i}. [{direction}] {h.get('date', '')} - {h.get('subject', '')}\n"
                if h.get('summary'):
                    prompt += f"   摘要：{h.get('summary')}\n"
            prompt += "\n"
        
        # 添加关系信息
        if relationship:
            prompt += f"""【与发件人的关系】
- 联系频率：{relationship.get('frequency', '未知')}
- 关系类型：{relationship.get('type', '未知')}
- 之前的沟通主题：{', '.join(relationship.get('topics', []))}

"""
        
        prompt += f"""【回复要求】
1. 开头用"{greeting}"作为问候
2. 结尾用以下签名：
{closing}

{self.get_signature()}

3. 回复要自然、真诚，像真人写的
4. 针对邮件内容给出实质性回复
5. 如果之前有相关沟通，可以适当提及
6. 不要使用模板化的语言"""
        
        return prompt
    
    def update_persona(self, updates: Dict[str, Any]):
        """更新人物画像"""
        self._persona.update(updates)
        self.config.update({'persona': self._persona})
        logger.info("人物画像已更新")
    
    def reload_custom_persona(self):
        """重新加载自定义人物画像"""
        self._custom_persona = {}
        self._load_custom_persona()
        logger.info("已重新加载自定义人物画像")

# 全局实例
_persona_manager: Optional[PersonaManager] = None

def get_persona_manager() -> PersonaManager:
    """获取人物画像管理器实例"""
    global _persona_manager
    if _persona_manager is None:
        _persona_manager = PersonaManager()
    return _persona_manager