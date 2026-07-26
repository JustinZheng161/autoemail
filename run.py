#!/usr/bin/env python3
"""
邮件管理器启动脚本
"""

import sys
import os

# 确保项目根目录在Python路径中
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from src.main import main

if __name__ == '__main__':
    main()