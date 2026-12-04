**第一周任务计划**
1. Day 1：应用启动和路由注册
   - 创建 FastAPI 实例
   - 注册 GET / POST 路由
   - 理解装饰器
   - 理解 FastAPI 与 Starlette 的继承关系
   研究源码：FastAPI、APIRouter
2. Day 2：请求参数解析
   - Path
   - Query
   - Header
   - Body
   - Annotated
   研究问题：FastAPI 如何判断参数来自 URL、请求头还是请求体？
3. Day 3：Pydantic 数据校验
   - BaseModel
   - Field
   - Optional
   - Validator
   - Response Model
   研究问题：Python 类型注解如何变成实际的数据校验规则？
4. Day 4：APIRouter 和模块化
   - 拆分路由
   - include_router
   - 路由前缀
   - tags
   - OpenAPI 文档
   研究问题：include_router 到底做了什么？
5. Day 5：完整请求生命周期
   - 请求进入 ASGI
   - 路由匹配
   - 参数解析
   - Endpoint 执行
   - Response 序列化
   研究问题：一次 HTTP 请求究竟经过了哪些函数？

## FastAPI() 创建的到底是什么对象？

- `FastAPI()` 返回的是一个 **FastAPI 实例（`fastapi.applications.FastAPI` 类的对象）**。

## @app.get() 是如何注册路由的？

- @app.get("/") 本质上是一个装饰器调用。

## 为什么函数定义完成后，路由就能被注册？

- Python 装饰器是在模块执行过程中运行的，不是在 HTTP 请求到来时才运行的。

- 路由注册阶段:Python 加载模块 -> 创建函数对象 -> 执行装饰器 -> 注册路由 -> 模块执行结束。

## task_id: int 是如何实现类型转换的？

- FastAPI 会读取函数的类型注解，并结合请求参数的位置和声明方式，构建参数解析和校验逻辑。

## 如果传入 abc，为什么会返回 422？

- HTTP 请求调用接口 ≠ Python 直接调用函数，中间会有数据转换

## 返回字典后，谁负责将其转换成 JSON？

- FastAPI 负责处理 Endpoint 返回值，并根据响应配置完成必要的校验、序列化，再通过 Starlette 的 Response 机制生成 HTTP 响应。

## /docs 页面是如何生成的？

- FastAPI 收集已经注册的路由。
- 根据路由和参数信息生成 OpenAPI Schema。
- Swagger UI 根据 OpenAPI Schema 展示接口文档。

## FastAPI 和 Uvicorn 分别负责什么？

- FastAPI	    Web 应用框架
- Starlette	    ASGI 应用基础能力
- Uvicorn	    ASGI 服务器
- HTTP Client	发起 HTTP 请求

Day 2：请求参数解析

# 转换本地依赖
``` Bash
# 检查环境
mise --version
uv --version
python --version
# 创建项目本地 Python 环境
mise use python@3.13
uv venv --python "$(mise which python)" .venv
source .venv/bin/activate
# 检查
which python
- /Users/blackode/workspace/learning/AgentGuide/20261113-01-fast_api/.venv/bin/python
窜台就重启
```

``` 
@app.get("/") 
    ↓
FastAPI.get()
    ↓
api_route()
    ↓
add_api_route()
    ↓
APIRoute(...)
    ↓
get_dependant()
    ↓
app.routes

fastapi.dependencies.utils    analyze_param()
``` 



# FastAPI() 创建的到底是什么对象？
## 1. 它解决什么问题？
`FastAPI()` 返回的是一个 **FastAPI 实例（`fastapi.applications.FastAPI` 类的对象）**。
解决的问题：
- 统一封装 Web 应用生命周期：路由注册、请求解析、参数校验、依赖注入、异常处理、文档生成、中间件、响应序列化；
- 同时支持同步路由、异步路由，适配 IO 密集场景；
- 基于 Pydantic 自动做请求体 / 查询参数校验；
- 标准化 OpenAPI，自动生成 `docs`、`redoc` 接口文档；
- 对接 ASGI 规范（uvicorn 等 ASGI Server 可以跑它），不自己实现底层 TCP、HTTP 解析。
> 
> 区分：它**不是 HTTP 服务器**，只是一个 ASGI Application，交给 uvicorn 这类 ASGI 服务去接收连接、解析 http。
## 2. 使用方式
``` python
from fastapi import FastAPI
# 实例化应用对象
app = FastAPI()
# 在 app 对象上注册路由
@app.get("/hello")
def hello():
    return {"msg": "hello"}
```
`@app.get`、`@app.post` 是实例方法，本质是把路由信息存入这个 app 内部的路由表。
启动：`uvicorn main:app --reload`，uvicorn 拿到这个 `app`，作为 ASGI 应用运行。

## 3. 核心设计思想
1. **依赖声明与依赖执行分离（你写的这条）**：`Depends` 只是标记依赖，声明 “我需要这个依赖”；框架在请求到来时才解析、执行、注入；
2. **声明式参数校验**：在函数签名声明类型，而不是手动写 `if` 判断；
3. **兼容同步 + 异步**：路由可以是 `def` 或 `async def`，框架自动适配；
4. **OpenAPI 优先**：路由、参数、返回模型同时用来生成接口文档；
5. **ASGI 标准契约**：对外暴露 `__call__`，满足 ASGI 规范，和服务解耦。
## 4. 核心源码
``` shell
# 伪源码示意
class FastAPI(Starlette):
    def __init__(self, ...):
        super().__init__(...)
        self.openapi_version = "3.1.0"
        self.routes = []          # 存放所有路由
        self.dependency_overrides = {}  # 依赖覆盖，测试常用
        self.openapi_schema = None

    def get(self, path: str, ...):
        # 装饰器，注册 GET 路由
        def decorator(func):
            route = Route(path, func, methods=["GET"])
            self.routes.append(route)
            return func
        return decorator

    # ASGI 入口：uvicorn 会调用这个
    async def __call__(self, scope, receive, send):
        await self.router(scope, receive, send)
```
类路径：`fastapi.applications.FastAPI`，继承自 `Starlette`（底层 ASGI web 框架）
关键点：
- FastAPI 大量复用 Starlette 的路由、中间件、ASGI 调度；
- 额外增加：参数解析、Pydantic 校验、Depends 依赖解析、OpenAPI 文档生成。

## 5. 执行流程
1. uvicorn 收到 TCP 连接，解析 HTTP，构造 ASGI `scope`；
2. 调用 `app(scope, receive, send)`，进入 FastAPI / Starlette 路由；
3. 匹配请求 path + method 找到对应的 `Route`；
4. 解析路由函数签名：path 参数、query、body、`Depends` 依赖；
5. **递归解析依赖**：同步依赖直接调用，异步依赖 `await`；同一个请求内依赖缓存；
6. 参数校验（Pydantic），校验失败直接返回 422；
7. 执行路由函数（同步丢线程池，异步直接 await）；
8. 路由返回值自动序列化；
9. 走中间件，通过 `send` 返回 HTTP 响应给客户端。

## 6. 实验验证
直接打印、看类型，验证它是类实例、ASGI app：
``` shell
from fastapi import FastAPI

app = FastAPI()
print(type(app))
print(hasattr(app, "__call__"))  # ASGI 标准入口
print(app.routes)

@app.get("/")
def test():
    return {"ok": True}

print(app.routes)  # 可以看到已经注册进去的路由
```
运行后可以观察：
- `type(app)` → `<class 'fastapi.applications.FastAPI'>`
- `app` 具备 `__call__`，满足 ASGI 规范；
- 装饰器只是把路由追加进 `app.routes`，函数定义阶段不会执行路由逻辑。
补充验证：
- 访问 `/docs`：app 内部自动生成 openapi 文档；
- 写一个 `Depends` 依赖，打印日志，确认：**依赖不是定义阶段执行，是请求到来才跑**。

## 7. 我的理解
`FastAPI()` 创建出来的是一个**管理全部路由、依赖、文档、中间件的 ASGI 应用实例**，它不是服务器。
它把 “路由声明、参数校验、依赖注入、返回序列化” 打包在一起；依靠装饰器注册路由，依靠请求生命周期自动解析依赖。
它建立在 Starlette 之上，所以天生支持 ASGI，既能跑异步协程路由，也能安全处理同步阻塞路由。
`Depends` 是它最有特色的部分：只声明依赖需求，把依赖什么时候跑、怎么注入交给框架，实现解耦，方便单元测试替换依赖。
