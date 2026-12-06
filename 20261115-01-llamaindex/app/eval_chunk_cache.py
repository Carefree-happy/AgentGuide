# eval_chunk_cache.py
import json
import numpy as np
import tiktoken
from pathlib import Path
from llama_index.core.schema import TextNode, Document

# ========== 配置（和主脚本保持一致） ==========
CACHE_DIR = Path("./cache")
DOCS_CACHE_PATH = CACHE_DIR / "docs_cache.json"
NODES_CACHE_PATH = CACHE_DIR / "nodes_all_cache.json"
ENC = tiktoken.get_encoding("cl100k_base")
SHORT_THRESHOLD = 60    # 碎片阈值 token
LONG_THRESHOLD = 800    # 超长阈值 token
SAMPLE_COUNT = 3        # 每个拆分器抽样预览几条
# =============================================

def calc_token_len(text: str) -> int:
    return len(ENC.encode(text))

def load_cached_docs() -> list[Document]:
    with open(DOCS_CACHE_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [Document.model_validate(item) for item in raw]

def load_cached_nodes() -> dict:
    """读取nodes_all_cache.json，返回 {name: node_list}"""
    with open(NODES_CACHE_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    result = {}
    for key, items in raw.items():
        node_list = [TextNode.model_validate(i) for i in items]
        result[key] = node_list
    return result

def evaluate_node_set(nodes: list[TextNode], name: str):
    lengths = [calc_token_len(n.text) for n in nodes]
    arr = np.array(lengths)
    total = len(arr)
    short_cnt = np.sum(arr < SHORT_THRESHOLD)
    long_cnt = np.sum(arr > LONG_THRESHOLD)

    metrics = {
        "name": name,
        "count": total,
        "mean_token": round(float(arr.mean()), 1),
        "median_token": round(float(np.median(arr)), 1),
        "min_token": int(arr.min()),
        "max_token": int(arr.max()),
        "std_token": round(float(arr.std()), 1),
        "short_cnt": int(short_cnt),
        "short_ratio": round(short_cnt / total * 100, 1),
        "long_cnt": int(long_cnt),
        "long_ratio": round(long_cnt / total * 100, 1),
    }
    return metrics

def preview_sample(nodes: list[TextNode], name: str, take: int):
    print(f"\n===== 【{name}】抽样预览（{take}条） =====")
    for idx, n in enumerate(nodes[:take]):
        tl = calc_token_len(n.text)
        print(f"\nSample {idx} | token={tl}")
        print("meta:", n.metadata)
        print("content:", n.text[:350] + ("..." if len(n.text) > 350 else ""))

def print_markdown_table(metric_list):
    """打印markdown对比表格，方便复制到笔记"""
    header = "|拆分器|节点数|均值token|中位数|min|max|std|碎片(<60)占比|超长(>800)占比|\n"
    sep = "|---|---|---|---|---|---|---|---|\n"
    rows = []
    for m in metric_list:
        row = (
            f"| {m['name']} | {m['count']} | {m['mean_token']} | {m['median_token']} "
            f"| {m['min_token']} | {m['max_token']} | {m['std_token']} "
            f"| {m['short_ratio']}% | {m['long_ratio']}% |"
        )
        rows.append(row)
    print("\n## 指标汇总表\n")
    print(header + sep + "\n".join(rows))

if __name__ == "__main__":
    if not DOCS_CACHE_PATH.exists() or not NODES_CACHE_PATH.exists():
        print("❌ 缓存文件不存在！请先运行主脚本生成缓存")
        exit(1)

    print("✅ 加载缓存文档（仅用于校验，本次评估不使用docs）")
    docs = load_cached_docs()
    print(f"文档总数：{len(docs)}")

    print("\n✅ 加载分块节点缓存")
    node_dict = load_cached_nodes()
    print("已加载拆分器类型：", list(node_dict.keys()))

    metric_result = []
    for splitter_name, node_list in node_dict.items():
        m = evaluate_node_set(node_list, splitter_name)
        metric_result.append(m)
        preview_sample(node_list, splitter_name, SAMPLE_COUNT)

    print_markdown_table(metric_result)
