# -*- coding: utf-8 -*-
"""天气数据服务 v2 - Open-Meteo免费API + 城市搜索定位"""
import requests
from datetime import datetime

METEO_URL = "https://api.open-meteo.com/v1/forecast"
GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"

# 常用城市快捷列表（中文 → 经纬度）
CITY_PRESETS = {
    "北京": (39.9042, 116.4074),
    "上海": (31.2304, 121.4737),
    "广州": (23.1291, 113.2644),
    "深圳": (22.5431, 114.0579),
    "杭州": (30.2741, 120.1551),
    "成都": (30.5728, 104.0668),
    "武汉": (30.5928, 114.3055),
    "西安": (34.3416, 108.9398),
    "南京": (32.0603, 118.7969),
    "重庆": (29.4316, 106.9123),
    "天津": (39.3434, 117.3616),
    "苏州": (31.2989, 120.5853),
    "长沙": (28.2282, 112.9388),
    "郑州": (34.7466, 113.6254),
    "青岛": (36.0671, 120.3826),
    "大连": (38.9140, 121.6147),
    "厦门": (24.4798, 118.0894),
    "昆明": (25.0389, 102.7183),
    "哈尔滨": (45.8038, 126.5350),
    "沈阳": (41.8057, 123.4315),
    "香港": (22.3193, 114.1694),
    "台北": (25.0330, 121.5654),
}


def get_weather(lat, lon):
    """获取当前天气和预报"""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
        "forecast_days": 7
    }
    try:
        r = requests.get(METEO_URL, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        return parse_weather(data)
    except Exception as e:
        return {"error": str(e), "fallback": True}


def parse_weather(data):
    current = data.get("current", {})
    daily = data.get("daily", {})
    return {
        "temperature": current.get("temperature_2m", 20),
        "humidity": current.get("relative_humidity_2m", 50),
        "precipitation": current.get("precipitation", 0),
        "weather_code": current.get("weather_code", 0),
        "temp_max": daily.get("temperature_2m_max", [20]*7),
        "temp_min": daily.get("temperature_2m_min", [10]*7),
        "precip_sum": daily.get("precipitation_sum", [0]*7),
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M")
    }


def weather_to_tips(weather):
    """将天气数据转化为养护提示"""
    tips = []
    if weather.get("precipitation", 0) > 0:
        tips.append("今日有雨，露养植物可少浇水")
    if weather.get("temperature", 20) < 10:
        tips.append("气温较低，注意防寒，避免浇水")
    if weather.get("humidity", 50) < 30:
        tips.append("空气干燥，可给植物喷雾增湿")
    if weather.get("humidity", 50) > 80:
        tips.append("空气潮湿，注意通风，防止真菌病")
    if weather.get("temperature", 20) > 35:
        tips.append("高温天气，注意遮阴，增加浇水频率")
    return tips if tips else ["今日天气适宜，植物养护正常"]


def get_location_by_ip():
    """通过IP获取大致位置（免费，无需API）"""
    try:
        r = requests.get("https://ipapi.co/json/", timeout=5)
        data = r.json()
        return {"lat": data.get("latitude", 39.9042), "lon": data.get("longitude", 116.4074), "city": data.get("city", "北京")}
    except:
        return {"lat": 39.9042, "lon": 116.4074, "city": "北京"}


def search_city(query, limit=5):
    """通过 Open-Meteo Geocoding API 搜索城市
    
    Args:
        query: 城市名（支持中英文），如 "广州"、"Shanghai"
        limit: 返回结果数量上限
    
    Returns:
        list of dict: [{"name": "广州, 广东, 中国", "lat": 23.13, "lon": 113.26, ...}, ...]
        或 {"error": "..."} 出错时
    """
    if not query or not query.strip():
        return []
    
    # 先查本地预设
    query_lower = query.strip().lower()
    local_matches = []
    for cn_name, (lat, lon) in CITY_PRESETS.items():
        if query_lower in cn_name.lower() or cn_name.lower().startswith(query_lower):
            local_matches.append({
                "name": cn_name,
                "lat": lat,
                "lon": lon,
                "source": "preset"
            })
            if len(local_matches) >= limit:
                return local_matches
    
    # 本地没找到，调用在线 API
    try:
        params = {
            "name": query.strip(),
            "count": limit,
            "language": "zh",
            "format": "json"
        }
        r = requests.get(GEO_URL, params=params, timeout=8)
        r.raise_for_status()
        data = r.json()
        results = data.get("results", [])
        
        # 格式化结果
        formatted = []
        for item in results[:limit]:
            # 构建显示名称：城市, 省/州, 国家
            parts = [item.get("name", "")]
            if item.get("admin1"):
                parts.append(item["admin1"])
            if item.get("country"):
                parts.append(item["country"])
            formatted.append({
                "name": ", ".join(parts),
                "lat": item.get("latitude"),
                "lon": item.get("longitude"),
                "source": "api"
            })
        
        # 合并本地匹配和 API 结果（本地优先）
        all_results = local_matches + formatted
        return all_results[:limit]
        
    except Exception as e:
        # API 失败但本地有结果就返回本地的
        if local_matches:
            return local_matches
        return {"error": f"城市搜索失败: {str(e)}"}


def get_preset_cities():
    """获取常用城市列表（用于下拉选择）"""
    return list(CITY_PRESETS.keys())
