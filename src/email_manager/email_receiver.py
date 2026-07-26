import imaplib
import email
from email.header import decode_header
from email.utils import parsedate_to_datetime
from typing import List, Dict, Any, Optional
from datetime import datetime
import re

from ..utils.config_manager import get_config_manager
from ..utils.logger import get_logger
from ..utils.database import get_database

logger = get_logger('EmailReceiver')

class EmailReceiver:
    """邮件接收器"""
    
    def __init__(self):
        self.config = get_config_manager().get_email_config()
        self.db = get_database()
        self.connection = None
    
    def connect(self) -> bool:
        """连接到IMAP服务器"""
        try:
            server = self.config.get('imap_server')
            port = self.config.get('imap_port', 993)
            use_ssl = self.config.get('use_ssl', True)
            
            if use_ssl:
                self.connection = imaplib.IMAP4_SSL(server, port)
            else:
                self.connection = imaplib.IMAP4(server, port)
            
            username = self.config.get('username')
            password = self.config.get('password')
            self.connection.login(username, password)
            
            logger.info(f"成功连接到邮件服务器: {server}")
            return True
            
        except Exception as e:
            logger.error(f"连接邮件服务器失败: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        if self.connection:
            try:
                self.connection.logout()
            except:
                pass
            self.connection = None
    
    def fetch_emails(self, folder: str = 'INBOX', 
                     limit: int = 50,
                     unseen_only: bool = True) -> List[Dict[str, Any]]:
        """获取邮件"""
        if not self.connection:
            if not self.connect():
                return []
        
        try:
            # 选择邮箱文件夹
            self.connection.select(folder)
            
            # 搜索邮件
            if unseen_only:
                status, message_ids = self.connection.search(None, 'UNSEEN')
            else:
                status, message_ids = self.connection.search(None, 'ALL')
            
            if status != 'OK':
                logger.error("搜索邮件失败")
                return []
            
            # 获取邮件ID列表
            id_list = message_ids[0].split()
            
            # 限制数量
            if limit and len(id_list) > limit:
                id_list = id_list[-limit:]
            
            emails = []
            for msg_id in id_list:
                email_data = self._fetch_single_email(msg_id)
                if email_data:
                    emails.append(email_data)
            
            logger.info(f"成功获取 {len(emails)} 封邮件")
            return emails
            
        except Exception as e:
            logger.error(f"获取邮件失败: {e}")
            return []
    
    def _fetch_single_email(self, msg_id: bytes) -> Optional[Dict[str, Any]]:
        """获取单封邮件"""
        try:
            status, msg_data = self.connection.fetch(msg_id, '(RFC822)')
            
            if status != 'OK':
                return None
            
            # 解析邮件
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)
            
            # 提取邮件信息
            email_data = {
                'message_id': msg.get('Message-ID', ''),
                'sender': self._decode_header(msg.get('From', '')),
                'recipients': self._decode_header(msg.get('To', '')),
                'subject': self._decode_header(msg.get('Subject', '')),
                'received_at': self._parse_date(msg.get('Date')),
                'body': self._extract_body(msg),
                'html_body': self._extract_html_body(msg),
                'attachments': self._extract_attachments(msg),
                'headers': dict(msg.items())
            }
            
            return email_data
            
        except Exception as e:
            logger.error(f"解析邮件失败: {e}")
            return None
    
    def _decode_header(self, header: str) -> str:
        """解码邮件头"""
        if not header:
            return ""
        
        try:
            decoded_parts = decode_header(header)
            result = []
            for part, charset in decoded_parts:
                if isinstance(part, bytes):
                    charset = charset or 'utf-8'
                    try:
                        result.append(part.decode(charset))
                    except:
                        result.append(part.decode('utf-8', errors='ignore'))
                else:
                    result.append(part)
            return ' '.join(result)
        except:
            return header
    
    def _parse_date(self, date_str: str) -> datetime:
        """解析邮件日期"""
        if not date_str:
            return datetime.now()
        
        try:
            return parsedate_to_datetime(date_str)
        except:
            return datetime.now()
    
    def _extract_body(self, msg: email.message.Message) -> str:
        """提取邮件正文"""
        body = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                if content_type == "text/plain" and "attachment" not in content_disposition:
                    try:
                        body = part.get_payload(decode=True).decode()
                        break
                    except:
                        continue
        else:
            try:
                body = msg.get_payload(decode=True).decode()
            except:
                body = msg.get_payload()
        
        return body
    
    def _extract_html_body(self, msg: email.message.Message) -> str:
        """提取HTML正文"""
        html_body = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                if content_type == "text/html" and "attachment" not in content_disposition:
                    try:
                        html_body = part.get_payload(decode=True).decode()
                        break
                    except:
                        continue
        
        return html_body
    
    def _extract_attachments(self, msg: email.message.Message) -> List[Dict[str, Any]]:
        """提取附件"""
        attachments = []
        
        if msg.is_multipart():
            for part in msg.walk():
                content_disposition = str(part.get("Content-Disposition"))
                
                if "attachment" in content_disposition:
                    filename = part.get_filename()
                    if filename:
                        attachments.append({
                            'filename': self._decode_header(filename),
                            'content_type': part.get_content_type(),
                            'data': part.get_payload(decode=True)
                        })
        
        return attachments
    
    def mark_as_read(self, msg_id: bytes):
        """标记邮件为已读"""
        if self.connection:
            try:
                self.connection.store(msg_id, '+FLAGS', '\\Seen')
            except Exception as e:
                logger.error(f"标记已读失败: {e}")
    
    def move_to_folder(self, msg_id: bytes, folder: str):
        """移动邮件到指定文件夹"""
        if self.connection:
            try:
                self.connection.copy(msg_id, folder)
                self.connection.store(msg_id, '+FLAGS', '\\Deleted')
                self.connection.expunge()
            except Exception as e:
                logger.error(f"移动邮件失败: {e}")