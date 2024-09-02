import os
import re
from msprobe.core.common.file_check import FileOpen


def import_replace():
    cur_file_path = os.path.abspath(__file__)
    parent_dir = os.path.dirname(os.path.dirname(os.path.dirname(cur_file_path)))

    target_dir = os.path.join(parent_dir, 'msit/msit/components/llm/msit_llm')
    file_name = '__init__.py'
    file_path = os.path.join(target_dir, file_name)
    if os.path.isfile(file_path):
        with FileOpen(file_path, 'r') as file:
            content = file.read()
        new_content = re.sub(r'\bfrom msit_llm\.', 'from .', content)
        with FileOpen(file_path, 'w') as file:
            file.write(new_content)

    target_dir = os.path.join(parent_dir, 'msit/msit/components/llm/msit_llm/common')
    file_name = 'tool.py'
    file_path = os.path.join(target_dir, file_name)
    if os.path.isfile(file_path):
        with FileOpen(file_path, 'r') as file:
            content = file.read()
        new_content = re.sub(r'\bfrom msit_llm\.', 'from ..', content)
        with FileOpen(file_path, 'w') as file:
            file.write(new_content)
