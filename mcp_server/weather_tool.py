"""
MCP Server - 天气查询工具

使用 FastMCP 框架封装 OpenWeatherMap API，提供标准化的天气查询 MCP Tool。
"""

import os
import json
from datetime import datetime, timedelta

import requests
from fastmcp import FastMCP

# 创建 MCP Server 实例
mcp = FastMCP("WeatherServer", instructions="提供天气查询服务的 MCP Server")

# OpenWeatherMap API 配置
OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5"
OPENWEATHER_GEO_URL = "https://api.openweathermap.org/geo/1.0/direct"

# 地理编码缓存（避免重复请求）
_geocode_cache: dict[str, tuple[float, float, str]] = {}


def _geocode_location(location: str, api_key: str) -> tuple[float, float, str] | None:
    """
    使用 OpenWeatherMap Geocoding API 将地名转换为经纬度坐标。

    支持任意中文地名：省会、地级市、区、县、镇等。

    Args:
        location: 地名（如 "北京"、"海淀区"、"平遥县"）
        api_key: OpenWeatherMap API Key

    Returns:
        (lat, lon, local_name) 或 None（未找到）
    """
    # 检查缓存
    cache_key = location.strip()
    if cache_key in _geocode_cache:
        return _geocode_cache[cache_key]

    # 尝试不同的查询变体
    queries = [cache_key]
    # 如果带"市"/"区"/"县"后缀，也尝试去掉后缀
    for suffix in ("市", "区", "县", "镇", "乡"):
        if cache_key.endswith(suffix) and len(cache_key) > 2:
            queries.append(cache_key[:-1])
    # 如果不带后缀，尝试加上"市"
    if not any(cache_key.endswith(s) for s in ("市", "区", "县", "省", "镇", "乡")):
        queries.append(cache_key + "市")

    for query in queries:
        try:
            response = requests.get(
                OPENWEATHER_GEO_URL,
                params={"q": query, "limit": 1, "appid": api_key},
                timeout=10,
            )
            if response.status_code == 200:
                data = response.json()
                if data:
                    lat = data[0]["lat"]
                    lon = data[0]["lon"]
                    local_name = data[0].get("local_names", {}).get("zh", data[0].get("name", location))
                    result = (lat, lon, local_name)
                    _geocode_cache[cache_key] = result
                    return result
        except Exception:
            continue

    return None


def _get_api_key() -> str:
    """获取 OpenWeatherMap API Key"""
    key = os.getenv("OPENWEATHER_API_KEY", "")
    if not key or key == "your_openweather_api_key_here":
        raise ValueError("OPENWEATHER_API_KEY 未配置，请在 .env 文件中设置")
    return key


def _parse_date(date_str: str) -> str:
    """
    解析日期描述，返回 YYYY-MM-DD 格式的日期字符串。

    支持：'今天'、'明天'、'后天'、'YYYY-MM-DD' 格式
    """
    today = datetime.now()
    date_map = {
        "今天": today,
        "明天": today + timedelta(days=1),
        "后天": today + timedelta(days=2),
        "大后天": today + timedelta(days=3),
    }

    if date_str in date_map:
        return date_map[date_str].strftime("%Y-%m-%d")

    # 尝试解析 YYYY-MM-DD 格式
    try:
        parsed = datetime.strptime(date_str, "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d")
    except ValueError:
        return today.strftime("%Y-%m-%d")


def _fetch_current_weather(location: str, api_key: str) -> dict:
    """
    调用 OpenWeatherMap Current Weather API 获取当前天气。
    先通过 Geocoding API 解析地名坐标，再用坐标查询天气。
    """
    # 地理编码
    geo = _geocode_location(location, api_key)
    if geo is None:
        return {"error": f"未找到城市 '{location}'，请检查城市名称是否正确，或尝试使用上级城市名"}

    lat, lon, local_name = geo

    url = f"{OPENWEATHER_BASE_URL}/weather"
    params = {
        "lat": lat,
        "lon": lon,
        "appid": api_key,
        "units": "metric",
        "lang": "zh_cn",
    }

    response = requests.get(url, params=params, timeout=10)

    if response.status_code == 401:
        return {"error": "OpenWeatherMap API Key 无效，请检查配置"}
    elif response.status_code != 200:
        return {"error": f"天气查询失败 (HTTP {response.status_code})"}

    data = response.json()

    return {
        "城市": local_name,
        "天气状况": data["weather"][0]["description"] if data.get("weather") else "未知",
        "当前温度": f"{data['main']['temp']:.1f}°C",
        "最高温度": f"{data['main']['temp_max']:.1f}°C",
        "最低温度": f"{data['main']['temp_min']:.1f}°C",
        "体感温度": f"{data['main']['feels_like']:.1f}°C",
        "湿度": f"{data['main']['humidity']}%",
        "风速": f"{data['wind']['speed']} m/s",
        "风向": f"{data['wind'].get('deg', 0)}°",
        "降水概率": "N/A（当前天气无此数据）",
        "查询日期": datetime.now().strftime("%Y-%m-%d"),
        "数据类型": "实时天气",
    }


def _fetch_forecast_weather(location: str, target_date: str, api_key: str) -> dict:
    """
    调用 OpenWeatherMap 5 Day / 3 Hour Forecast API 获取未来天气预报。
    先通过 Geocoding API 解析地名坐标，再用坐标查询天气。
    """
    # 地理编码
    geo = _geocode_location(location, api_key)
    if geo is None:
        return {"error": f"未找到城市 '{location}'，请检查城市名称是否正确，或尝试使用上级城市名"}

    lat, lon, local_name = geo

    url = f"{OPENWEATHER_BASE_URL}/forecast"
    params = {
        "lat": lat,
        "lon": lon,
        "appid": api_key,
        "units": "metric",
        "lang": "zh_cn",
    }

    response = requests.get(url, params=params, timeout=10)

    if response.status_code == 404:
        return {"error": f"未找到城市 '{location}'，请检查城市名称是否正确"}
    elif response.status_code == 401:
        return {"error": "OpenWeatherMap API Key 无效，请检查配置"}
    elif response.status_code != 200:
        return {"error": f"天气预报查询失败 (HTTP {response.status_code})"}

    data = response.json()

    # 筛选目标日期的预报数据
    target_forecasts = []
    for item in data.get("list", []):
        dt_txt = item.get("dt_txt", "")
        if dt_txt.startswith(target_date):
            target_forecasts.append(item)

    if not target_forecasts:
        return {"error": f"未找到 {target_date} 的天气预报数据（仅支持未来 5 天内查询）"}

    # 汇总目标日期的天气数据
    temps = [f["main"]["temp"] for f in target_forecasts]
    feels = [f["main"]["feels_like"] for f in target_forecasts]
    humidity = [f["main"]["humidity"] for f in target_forecasts]
    wind_speeds = [f["wind"]["speed"] for f in target_forecasts]

    # 获取降水概率（如果有）
    pop_list = [f.get("pop", 0) for f in target_forecasts]
    max_pop = max(pop_list) if pop_list else 0

    # 取白天时段（12:00）的天气描述，若无则取第一个
    weather_desc = target_forecasts[0]["weather"][0]["description"]
    for f in target_forecasts:
        if "12:00:00" in f.get("dt_txt", ""):
            weather_desc = f["weather"][0]["description"]
            break

    return {
        "城市": data.get("city", {}).get("name", location),
        "天气状况": weather_desc,
        "平均温度": f"{sum(temps) / len(temps):.1f}°C",
        "最高温度": f"{max(temps):.1f}°C",
        "最低温度": f"{min(temps):.1f}°C",
        "体感温度": f"{sum(feels) / len(feels):.1f}°C（平均）",
        "湿度": f"{sum(humidity) // len(humidity)}%（平均）",
        "风速": f"{sum(wind_speeds) / len(wind_speeds):.1f} m/s（平均）",
        "降水概率": f"{max_pop * 100:.0f}%",
        "查询日期": target_date,
        "数据类型": "天气预报",
    }


@mcp.tool()
def get_weather_info(location: str, date: str = "今天") -> str:
    """
    获取指定城市、指定日期的天气信息。

    Args:
        location: 城市名称，如 "北京", "Shanghai", "深圳"
        date: 日期描述，如 "今天", "明天", "2026-03-24"。默认为 "今天"

    Returns:
        JSON 格式的天气数据，包含天气状况、温度、风力、降水概率等
    """
    try:
        api_key = _get_api_key()
    except ValueError as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)

    target_date = _parse_date(date)
    today = datetime.now().strftime("%Y-%m-%d")

    try:
        if target_date == today:
            result = _fetch_current_weather(location, api_key)
        else:
            result = _fetch_forecast_weather(location, target_date, api_key)

        return json.dumps(result, ensure_ascii=False, indent=2)

    except requests.exceptions.Timeout:
        return json.dumps(
            {"error": "天气服务请求超时，请稍后重试"},
            ensure_ascii=False
        )
    except requests.exceptions.ConnectionError:
        return json.dumps(
            {"error": "无法连接到天气服务，请检查网络连接"},
            ensure_ascii=False
        )
    except Exception as e:
        return json.dumps(
            {"error": f"天气查询异常：{str(e)}"},
            ensure_ascii=False
        )


# 用于直接导入调用的便捷函数（不经过 MCP 协议）
def call_weather_tool(location: str, date: str = "今天") -> str:
    """直接调用天气查询（用于 Agent 内部调度）"""
    return get_weather_info(location=location, date=date)


if __name__ == "__main__":
    # 独立运行时启动 MCP Server
    mcp.run()
