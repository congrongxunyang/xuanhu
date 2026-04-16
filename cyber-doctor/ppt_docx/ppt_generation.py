import datetime
import hashlib
import os
import time
import json


from pptx.oxml.ns import qn
from typing import Dict
from pptx import Presentation
from env import get_app_root



_OUTPUT_DIR = os.path.join(get_app_root(), "data/cache/ppt")

if not os.path.exists(_OUTPUT_DIR):
    os.makedirs(_OUTPUT_DIR)

def get_file_path(text):
    """生成唯一的文件路径"""
    file_name = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return os.path.join(_OUTPUT_DIR, f"{file_name}.pptx")

def generate(ppt_content: Dict) -> str:
    """生成 ppt 文件，支持 SHA256 缓存"""
    # 生成缓存键（基于内容而非时间）
    cache_key = json.dumps(ppt_content, sort_keys=True, ensure_ascii=False)
    _output_file = get_file_path(cache_key)
    
    # 检查缓存是否存在
    if os.path.exists(_output_file):
        print(f" PPT缓存命中: {_output_file}")
        return _output_file
    
    print(" 开始生成新的PPT...")
    ppt = Presentation()

    # PPT首页
    slide = ppt.slides.add_slide(ppt.slide_layouts[0])
    slide.placeholders[0].text = ppt_content["title"]
    slide.placeholders[1].text = "--来自「赛博华佗」"

    # 内容页
    print(f"总共{len(ppt_content['pages'])}页")
    for i, page in enumerate(ppt_content["pages"]):
        print("生成第%d页:%s" % (i + 1, page["title"]))
        slide = ppt.slides.add_slide(ppt.slide_layouts[1])
        
        # 标题
        slide.placeholders[0].text = page["title"]
        # 正文
        text_frame = slide.placeholders[1].text_frame
        
        for sub_content in page["content"]:
            print(sub_content)
            
            # 一级正文
            sub_title = text_frame.add_paragraph()
            sub_title.text, sub_title.level = sub_content["title"], 2
            
            # 二级正文
            sub_description = text_frame.add_paragraph()
            sub_description.text, sub_description.level = sub_content["description"], 3
            
    ppt.save(_output_file)
    print(f" PPT生成成功: {_output_file}")

    return _output_file