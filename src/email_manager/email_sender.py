import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Any, Optional
from datetime import datetime

from ..utils.config_manager import get_config_manager
from ..utils.logger import get_logger
from ..utils.time_manager import get_time_manager

logger = get_logger('EmailSender')

class EmailSender:
    """邮件发送器"""
    
    def __init__(self):
        self.config = get_config_manager().get_email_config()
        self.time_manager = get_time_manager()
        self.connection = None
    
    def connect(self) -> bool:
        """连接到SMTP服务器"""
        try:
            server = self.config.get('smtp_server')
            port = self.config.get('smtp_port', 587)
            use_ssl = self.config.get('use_ssl', True)
            
            if use_ssl and port == 465:
                self.connection = smtplib.SMTP_SSL(server, port)
            else:
                self.connection = smtplib.SMTP(server, port)
                if use_ssl:
                    self.connection.starttls()
            
            username = self.config.get('username')
            password = self.config.get('password')
            self.connection.login(username, password)
            
            logger.info(f"成功连接到SMTP服务器: {server}")
            return True
            
        except Exception as e:
            logger.error(f"连接SMTP服务器失败: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        if self.connection:
            try:
                self.connection.quit()
            except:
                pass
            self.connection = None
    
    def send_email(self, to: str, subject: str, body: str,
                   html_body: str = None,
                   cc: List[str] = None,
                   bcc: List[str] = None,
                   attachments: List[Dict[str, Any]] = None,
                   reply_to: str = None,
                   in_reply_to: str = None) -> bool:
        """发送邮件"""
        # 检查是否可以发送
        can_send, reason = self.time_manager.can_send_reply(to)
        if not can_send:
            logger.warning(f"无法发送邮件: {reason}")
            return False
        
        if not self.connection:
            if not self.connect():
                return False
        
        try:
            # 创建邮件
            msg = MIMEMultipart('alternative')
            msg['From'] = self.config.get('username')
            msg['To'] = to
            msg['Subject'] = subject
            
            if cc:
                msg['Cc'] = ', '.join(cc)
            if bcc:
                msg['Bcc'] = ', '.join(bcc)
            if reply_to:
                msg['Reply-To'] = reply_to
            if in_reply_to:
                msg['In-Reply-To'] = in_reply_to
                msg['References'] = in_reply_to
            
            # 添加正文
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            if html_body:
                msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            # 添加附件
            if attachments:
                for attachment in attachments:
                    self._add_attachment(msg, attachment)
            
            # 发送邮件
            recipients = [to]
            if cc:
                recipients.extend(cc)
            if bcc:
                recipients.extend(bcc)
            
            self.connection.sendmail(
                self.config.get('username'),
                recipients,
                msg.as_string()
            )
            
            # 更新最后回复时间和回复计数
            self.time_manager.record_reply(to)
            
            logger.info(f"邮件已发送: {to} - {subject}")
            return True
            
        except Exception as e:
            logger.error(f"发送邮件失败: {e}")
            return False
    
    def _add_attachment(self, msg: MIMEMultipart, attachment: Dict[str, Any]):
        """添加附件"""
        try:
            filename = attachment.get('filename', 'attachment')
            content_type = attachment.get('content_type', 'application/octet-stream')
            data = attachment.get('data')
            
            if data:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(data)
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename="{filename}"'
                )
                msg.attach(part)
        except Exception as e:
            logger.error(f"添加附件失败: {e}")
    
    def send_reply(self, to: str, subject: str, body: str,
                   original_message_id: str = None,
                   html_body: str = None) -> bool:
        """发送回复邮件"""
        # 确保主题包含Re:前缀
        if not subject.lower().startswith('re:'):
            subject = f"Re: {subject}"
        
        return self.send_email(
            to=to,
            subject=subject,
            body=body,
            html_body=html_body,
            in_reply_to=original_message_id
        )
    
    def send_bulk_email(self, recipients: List[str], subject: str,
                       body: str, html_body: str = None,
                       delay_seconds: int = 1) -> Dict[str, bool]:
        """批量发送邮件"""
        results = {}
        
        for recipient in recipients:
            success = self.send_email(
                to=recipient,
                subject=subject,
                body=body,
                html_body=html_body
            )
            results[recipient] = success
            
            # 延迟发送，避免被标记为垃圾邮件
            if delay_seconds > 0:
                import time
                time.sleep(delay_seconds)
        
        return results
    
    def test_connection(self) -> bool:
        """测试邮件连接"""
        try:
            if self.connect():
                self.disconnect()
                return True
            return False
        except:
            return False