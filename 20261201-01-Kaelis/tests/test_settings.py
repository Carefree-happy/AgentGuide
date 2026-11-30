# test_settings.py
from app.settings import get_llm_config, get_embedding_config, _llm_config_pool, settings

def test_get_llm_config_lazy():
    qiniu_cfg = get_llm_config("qiniu")
    print("base_url:", qiniu_cfg.base_url)
    print("model_id:", qiniu_cfg.model_id)
    print("key掩码展示:", qiniu_cfg.key)
    print("key明文:", qiniu_cfg.key.get_secret_value())

    qiniu_cfg2 = get_llm_config("qiniu")
    print(qiniu_cfg is qiniu_cfg2)

    assert qiniu_cfg is qiniu_cfg2
    assert qiniu_cfg.key.get_secret_value() is not None


def test_get_embedding_config():
    zhipu_cfg = get_embedding_config("zhipu")
    print("embedding base_url:", zhipu_cfg.base_url)
    print("embedding model_id:", zhipu_cfg.model_id)
    print("embedding key掩码:", zhipu_cfg.key)

    zhipu_cfg2 = get_embedding_config("zhipu")
    print(zhipu_cfg is zhipu_cfg2)
    assert zhipu_cfg is zhipu_cfg2
    print("✅ test_get_embedding_config 测试通过！缓存单例生效")

def test_case_a_qiniu():
    """用例A：先拿 qiniu"""
    print(f"\n===== test_case_qiniu 开始，当前缓存池：{_llm_config_pool.keys()} =====")
    cfg1 = get_llm_config("qiniu")
    cfg2 = get_llm_config("qiniu")
    assert cfg1 is cfg2
    print("✅ test_case_a_qiniu 单例校验通过")

def test_case_b_deepseek_stale():
    """用例B：预期重新加载配置，但是拿到了上一个用例残留缓存！"""
    print(f"\n===== test_case_deepseek_stale 开始，当前缓存池：{_llm_config_pool.keys()} =====")
    # 这里你以为会重新加载yaml、重新构造，实际直接读缓存
    cfg = get_llm_config("deepseek")
    print("✅ 直接复用了上一个用例留下的缓存实例，没有重新加载！")
    assert cfg is not None

def test_settings_load_env():
    """验证 BaseSettings 自动读取 .env 的环境变量"""
    print(f"\nTAVILY_API_KEY = {settings.TAVILY_API_KEY}")
    print(f"VECTOR_STORE_PATH = {settings.VECTOR_STORE_PATH}")

    # 校验不为空
    assert settings.TAVILY_API_KEY is not None
    assert len(settings.TAVILY_API_KEY) > 0

    # 校验路径
    assert settings.VECTOR_STORE_PATH == "/app/vector_store/index.faiss"

    print("✅ Settings 读取 .env 测试通过")