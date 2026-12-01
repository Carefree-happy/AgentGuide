from app.tools import ToolExecutor
from app.search import search  # 你写好的firecrawl search函数
from app.client import OpenAICompatibleClient
from app.settings import get_llm_config
from app.agents import ReActAgent, PlanAndSolveAgent, ReflectionAgent

executor = ToolExecutor()
# 注册搜索工具，ToolExecutor内部要存好：名字 -> 函数 + 描述
executor.registerTool(
    name="search",
    func=search,
    description="联网搜索工具，输入搜索query字符串，返回网页摘要列表"
)

cfg = get_llm_config()
llm = OpenAICompatibleClient(
    model=cfg.model_id,
    baseUrl=cfg.base_url,
    apiKey=cfg.key.get_secret_value()
)

# 第一种：ReAct 反应式的、步进决策的智能体范式
# agent = ReActAgent(
#     llm_client=llm,
#     tool_executor=executor,
#     max_steps=5
# )

# 第二种：PlanAndSolve 可视化规划与解决的智能体范式
# agent = PlanAndSolveAgent(llm_client=llm)

# 第三种：Reflection 反思式的智能体范式
agent = ReflectionAgent(llm_client=llm)

ans = agent.run("faiss HNSW 和 IVFPQ 有什么区别？")
print("最终回答：", ans)

# from app.tools import ToolExecutor
# from app.search import search

# --- 工具初始化与使用示例 ---
# if __name__ == '__main__':
#     # 1. 初始化工具执行器
#     toolExecutor = ToolExecutor()

#     # 2. 注册我们的实战搜索工具
#     search_description = "一个网页搜索引擎。当你需要回答关于时事、事实以及在你的知识库中找不到的信息时，应使用此工具。"
#     toolExecutor.registerTool("Search", search_description, search)
    
#     # 3. 打印可用的工具
#     print("\n--- 可用的工具 ---")
#     print(toolExecutor.getAvailableTools())

#     # 4. 智能体的Action调用，这次我们问一个实时性的问题
#     print("\n--- 执行 Action: Search['英伟达最新的GPU型号是什么'] ---")
#     tool_name = "Search"
#     tool_input = "英伟达最新的GPU型号是什么"

#     tool_function = toolExecutor.getTool(tool_name)
#     if tool_function:
#         observation = tool_function(tool_input)
#         print("--- 观察 (Observation) ---")
#         print(observation)
#     else:
#         print(f"错误:未找到名为 '{tool_name}' 的工具。")


