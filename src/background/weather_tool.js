const OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5";
const OPENWEATHER_GEO_URL = "https://api.openweathermap.org/geo/1.0/direct";

// 地理编码缓存
const geocodeCache = new Map();

/**
 * 获取 OpenWeatherMap API Key
 */
async function getApiKey() {
  const result = await chrome.storage.local.get(['OPENWEATHER_API_KEY']);
  const key = result.OPENWEATHER_API_KEY;
  if (!key) {
    throw new Error("OPENWEATHER_API_KEY 未配置");
  }
  return key;
}

/**
 * 地理编码：将地名转换为经纬度
 */
async function geocodeLocation(location, apiKey) {
  const cacheKey = location.trim();
  if (geocodeCache.has(cacheKey)) {
    return geocodeCache.get(cacheKey);
  }

  const queries = [cacheKey];
  const suffixes = ["市", "区", "县", "镇", "乡"];
  for (const suffix of suffixes) {
    if (cacheKey.endsWith(suffix) && cacheKey.length > 2) {
      queries.push(cacheKey.slice(0, -1));
    }
  }
  if (!suffixes.some(s => cacheKey.endsWith(s))) {
    queries.push(cacheKey + "市");
  }

  for (const query of queries) {
    try {
      const url = new URL(OPENWEATHER_GEO_URL);
      url.searchParams.append("q", query);
      url.searchParams.append("limit", "1");
      url.searchParams.append("appid", apiKey);

      const response = await fetch(url);
      if (response.ok) {
        const data = await response.json();
        if (data && data.length > 0) {
          const lat = data[0].lat;
          const lon = data[0].lon;
          const local_name = data[0].local_names?.zh || data[0].name || location;
          const result = { lat, lon, local_name };
          geocodeCache.set(cacheKey, result);
          return result;
        }
      }
    } catch (e) {
      // 忽略请求错误，尝试下一个 query
      console.warn("Geocoding fetch error:", e);
    }
  }
  return null;
}

/**
 * 解析相对日期字符串为 YYYY-MM-DD
 */
function parseDate(dateStr) {
  const today = new Date();
  let targetDate = new Date(today);
  
  const map = {
    "今天": 0,
    "明天": 1,
    "后天": 2,
    "大后天": 3
  };

  if (map[dateStr] !== undefined) {
    targetDate.setDate(today.getDate() + map[dateStr]);
    return targetDate.toISOString().split('T')[0];
  }

  // 尝试解析特定格式
  const parsed = new Date(dateStr);
  if (!isNaN(parsed)) {
    return parsed.toISOString().split('T')[0];
  }
  return today.toISOString().split('T')[0];
}

/**
 * 查询当前天气 (今天)
 */
async function fetchCurrentWeather(location, apiKey) {
  const geo = await geocodeLocation(location, apiKey);
  if (!geo) {
    return { error: `未找到城市 '${location}'，请检查名称是否正确，或尝试使用上级城市名` };
  }

  const url = new URL(`${OPENWEATHER_BASE_URL}/weather`);
  url.searchParams.append("lat", geo.lat);
  url.searchParams.append("lon", geo.lon);
  url.searchParams.append("appid", apiKey);
  url.searchParams.append("units", "metric");
  url.searchParams.append("lang", "zh_cn");

  const response = await fetch(url);
  if (response.status === 401) {
    return { error: "OpenWeatherMap API Key 无效，请检查配置" };
  } else if (!response.ok) {
    return { error: `天气查询失败 (HTTP ${response.status})` };
  }

  const data = await response.json();
  const todayStr = new Date().toISOString().split('T')[0];
  return {
    "城市": geo.local_name,
    "天气状况": data.weather && data.weather.length > 0 ? data.weather[0].description : "未知",
    "当前温度": `${data.main.temp.toFixed(1)}°C`,
    "最高温度": `${data.main.temp_max.toFixed(1)}°C`,
    "最低温度": `${data.main.temp_min.toFixed(1)}°C`,
    "体感温度": `${data.main.feels_like.toFixed(1)}°C`,
    "湿度": `${data.main.humidity}%`,
    "风速": `${data.wind.speed} m/s`,
    "风向": `${data.wind.deg || 0}°`,
    "降水概率": "N/A（当前天气无此数据）",
    "查询日期": todayStr,
    "数据类型": "实时天气",
  };
}

/**
 * 查询天气预报 (非今天)
 */
async function fetchForecastWeather(location, targetDate, apiKey) {
  const geo = await geocodeLocation(location, apiKey);
  if (!geo) {
    return { error: `未找到城市 '${location}'，请检查名称是否正确，或尝试使用上级城市名` };
  }

  const url = new URL(`${OPENWEATHER_BASE_URL}/forecast`);
  url.searchParams.append("lat", geo.lat);
  url.searchParams.append("lon", geo.lon);
  url.searchParams.append("appid", apiKey);
  url.searchParams.append("units", "metric");
  url.searchParams.append("lang", "zh_cn");

  const response = await fetch(url);
  if (response.status === 401) {
    return { error: "OpenWeatherMap API Key 无效，请检查配置" };
  } else if (!response.ok) {
    return { error: `天气预报查询失败 (HTTP ${response.status})` };
  }

  const data = await response.json();
  
  const targetForecasts = data.list.filter(item => item.dt_txt.startsWith(targetDate));
  
  if (targetForecasts.length === 0) {
    return { error: `未找到 ${targetDate} 的天气预报数据（仅支持未来 5 天内查询）` };
  }

  const temps = targetForecasts.map(f => f.main.temp);
  const feels = targetForecasts.map(f => f.main.feels_like);
  const humidity = targetForecasts.map(f => f.main.humidity);
  const windSpeeds = targetForecasts.map(f => f.wind.speed);
  const popList = targetForecasts.map(f => f.pop || 0);

  const maxPop = Math.max(...popList);
  const avgTemp = temps.reduce((a, b) => a + b, 0) / temps.length;
  const maxTemp = Math.max(...temps);
  const minTemp = Math.min(...temps);
  const avgFeels = feels.reduce((a, b) => a + b, 0) / feels.length;
  const avgHum = Math.floor(humidity.reduce((a, b) => a + b, 0) / humidity.length);
  const avgWind = windSpeeds.reduce((a, b) => a + b, 0) / windSpeeds.length;

  // 取第一项，或者尝试找 12:00 的
  let weatherDesc = targetForecasts[0].weather[0].description;
  const noonItem = targetForecasts.find(f => f.dt_txt.includes("12:00:00"));
  if (noonItem) {
    weatherDesc = noonItem.weather[0].description;
  }

  return {
    "城市": geo.local_name,
    "天气状况": weatherDesc,
    "平均温度": `${avgTemp.toFixed(1)}°C`,
    "最高温度": `${maxTemp.toFixed(1)}°C`,
    "最低温度": `${minTemp.toFixed(1)}°C`,
    "体感温度": `${avgFeels.toFixed(1)}°C（平均）`,
    "湿度": `${avgHum}%（平均）`,
    "风速": `${avgWind.toFixed(1)} m/s（平均）`,
    "降水概率": `${(maxPop * 100).toFixed(0)}%`,
    "查询日期": targetDate,
    "数据类型": "天气预报",
  };
}

export async function getWeatherInfo({ location, date = "今天" }) {
  try {
    const apiKey = await getApiKey();
    const targetDate = parseDate(date);
    const todayStr = new Date().toISOString().split('T')[0];

    let result;
    if (targetDate === todayStr) {
      result = await fetchCurrentWeather(location, apiKey);
    } else {
      result = await fetchForecastWeather(location, targetDate, apiKey);
    }
    return JSON.stringify(result, null, 2);
  } catch (e) {
    return JSON.stringify({ error: `天气查询异常：${e.message}` });
  }
}
