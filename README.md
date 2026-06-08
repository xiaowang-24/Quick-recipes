# Plant Care Agent - 轻量级植物养护推荐系统

## 功能
- 根据定位（天气/湿度/月份/土壤）推荐适合养殖的植物并提供养护手册
- 按植物需求提醒浇水施肥
- 通过图片/语音/文字判断植物生长状况并给出建议

## 技术栈
- 前端: Streamlit
- 图片分析: OpenAI Vision API
- 天气数据: Open-Meteo（免费无需API Key）
- 知识库: 本地 JSON
- 提醒: 本地 schedule
- 无 GPU，单脚本可运行

## 快速开始
pip install -r requirements.txt
streamlit run app.py

## 环境变量
- OPENAI_API_KEY: OpenAI API Key（用于图片分析）
- MY_LATITUDE: 纬度（可选，自动检测）
- MY_LONGITUDE: 经度（可选，自动检测）
