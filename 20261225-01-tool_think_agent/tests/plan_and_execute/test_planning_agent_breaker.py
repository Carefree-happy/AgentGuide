
import json

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool

from app.llm import llm
from app.U import invoke_with_retry, CircuitBreaker


# =========================
# 1. 定义工具
# =========================

@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气。"""

    # 模拟主天气 API 故障
    raise TimeoutError("天气 API 请求超时")

    # 正常天气数据
    # weather_data = {
    #     "上海": "晴天，温度 30℃",
    #     "北京": "多云，温度 25℃",
    #     "深圳": "小雨，温度 28℃",
    # }
    # return weather_data.get(city, "暂无天气数据")


@tool
def get_weather_fallback(city: str) -> str:
    """使用备用天气数据源查询天气。"""

    fallback_data = {
        "上海": "晴天，温度 29℃（备用数据源）",
        "北京": "多云，温度 24℃（备用数据源）",
    }

    return fallback_data.get(city, "备用数据源暂无天气数据")


@tool
def recommend_activity(weather: str) -> str:
    """根据天气情况推荐适合的活动。"""

    if "晴天" in weather:
        return "适合户外徒步、骑行和公园散步。"

    elif "雨" in weather:
        return "建议室内运动、阅读或看电影。"

    else:
        return "适合散步、逛博物馆等活动。"

weather_breaker = CircuitBreaker(
    failure_threshold=3,
    recovery_timeout=10,
)

# 主工具注册表
tools = {
    "get_weather": get_weather,
    "recommend_activity": recommend_activity,
}


# =========================
# 2. 生成任务计划
# =========================

def create_plan(task: str) -> list[dict]:

    response = llm.invoke([
        SystemMessage(content="""
你是一个任务规划器。

根据用户任务，拆解出可以执行的工具调用步骤。

可用工具：
1. get_weather(city)：查询城市天气
2. recommend_activity(weather)：根据天气推荐活动

规则：
- 只能使用提供的工具。
- 必须先查询天气，再根据天气推荐活动。
- 返回合法 JSON，不要输出其他内容。

格式：
{
    "steps": [
        {
            "tool": "get_weather",
            "args": {"city": "上海"}
        },
        {
            "tool": "recommend_activity",
            "args": {"weather": "$step_1"}
        }
    ]
}
"""),
        HumanMessage(content=task),
    ])

    data = json.loads(response.content)

    return data["steps"]


# =========================
# 3. 执行任务计划
# =========================

def execute_plan(steps: list[dict]) -> list[dict]:

    results = []

    for index, step in enumerate(steps):

        tool_name = step["tool"]
        args = step["args"].copy()

        # 3.1 替换上一步的执行结果
        for key, value in args.items():

            if isinstance(value, str) and value.startswith("$step_"):

                previous_index = int(value.split("_")[1]) - 1

                if previous_index < 0 or previous_index >= len(results):
                    raise ValueError(
                        f"步骤 {index + 1} 引用了无效步骤：{value}"
                    )

                previous_result = results[previous_index]

                if previous_result["status"] != "success":
                    raise RuntimeError(
                        f"依赖步骤 {previous_index + 1} 执行失败"
                    )

                args[key] = previous_result["result"]

        print(f"\n执行步骤 {index + 1}")
        print(f"工具：{tool_name}")
        print(f"参数：{args}")

        # 3.2 执行主工具 + Retry
        try:

            if tool_name not in tools:
                raise ValueError(f"未知工具：{tool_name}")

            result = invoke_with_retry(
                tools[tool_name],
                args,
                max_retries=3,
                breaker=weather_breaker if tool_name == "get_weather" else None,
            )

        except Exception as e:

            print(
                f"主工具执行失败："
                f"{type(e).__name__}: {e}"
            )

            # 3.3 Fallback：切换备用天气工具
            if tool_name == "get_weather":

                print("切换备用天气工具……")

                try:

                    result = get_weather_fallback.invoke(args)

                    print(f"备用工具执行成功：{result}")

                except Exception as fallback_error:

                    print(
                        f"备用工具执行失败："
                        f"{type(fallback_error).__name__}: "
                        f"{fallback_error}"
                    )

                    results.append({
                        "step": index + 1,
                        "tool": tool_name,
                        "status": "failed",
                        "error": str(fallback_error),
                    })

                    print("任务中止，跳过后续步骤。")
                    break

            else:

                results.append({
                    "step": index + 1,
                    "tool": tool_name,
                    "status": "failed",
                    "error": str(e),
                })

                print("任务中止，跳过后续步骤。")
                break

        # 3.4 统一记录成功结果
        results.append({
            "step": index + 1,
            "tool": tool_name,
            "status": "success",
            "result": result,
        })

        print(f"执行结果：{result}")

    return results


# =========================
# 4. 汇总最终结果
# =========================

def summarize_results(
    task: str,
    results: list[dict],
) -> str:

    response = llm.invoke([
        SystemMessage(content="""
你是一个任务结果汇总助手。

根据任务执行记录回答用户。

规则：
- 只使用执行记录中的真实结果。
- 如果使用了备用数据源，明确说明数据来自备用数据源。
- 如果任务失败，明确说明失败步骤和原因。
- 不要编造未执行的结果。
"""),
        HumanMessage(content=json.dumps({
            "task": task,
            "results": results,
        }, ensure_ascii=False)),
    ])

    return response.content


# =========================
# 5. Agent 主入口
# =========================

def run_planning_agent(task: str):

    print(f"用户任务：{task}")

    # 生成计划
    steps = create_plan(task)

    print("\n========== 任务计划 ==========")
    print(json.dumps(steps, ensure_ascii=False, indent=2))

    # 执行计划
    results = execute_plan(steps)

    print("\n========== 执行记录 ==========")
    print(json.dumps(results, ensure_ascii=False, indent=2))

    # 汇总结果
    answer = summarize_results(task, results)

    print("\n========== 最终回答 ==========")
    print(answer)


# =========================
# 6. 程序入口
# =========================

task = "帮我查询上海天气，并根据天气情况推荐适合的活动。"

run_planning_agent(task)

# PYTHONPATH=. uv run python tests/plan_and_execute/test_planning_agent_breaker.py