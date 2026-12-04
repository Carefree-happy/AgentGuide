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

# Day 1：应用启动和路由注册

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

# Day 2：请求参数解析

<!-- 转换本地依赖:检查环境 -->
``` shell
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
## 一、核心概览

FastAPI 的请求参数解析分为两个主要阶段：

1. **路由注册阶段**：分析路由函数的签名，识别参数来源，构建参数模型和依赖关系。
2. **请求执行阶段**：接收真实 HTTP 请求，提取参数值，进行类型转换和校验，完成依赖注入，最终调用路由函数。

核心思想：

> 注册阶段确定参数如何解析，请求阶段负责获取真实数据并完成解析。

整体执行链路：

```text
路由注册阶段（Import / 启动时）
    |
    v
add_api_route()
    |
    v
APIRoute.__init__()
    |
    +--> 构建路由信息
    |
    +--> _populate_api_route_state()
    |
    +--> get_dependant()
            |
            +--> get_typed_signature()
            |       读取 endpoint 函数签名
            |
            +--> analyze_param()
                    分析单个参数
                    识别 Path / Query / Body / Header / Cookie / Depends
    |
    v
生成 Dependant 依赖模型
    |
    v
准备请求处理 Handler
    |
    |
    v
请求执行阶段（每次请求）
    |
    v
get_request_handler()
    |
    v
solve_dependencies()
    |
    +--> 解析依赖项
    |
    +--> request_params_to_args()
    |       解析 Path / Query / Header / Cookie
    |
    +--> request_body_to_args()
    |       解析 Body
    |
    +--> 汇总 values 和 errors
    |
    v
判断是否存在校验错误
    |
    +--> 有错误：RequestValidationError
    |               |
    |               v
    |       request_validation_exception_handler
    |               |
    |               v
    |             HTTP 422
    |
    +--> 无错误：调用 endpoint
                    |
                    v
                 返回响应
```

---

## 二、路由注册阶段：构建路由与参数模型

### 1. 路由注册入口

关键调用链：

```text
@app.get() / @app.post()
    |
    v
api_route()
    |
    v
add_api_route()
    |
    v
route_class（通常为 APIRoute）
    |
    v
APIRoute.__init__()
```

主要职责：

- 注册 URL 路径和 HTTP Method。
- 保存 endpoint 路由处理函数。
- 设置 response_class 等路由配置。
- 构建路由匹配所需的信息。
- 分析 endpoint 参数。
- 构建依赖模型 Dependant。
- 准备请求处理 Handler。

注意：

装饰器本质上是路由注册的入口，不是请求处理逻辑本身。

### 2. 参数分析入口：get_dependant()

源码位置：

`fastapi/dependencies/utils.py`

核心函数：

- `get_typed_signature()`
- `get_dependant()`
- `analyze_param()`
- `_get_body_field()`

调用关系：

```text
get_dependant()
    |
    +--> get_typed_signature()
    |       获取 endpoint 函数签名
    |
    +--> 遍历函数参数
            |
            v
        analyze_param()
            |
            +--> 读取参数名称
            +--> 读取类型注解
            +--> 读取默认值
            +--> 解析 Annotated
            +--> 识别 Param / Body / Depends
            +--> 推断参数来源
            +--> 创建 ModelField
```

`get_dependant()` 是参数分析的主要入口。

它会遍历路由函数的参数，调用 `analyze_param()` 分析每一个参数，并将分析结果保存到 Dependant 对象中。

### 3. 参数来源推断规则

当参数没有显式声明来源时，FastAPI 会根据路由路径、类型信息等进行推断。

| 参数情况 | 默认来源 |
|---|---|
| 参数名称存在于路由 `{xxx}` 中 | Path |
| 普通标量类型（int、str、float、bool 等） | Query |
| Pydantic BaseModel | Body |
| 显式声明 Query() | Query |
| 显式声明 Path() | Path |
| 显式声明 Header() | Header |
| 显式声明 Body() | Body |
| 显式声明 Depends() | 依赖注入 |

注意：

以上是常见规则的概括。FastAPI 还会处理文件、表单、特殊类型以及其他参数声明情况。

### 4. Annotated 元数据提取

关键函数：

`analyze_param()`

示例：

```python
from typing import Annotated
from fastapi import Query

def get_users(
    age: Annotated[int, Query(ge=18)]
):
    pass
```

Annotated 的结构：

```text
Annotated[int, Query(ge=18)]
    |
    +--> int
    |     实际业务类型
    |
    +--> Query(ge=18)
          参数元数据
```

FastAPI 主要完成以下工作：

1. 判断参数注解是否为 Annotated。
2. 提取实际类型。
3. 读取附加元数据。
4. 筛选 FastAPI 支持的参数声明。
5. 识别 Query、Path、Header、Body、Depends 等标记。
6. 创建对应的参数描述对象。
7. 将函数参数默认值与参数声明结合。

Annotated 的核心价值：

**将业务类型与参数元数据分离，让类型声明和参数约束更加清晰。**

### 5. 注册阶段的最终产物

路由注册完成后，FastAPI 已经知道：

- 路由函数有哪些参数。
- 每个参数的类型。
- 每个参数来自哪里。
- 每个参数的默认值。
- 每个参数的校验规则。
- 参数之间的依赖关系。

这些信息被组织到 Dependant 及相关 ModelField 等对象中。

此时还没有真实请求参数值。

---

## 三、请求执行阶段：提取参数与校验

### 1. 请求处理入口

请求执行阶段的主要调用链：

```text
HTTP Request
    |
    v
get_request_handler()
    |
    v
solve_dependencies()
    |
    v
参数解析与依赖求解
```

`get_request_handler()` 负责构建请求处理逻辑。

`solve_dependencies()` 是请求阶段的核心求解器，负责协调参数解析和依赖执行。

### 2. request_params_to_args()

源码位置：

`fastapi/dependencies/utils.py`

主要处理：

- Path
- Query
- Header
- Cookie

函数签名：

```python
def request_params_to_args(
    fields,
    received_params,
) -> tuple[dict, list]:
```

输入：

- fields：注册阶段构建的 ModelField 参数描述。
- received_params：HTTP 请求中实际收到的参数数据。

输出：

- values：解析成功的参数字典。
- errors：参数校验失败的错误列表。

核心执行过程：

```text
初始化 values 和 errors
    |
    v
遍历所有 ModelField
    |
    v
判断是否为组合参数模型
    |
    +--> 是：交给组合参数解析方法
    |
    +--> 否：
           |
           v
       获取参数别名
           |
           v
       从 HTTP 请求中提取原始值
           |
           v
       获取参数来源信息
           |
           v
       调用参数校验方法
           |
           +--> 校验成功：保存到 values
           |
           +--> 校验失败：保存到 errors
    |
    v
返回 values 和 errors
```

关键设计：

**先提取请求原始值，再根据注册阶段生成的 ModelField 进行类型转换和校验。**

例如：

```text
HTTP Query 参数：
age = "25"

参数定义：
age: int

校验结果：
age = 25
```

### 3. request_body_to_args()

主要负责请求体参数解析。

处理流程：

```text
接收请求体数据
    |
    v
根据 Body 参数定义提取数据
    |
    v
调用参数校验机制
    |
    +--> 成功：保存到 values
    |
    +--> 失败：保存到 errors
    |
    v
返回 values 和 errors
```

它与 request_params_to_args() 的区别：

| 函数 | 主要处理的数据 |
|---|---|
| request_params_to_args() | Path / Query / Header / Cookie |
| request_body_to_args() | Body |

两者都依赖注册阶段构建的参数描述信息。

---

## 四、solve_dependencies()：参数与依赖统一求解

`solve_dependencies()` 不只是调用参数解析函数，它还负责整个依赖树的递归解析和执行。

主要职责：

1. 递归处理子依赖。
2. 执行依赖函数。
3. 处理依赖缓存。
4. 解析 Path、Query、Header、Cookie 参数。
5. 解析 Body 参数。
6. 处理 Request、Response 等特殊参数。
7. 合并解析成功的参数。
8. 收集所有解析错误。
9. 返回 SolvedDependency。

核心逻辑：

```text
solve_dependencies()
    |
    v
初始化 values、errors
    |
    v
递归解析依赖树
    |
    v
执行依赖函数并保存结果
    |
    v
解析 Path 参数
    |
    v
解析 Query 参数
    |
    v
解析 Header 参数
    |
    v
解析 Cookie 参数
    |
    v
解析 Body 参数
    |
    v
合并 values
    |
    v
汇总 errors
    |
    v
返回 SolvedDependency
```

SolvedDependency 保存的不仅是 values 和 errors，还包括后台任务、响应对象等请求处理所需的信息。

---

## 五、参数校验失败：错误收集与异常处理

### 1. 错误收集机制

`request_params_to_args()` 和 `request_body_to_args()` 不会因为某个参数校验失败就立即终止全部解析。

它们分别收集：

- 成功解析的参数。
- 校验失败的错误。

随后由 `solve_dependencies()` 汇总错误。

### 2. 最终异常处理

核心逻辑：

```python
if solved_result.errors:
    raise RequestValidationError(solved_result.errors)
```

执行过程：

```text
参数解析
    |
    v
收集各类参数错误
    |
    v
solve_dependencies()
    |
    v
生成 SolvedDependency
    |
    v
判断 errors 是否为空
    |
    +--> 不为空
    |       |
    |       v
    |   RequestValidationError
    |       |
    |       v
    |   request_validation_exception_handler
    |       |
    |       v
    |   返回 HTTP 422
    |
    +--> 为空
            |
            v
        调用 endpoint
```

核心结论：

**参数校验失败时，FastAPI 会先完成错误汇总，再抛出 RequestValidationError，正常情况下不会调用用户定义的 endpoint 函数。**

---

## 六、核心源码索引

| 源码文件 | 关键函数 / 类 | 主要职责 |
|---|---|---|
| `fastapi/routing.py` | `add_api_route()` | 注册路由 |
| `fastapi/routing.py` | `APIRoute.__init__()` | 初始化路由 |
| `fastapi/routing.py` | `get_request_handler()` | 构建请求处理逻辑 |
| `fastapi/dependencies/utils.py` | `get_typed_signature()` | 获取函数签名 |
| `fastapi/dependencies/utils.py` | `get_dependant()` | 构建依赖模型 |
| `fastapi/dependencies/utils.py` | `analyze_param()` | 分析参数来源 |
| `fastapi/dependencies/utils.py` | `_get_body_field()` | 处理 Body 参数模型 |
| `fastapi/dependencies/utils.py` | `request_params_to_args()` | 解析 URL、Header、Cookie 参数 |
| `fastapi/dependencies/utils.py` | `request_body_to_args()` | 解析请求体 |
| `fastapi/dependencies/utils.py` | `solve_dependencies()` | 统一求解依赖和参数 |
| `fastapi/exception_handlers.py` | `request_validation_exception_handler()` | 处理参数校验异常 |

注：具体函数、类和内部实现可能随 FastAPI 版本变化，阅读源码时应以当前安装版本为准。

---

## 七、最终总结

FastAPI 的请求参数处理机制可以归纳为三个核心阶段：

### 第一阶段：注册阶段——分析与构建

通过 `get_dependant()` 和 `analyze_param()` 分析 endpoint 函数签名，识别参数来源、类型和校验规则，构建 Dependant 和 ModelField。

### 第二阶段：请求阶段——提取与校验

通过 `solve_dependencies()` 协调参数解析，使用 `request_params_to_args()` 和 `request_body_to_args()` 提取真实请求数据，并进行类型转换和校验。

### 第三阶段：结果阶段——注入或异常

如果参数校验成功，将解析结果传递给 endpoint；如果存在错误，则抛出 `RequestValidationError`，最终由异常处理器返回 422 响应。

**最重要的设计思想：**

- 注册阶段负责分析规则。
- 请求阶段负责执行规则。
- ModelField 保存参数解析所需的信息。
- Dependant 组织参数与依赖关系。
- solve_dependencies 统一协调参数和依赖求解。
- RequestValidationError 负责将校验失败交给异常处理机制。

# Day 3：Pydantic 数据校验

# 安装依赖

``` shell
# 检查 Rust
rustc --version
cargo --version
# 安装 Maturin
python -m pip install maturin

# 进入源码目录
cd pydantic-core
# 编译并安装到当前虚拟环境
maturin develop

类型与字段定义	BaseModel、Field、Annotated、FieldInfo
Schema 生成	GenerateSchema、__get_pydantic_core_schema__
递归模型	definition_reference_schema、model_rebuild
延迟构建	MockValSer、__pydantic_complete__
校验器创建	create_schema_validator、SchemaValidator
插件机制	PydanticPluginProtocol、生命周期 handler
运行时校验	validate_python、validate_assignment
序列化机制	TypeAdapter、SchemaSerializer、dump_python
FastAPI 集成	ModelField、请求校验、响应校验、422 / 500

三层架构认识：
1. 声明层：Python 类型注解和 Field 元数据如何表达数据规则。
2. 构建层：Pydantic 如何把声明转换为 CoreSchema，再编译成 Validator / Serializer。
3. 执行层：数据如何进入校验器、产生结果，以及如何被 FastAPI 集成到 HTTP 请求和响应中。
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
