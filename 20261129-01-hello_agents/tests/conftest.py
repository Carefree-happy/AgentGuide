import pytest
from fastapi.testclient import TestClient
from app.settings import _llm_config_pool, _emb_config_pool

from app.main import app


# @pytest.fixture(scope="session")
# def client():
#     with TestClient(app) as c:
#         yield c

# # 自动重置缓存
# @pytest.fixture(autouse=True)
# def clear_config_pool():
#     _llm_config_pool.clear()
#     _emb_config_pool.clear()
#     yield

import pytest
from app.settings import _llm_config_pool, _emb_config_pool, get_root_config

@pytest.fixture(autouse=True)
def reset_all_config_cache():
    print("\n====== 🧹 fixture 开始执行：清空缓存 ======")
    _llm_config_pool.clear()
    _emb_config_pool.clear()
    get_root_config.cache_clear()
    print(f"清空后 llm pool keys: {list(_llm_config_pool.keys())}")
    yield
    print("====== 🧹 fixture 后置清理 ======")
    _llm_config_pool.clear()
    _emb_config_pool.clear()
    get_root_config.cache_clear()