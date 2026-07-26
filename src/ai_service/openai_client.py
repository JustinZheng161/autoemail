import json
from typing import Dict, Any, List, Optional
from .ai_client import AIClient
from ..utils.logger import get_logger
from ..utils.persona_manager import get_persona_manager
from ..utils.context_manager import get_context_manager

logger = get_logger('OpenAIClient')

class OpenAIClient(AIClient):
    """OpenAI API客户端"""
    
    def __init__(self):
        super().__init__()
        self.api_endpoint = self.config.get('api_endpoint', 
                                           'https://api.openai.com/v1/chat/completions')
        self.persona_manager = get_persona_manager()
        self.context_manager = get_context_manager()
    
    def chat_completion(self, messages: List[Dict[str, str]], 
                       **kwargs) -> Dict[str, Any]:
        """发送聊天完成请求"""
        data = {
            'model': kwargs.get('model', self.model),
            'messages': messages,
            'max_tokens': kwargs.get('max_tokens', self.max_tokens),
            'temperature': kwargs.get('temperature', self.temperature),
            'top_p': kwargs.get('top_p', 1),
            'frequency_penalty': kwargs.get('frequency_penalty', 0.3),
            'presence_penalty': kwargs.get('presence_penalty', 0.3)
        }
        
        # 添加可选参数
        if 'stop' in kwargs:
            data['stop'] = kwargs['stop']
        if 'stream' in kwargs:
            data['stream'] = kwargs['stream']
        
        response = self._make_request(self.api_endpoint, data)
        
        return {
            'content': response['choices'][0]['message']['content'],
            'usage': response.get('usage', {}),
            'model': response.get('model'),
            'finish_reason': response['choices'][0].get('finish_reason')
        }
    
    def analyze_email(self, subject: str, body: str,
                     sender: str = "") -> Dict[str, Any]:
        """分析邮件内容"""
        prompt = f"""请分析以下邮件内容，并提供结构化的分析结果：

发件人：{sender}
主题：{subject}
内容：
{body}

请提供以下分析：
1. 邮件意图（询问/通知/请求/投诉/感谢/邀请/其他）
2. 关键信息提取（时间、地点、人物、事项）
3. 情感倾向（正面/中性/负面）
4. 紧急程度（高/中/低）
5. 是否需要回复（是/否）
6. 回复要点建议

请以JSON格式返回分析结果。"""
        
        messages = [
            {"role": "system", "content": "你是一个专业的邮件分析助手，擅长理解邮件内容并提供结构化分析。"},
            {"role": "user", "content": prompt}
        ]
        
        try:
            response = self.chat_completion(messages, temperature=0.3)
            content = response['content']
            
            # 尝试解析JSON
            try:
                # 提取JSON部分
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    analysis = json.loads(json_str)
                else:
                    analysis = {'raw_analysis': content}
            except json.JSONDecodeError:
                analysis = {'raw_analysis': content}
            
            return {
                'analysis': analysis,
                'usage': response.get('usage', {}),
                'model': response.get('model')
            }
            
        except Exception as e:
            logger.error(f"邮件分析失败: {e}")
            return {'error': str(e)}
    
    def generate_reply(self, subject: str, body: str,
                      sender: str, context: str = "",
                      include_history: bool = True) -> str:
        """生成回复内容"""
        # 获取人物画像
        persona = self.persona_manager.get_persona()
        system_prompt = self.persona_manager.build_system_prompt()
        
        # 获取上下文信息
        history = []
        relationship = {}
        
        if include_history:
            context_data = self.context_manager.get_context_for_reply(sender, subject)
            history = context_data.get('history', [])
            relationship = context_data.get('relationship', {})
        
        # 构建回复提示词
        user_prompt = self.persona_manager.build_reply_prompt(
            subject=subject,
            body=body,
            sender=sender,
            history=history,
            relationship=relationship
        )
        
        # 添加额外上下文
        if context:
            user_prompt += f"\n\n【额外上下文】\n{context}"
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            response = self.chat_completion(messages, temperature=0.8, max_tokens=800)
            reply = response['content']
            
            # 后处理：确保格式正确
            reply = self._post_process_reply(reply, persona)
            
            return reply
            
        except Exception as e:
            logger.error(f"生成回复失败: {e}")
            return self._generate_fallback_reply(sender, subject)
    
    def _post_process_reply(self, reply: str, persona: Dict[str, Any]) -> str:
        """后处理回复内容"""
        # 确保签名存在
        signature = persona.get('signature', '')
        if signature and signature not in reply:
            # 检查是否已有结束语
            closing_phrases = ['此致', '敬礼', '顺祝', '祝好', '谢谢', '祝一切顺利']
            has_closing = any(phrase in reply for phrase in closing_phrases)
            
            if has_closing:
                # 在结束语后添加签名
                for phrase in closing_phrases:
                    if phrase in reply:
                        parts = reply.rsplit(phrase, 1)
                        if len(parts) == 2:
                            reply = parts[0] + phrase + '\n\n' + signature + parts[1]
                            break
            else:
                # 添加默认结束语和签名
                closing = self.persona_manager.get_closing()
                reply = reply.rstrip() + '\n\n' + closing + '\n\n' + signature
        
        return reply
    
    def _generate_fallback_reply(self, sender: str, subject: str) -> str:
        """生成备用回复（当AI服务不可用时）"""
        greeting = self.persona_manager.get_greeting(sender)
        closing = self.persona_manager.get_closing()
        signature = self.persona_manager.get_signature()
        
        return f"""{greeting}，

感谢您的邮件。

我已经收到您关于"{subject}"的邮件，会尽快处理并回复您。

如有紧急事宜，请随时电话联系。

{closing}

{signature}"""
    
    def extract_key_info(self, text: str) -> Dict[str, Any]:
        """提取关键信息"""
        prompt = f"""请从以下文本中提取关键信息：

{text}

请提取：
1. 人名
2. 组织/公司名
3. 日期和时间
4. 地点
5. 联系方式（电话、邮箱等）
6. 数字和金额
7. 关键事件或事项

请以JSON格式返回。"""
        
        messages = [
            {"role": "system", "content": "你是一个信息提取专家，擅长从文本中识别和提取关键信息。"},
            {"role": "user", "content": prompt}
        ]
        
        try:
            response = self.chat_completion(messages, temperature=0.2)
            content = response['content']
            
            try:
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                if json_start >= 0 and json_end > json_start:
                    json_str = content[json_start:json_end]
                    return json.loads(json_str)
            except json.JSONDecodeError:
                pass
            
            return {'raw_info': content}
            
        except Exception as e:
            logger.error(f"信息提取失败: {e}")
            return {'error': str(e)}
    
    def summarize_emails(self, emails: List[Dict[str, Any]]) -> str:
        """生成邮件摘要"""
        email_texts = []
        for i, email in enumerate(emails[:10], 1):  # 限制最多10封
            email_texts.append(f"{i}. 主题：{email.get('subject', '无主题')}\n"
                             f"   发件人：{email.get('sender', '未知')}\n"
                             f"   时间：{email.get('received_at', '未知')}")
        
        prompt = f"""请为以下邮件列表生成一个简洁的摘要报告：

{chr(10).join(email_texts)}

请包括：
1. 总体概述
2. 主要话题分类
3. 需要关注的重要邮件
4. 建议的处理优先级

请用中文回复。"""
        
        messages = [
            {"role": "system", "content": "你是一个邮件摘要助手，擅长快速总结大量邮件的关键信息。"},
            {"role": "user", "content": prompt}
        ]
        
        try:
            response = self.chat_completion(messages, max_tokens=800)
            return response['content']
        except Exception as e:
            logger.error(f"生成摘要失败: {e}")
            return f"生成摘要时出现错误：{str(e)}"