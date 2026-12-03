from fastapi import FastAPI
import inspect
from fastapi.routing import APIRoute

app = FastAPI()

print("1. 模块开始执行")
def get_task(task_id: int, name: str = "demo"):
    pass

signature = inspect.signature(get_task)

for name, param in signature.parameters.items():
    print(
        "参数名称:", name,
        "类型:", param.annotation,
        "默认值:", param.default
    )

# 动态添加的处理函数
def dynamic_handler():
    return {"msg": "this is dynamic route"}

# 运行时注册
def add_dynamic_route():
    route = APIRoute(path="/dynamic", endpoint=dynamic_handler, methods=["GET"])
    app.routes.append(route)

add_dynamic_route()

print("2. 路由注册完成")
print("3. 当前路由列表：")
@app.get("/")
def test():
    print("4. Endpoint 被执行")
    return {"ok": True}

for route in app.routes:
    print(
        type(route).__name__,
        getattr(route, "path", "-"),
        getattr(route, "name", "-"),
        getattr(route, "methods", None)
    )