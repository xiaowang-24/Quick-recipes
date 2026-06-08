# -*- coding: utf-8 -*-
"""植物生长状况分析 - 基于OpenAI Vision API + Whisper语音识别"""
import os, base64, re, tempfile
from datetime import datetime

try:
    from openai import OpenAI
    HAS_GPT = True
except ImportError:
    HAS_GPT = False

SYSTEM_PROMPT = """你是一个专业的植物养护顾问。根据用户上传的植物图片，判断植物的生长状况并给出养护建议。
请从以下几个维度分析：
1. 整体健康状态（健康/轻微问题/明显问题/严重问题）
2. 可能的问题：缺水/浇水过多/光照不足/光照过强/病虫害/营养不良
3. 具体表现描述
4. 针对性的养护建议
5. 紧急程度（低/中/高）

请用中文回答，格式如下：
【健康状态】：（状态）
【可能问题】：（问题描述或"无明显问题"）
【具体表现】：（详细描述）
【养护建议】：（具体可操作的建议）
【紧急程度】：（低/中/高）
"""

def analyze_plant_image(image_path, api_key=None):
    """分析植物图片"""
    key = api_key or os.environ.get("OPENAI_API_KEY", "")
    if not HAS_GPT or not key:
        return {"error": "请设置 OPENAI_API_KEY 环境变量", "status": "error"}
    try:
        client = OpenAI(api_key=key)
        with open(image_path, "rb") as f:
            img_data = base64.b64encode(f.read()).decode()
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_data}"}}
                ]}
            ],
            max_tokens=800
        )
        result = response.choices[0].message.content
        return parse_analysis_result(result)
    except Exception as e:
        return {"error": str(e), "status": "error"}

def parse_analysis_result(text):
    """解析分析结果"""
    def extract(label):
        m = re.search(rf"【{label}】[：:](.+?)(?=【|$)", text, re.DOTALL)
        return m.group(1).strip() if m else "未知"
    return {
        "status": extract("健康状态"),
        "problem": extract("可能问题"),
        "expression": extract("具体表现"),
        "advice": extract("养护建议"),
        "urgency": extract("紧急程度"),
        "raw": text
    }

def analyze_plant_by_text(text, api_key=None):
    """文字描述分析植物问题"""
    key = api_key or os.environ.get("OPENAI_API_KEY", "")
    if not HAS_GPT or not key:
        return {"error": "请设置 OPENAI_API_KEY 环境变量", "status": "error"}
    try:
        client = OpenAI(api_key=key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT.replace("根据用户上传的植物图片", "根据用户的文字描述")},
                {"role": "user", "content": f"用户描述：{text}"}
            ],
            max_tokens=800
        )
        result = response.choices[0].message.content
        return parse_analysis_result(result)
    except Exception as e:
        return {"error": str(e), "status": "error"}

def transcribe_audio(audio_path, api_key=None):
    """Whisper语音转文字 - 支持中文语音输入"""
    key = api_key or os.environ.get("OPENAI_API_KEY", "")
    if not HAS_GPT or not key:
        return {"error": "请设置 OPENAI_API_KEY 环境变量", "text": ""}
    try:
        client = OpenAI(api_key=key)
        with open(audio_path, "rb") as f:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                language="zh"
            )
        return {"text": transcript.text, "error": None}
    except Exception as e:
        return {"error": str(e), "text": ""}
