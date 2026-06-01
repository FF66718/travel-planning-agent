import json
from packing_tool import build_packing_payload


def run_case(case_name, weather, days, activities):
    print(f"\n===== {case_name} =====")
    print(f"weather = {weather}")
    print(f"days = {days}")
    print(f"activities = {activities}")

    result = build_packing_payload(weather, days, activities)

    required_keys = ("must_have", "recommended", "optional", "duration_adjustments")
    for key in required_keys:
        assert key in result, f"返回结果缺少字段: {key}"
        assert isinstance(result[key], list), f"{key} 应该是 list 类型"

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        run_case(
            case_name="测试1：晴天高温 + 海边度假 + 摄影 + 5天",
            weather="晴天高温",
            days=5,
            activities=["海边度假", "摄影"],
        )

        run_case(
            case_name="测试2：雨天 + 商务出差 + 2天",
            weather="雨天",
            days=2,
            activities=["商务出差"],
        )

        run_case(
            case_name="测试3：寒冷 + 徒步 + 露营 + 10天",
            weather="寒冷",
            days=10,
            activities=["徒步", "露营"],
        )

        print("\n所有测试运行完成，接口可正常调用。")

    except Exception as e:
        print("\n测试失败：", e)
        raise
