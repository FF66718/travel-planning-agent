import json
import re
from pathlib import Path

CATEGORY_PRIORITY = {
    "optional": 1,
    "recommended": 2,
    "must_have": 3,
}

RESULT_KEYS = ("must_have", "recommended", "optional")


def load_packing_data(data_path="scratch.json"):
    """
    从项目根目录读取 scratch.json
    """
    file_path = Path(__file__).resolve().parent.parent / data_path
    with file_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set)):
        return [str(v).strip() for v in value if str(v).strip()]
    return [str(value).strip()]


def _normalize(text):
    return str(text).strip().lower()


def _matched_by(text, patterns):
    """
    判断 text 是否匹配 patterns 中任意一个关键词
    """
    text = _normalize(text)
    if not text:
        return False

    for pattern in _as_list(patterns):
        pattern = _normalize(pattern)
        if not pattern:
            continue

        if pattern in text:
            return True

        if re.search(r"\b" + re.escape(pattern) + r"\b", text):
            return True

    return False


def _dedupe_keep_order(items):
    seen = set()
    result = []
    for item in items:
        key = _normalize(item)
        if key and key not in seen:
            seen.add(key)
            result.append(item)
    return result


def _safe_get_item_name(item):
    """
    尝试从不同字段中提取物品名
    """
    for key in ("item", "name", "title"):
        value = item.get(key)
        if value:
            return str(value).strip()
    return ""


def _safe_get_category(item):
    """
    兼容不同类别字段
    """
    for key in ("category", "priority", "level"):
        value = item.get(key)
        if value:
            value = _normalize(value)
            if value in CATEGORY_PRIORITY:
                return value
    return "recommended"


def _safe_get_tags(item):
    """
    从不同字段中获取标签
    """
    tags = []
    for key in ("tags", "weather", "activities", "scenes", "keywords"):
        value = item.get(key)
        tags.extend(_as_list(value))
    return _dedupe_keep_order(tags)


def _collect_duration_adjustments(days):
    adjustments = []

    if days is None:
        return adjustments

    if days <= 2:
        adjustments.append("短途出行：衣物和洗漱用品可精简携带。")
    elif 3 <= days <= 5:
        adjustments.append("中短途出行：建议按天数准备换洗衣物。")
    elif 6 <= days <= 9:
        adjustments.append("中长途出行：建议增加换洗衣物，并准备便携洗衣用品。")
    else:
        adjustments.append("长途出行：建议准备更多换洗衣物、常备药品和应急用品。")

    if days >= 7:
        adjustments.append("出行天数较长：建议携带充电器、备用电源及收纳袋。")

    return adjustments


def _default_items_by_weather(weather):
    weather = _normalize(weather)
    result = {key: [] for key in RESULT_KEYS}

    if "雨" in weather:
        result["must_have"].extend(["雨伞", "防水外套"])
        result["recommended"].extend(["防水鞋套"])
    if "冷" in weather or "寒" in weather:
        result["must_have"].extend(["保暖外套", "长裤"])
        result["recommended"].extend(["围巾", "手套"])
    if "高温" in weather or "热" in weather or "晴" in weather:
        result["must_have"].extend(["短袖", "防晒霜"])
        result["recommended"].extend(["太阳镜", "遮阳帽"])

    return result


def _default_items_by_activities(activities):
    result = {key: [] for key in RESULT_KEYS}

    for activity in _as_list(activities):
        act = _normalize(activity)

        if "海边" in act:
            result["must_have"].extend(["泳衣", "拖鞋"])
            result["recommended"].extend(["沙滩巾", "防晒霜"])
        if "摄影" in act:
            result["must_have"].extend(["相机"])
            result["recommended"].extend(["备用电池", "存储卡"])
        if "商务" in act:
            result["must_have"].extend(["商务正装", "笔记本电脑"])
            result["recommended"].extend(["名片", "文件袋"])
        if "徒步" in act:
            result["must_have"].extend(["徒步鞋", "背包"])
            result["recommended"].extend(["登山杖", "护膝"])
        if "露营" in act:
            result["must_have"].extend(["帐篷", "睡袋"])
            result["recommended"].extend(["头灯", "便携炉具"])

    return result


def _merge_result(base, extra):
    for key in RESULT_KEYS:
        base[key].extend(extra.get(key, []))
    return base


def _load_items_from_data():
    """
    尝试从 scratch.json 中提取条目列表。
    兼容：
    1. 顶层就是 list
    2. 顶层是 dict，且 items / packing_items / data 为 list
    """
    try:
        data = load_packing_data()
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        for key in ("items", "packing_items", "data"):
            if isinstance(data.get(key), list):
                return data[key]

    return []


def _match_item(item, weather, activities):
    item_name = _safe_get_item_name(item)
    if not item_name:
        return False

    tags = _safe_get_tags(item)
    if not tags:
        return False

    if weather and _matched_by(weather, tags):
        return True

    for activity in _as_list(activities):
        if _matched_by(activity, tags):
            return True

    return False


def build_packing_payload(weather, days, activities):
    """
    返回结构：
    {
      "must_have": [],
      "recommended": [],
      "optional": [],
      "duration_adjustments": []
    }
    """
    result = {
        "must_have": [],
        "recommended": [],
        "optional": [],
        "duration_adjustments": [],
    }

    # 1. 先加默认规则
    result = _merge_result(result, _default_items_by_weather(weather))
    result = _merge_result(result, _default_items_by_activities(activities))

    # 2. 再尝试从 scratch.json 匹配补充
    items = _load_items_from_data()
    for item in items:
        if not isinstance(item, dict):
            continue

        if _match_item(item, weather, activities):
            item_name = _safe_get_item_name(item)
            category = _safe_get_category(item)
            result[category].append(item_name)

    # 3. 按天数加说明
    result["duration_adjustments"] = _collect_duration_adjustments(days)

    # 4. 去重
    for key in RESULT_KEYS:
        result[key] = _dedupe_keep_order(result[key])

    return result
