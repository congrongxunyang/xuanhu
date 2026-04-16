import json
from typing import List, Dict
import re

from client.clientfactory import Clientfactory

# 医疗科普专用的 JSON Schema
__output_format = json.dumps({
    "title": "糖尿病防治指南",
    "subtitle": "科学管理，健康生活",
    "pages": [
        {
            "title": "什么是糖尿病？",
            "content": [
                {
                    "title": "定义",
                    "description": "糖尿病是一种慢性代谢性疾病，特征是高血糖..."
                },
                {
                    "title": "主要类型",
                    "description": "1型糖尿病、2型糖尿病、妊娠糖尿病..."
                }
            ]
        },
        {
            "title": "症状与诊断",
            "content": [
                {
                    "title": "典型症状",
                    "description": "多饮、多食、多尿、体重减少（三多一少）..."
                },
                {
                    "title": "诊断标准",
                    "description": "空腹血糖≥7.0mmol/L，或餐后2小时≥11.1mmol/L..."
                }
            ]
        },
        {
            "title": "治疗方案",
            "content": [
                {
                    "title": "生活方式干预",
                    "description": "合理饮食、规律运动、控制体重..."
                },
                {
                    "title": "药物治疗",
                    "description": "二甲双胍、胰岛素等，需遵医嘱..."
                }
            ]
        },
        {
            "title": "预防与注意事项",
            "content": [
                {
                    "title": "预防措施",
                    "description": "健康饮食、定期体检、保持运动..."
                },
                {
                    "title": "重要提醒",
                    "description": "本资料仅供参考，具体诊疗请咨询专业医生"
                }
            ]
        }
    ],
    "references": [
        "中华医学会糖尿病学分会. 中国2型糖尿病防治指南(2020年版)"
    ],
    "disclaimer": "本内容仅供科普参考，不能替代专业医疗建议"
}, ensure_ascii=True)

_GENERATE_PPT_PROMPT_ = f'''你是一位专业的医学科普专家。请根据用户要求生成详细的医疗科普PPT内容。

要求：
1. 内容准确、权威，基于最新医学指南
2. 语言通俗易懂，适合普通大众理解
3. 包含必要的医学术语解释
4. 必须包含免责声明和参考文献
5. 严格按照以下JSON格式输出，只返回JSON，不要用```包裹：

{__output_format}

注意：
- 确保JSON格式完全正确
- 不要省略任何字段
- 医疗内容要严谨准确'''

def __construct_messages(question: str, history: List[List | None]) -> List[Dict[str, str]]:
    messages = [
        {"role": "system",
         "content": "你是专业的医学科普专家，擅长将复杂的医学知识转化为通俗易懂的内容。"}]

    for user_input, ai_response in history:
        messages.append({"role": "user", "content": user_input})
        messages.append(
            {"role": "assistant", "content": repr(ai_response)})
    messages.append({"role": "system", "content": question})
    messages.append({"role": "user", "content": _GENERATE_PPT_PROMPT_})

    return messages

def generate_ppt_content(question: str,
                         history: List[List | None] | None = None) -> str:
    messages = __construct_messages(question, history or [])
    print(messages)
    result = Clientfactory().get_client().chat_using_messages(messages)
    print(result)
    print(type(result))

    result = re.sub(r'\bjson\b', '', result)
    result = re.sub(r'`','',result)

    index_of_last = result.rfind('"')
    total_result=None
    print(result)

    if index_of_last!= -1 and result[index_of_last + 1:] == '}]}]}':
        total_result = result
        print(total_result)
        return total_result
    else:
        total_result = result[:index_of_last + 1] + '}]}]}'
        print(total_result)
        return total_result