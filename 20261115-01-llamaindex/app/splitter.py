import os
import json
from pathlib import Path
from llama_index.core import SimpleDirectoryReader
from llama_index.core.node_parser import (
    TokenTextSplitter,
    SentenceSplitter,
    SemanticSplitterNodeParser,
    MarkdownNodeParser,
)
from llama_index.core.schema import BaseNode, Document
from dotenv import load_dotenv

from llm import ZHIPU_EMBEDDING
# ===================== 配置区 =====================
DATA_DIR = "./files"
CACHE_DIR = "./cache"
os.makedirs(CACHE_DIR, exist_ok=True)

DOCS_CACHE_PATH = Path(CACHE_DIR) / "docs_cache.json"
NODES_CACHE_PATH = Path(CACHE_DIR) / "nodes_all_cache.json"

CHUNK_SIZE = 512
CHUNK_OVERLAP = 100
# ==================================================

def save_nodes_to_json(nodes: list[BaseNode], path: Path):
    data = [node.model_dump() for node in nodes]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_nodes_from_json(path: Path) -> list[BaseNode]:
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [BaseNode.model_validate(item) for item in raw]

def save_docs_to_json(docs: list[Document], path: Path):
    data = [doc.model_dump() for doc in docs]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_docs_from_json(path: Path) -> list[Document]:
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return [Document.model_validate(item) for item in raw]

def preview_nodes(nodes, take=2):
    for i, n in enumerate(nodes[:take]):
        print(f"\n--- Node {i} ---")
        print("metadata:", n.metadata)
        print("content:", n.text[:300], "...")

if DOCS_CACHE_PATH.exists():
    print("✅ 命中文档缓存，跳过PDF/MD解析")
    docs = load_docs_from_json(DOCS_CACHE_PATH)
else:
    print("📖 开始解析 ./files 下的文档...")
    reader = SimpleDirectoryReader(
        input_dir=DATA_DIR,
        required_exts=[".md", ".pdf"],
        recursive=True
    )
    docs = reader.load_data()
    save_docs_to_json(docs, DOCS_CACHE_PATH)
    print(f"✅ 文档解析完成，共 {len(docs)} 个Document，已缓存")

# 标记是否启用语义分块；True=开启，False=跳过
ENABLE_SEMANTIC = True

if NODES_CACHE_PATH.exists():
    print("✅ 命中分块节点缓存")
    with open(NODES_CACHE_PATH, "r", encoding="utf-8") as f:
        all_cache = json.load(f)
    nodes_token = [BaseNode.model_validate(i) for i in all_cache["token"]]
    nodes_sentence = [BaseNode.model_validate(i) for i in all_cache["sentence"]]
    nodes_md = [BaseNode.model_validate(i) for i in all_cache["md"]]
    if ENABLE_SEMANTIC and "semantic" in all_cache:
        nodes_semantic = [BaseNode.model_validate(i) for i in all_cache["semantic"]]
    else:
        nodes_semantic = None
else:
    print("⚙️ 开始执行分块...")
    # 1. Token
    token_splitter = TokenTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    nodes_token = token_splitter.get_nodes_from_documents(docs)

    # 2. Sentence
    sentence_splitter = SentenceSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    nodes_sentence = sentence_splitter.get_nodes_from_documents(docs)

    # 3. MarkdownParser
    md_parser = MarkdownNodeParser()
    nodes_md = md_parser.get_nodes_from_documents(docs)

    # 4. Semantic（可选，耗embedding）
    nodes_semantic = None
    if ENABLE_SEMANTIC:
        from llama_index.embeddings.zhipuai import ZhipuAIEmbedding

        embed_model = ZhipuAIEmbedding(
            model="embedding-3",   # 推荐 embedding-3；老版本 embedding-2
            api_key=ZHIPU_EMBEDDING,
            dimensions=1024,       # embedding-3支持，embedding-2固定1024，不用传
            timeout=60
        )
        semantic_splitter = SemanticSplitterNodeParser(
            embed_model=embed_model,
            buffer_size=1,
            breakpoint_percentile_threshold=95
        )
        nodes_semantic = semantic_splitter.get_nodes_from_documents(docs)
        print(f"【Semantic 智谱】节点数：{len(nodes_semantic)}")

    dump_data = {
        "token": [n.model_dump() for n in nodes_token],
        "sentence": [n.model_dump() for n in nodes_sentence],
        "md": [n.model_dump() for n in nodes_md],
    }
    if nodes_semantic is not None:
        dump_data["semantic"] = [n.model_dump() for n in nodes_semantic]

    with open(NODES_CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(dump_data, f, ensure_ascii=False, indent=2)
    print("✅ 分块完成，全部节点已写入本地缓存")

print(f"\n=== 分块统计 ===")
print(f"TokenSplitter: {len(nodes_token)} nodes")
print(f"SentenceSplitter: {len(nodes_sentence)} nodes")
print(f"MarkdownNodeParser: {len(nodes_md)} nodes")
if nodes_semantic is not None:
    print(f"SemanticSplitter: {len(nodes_semantic)} nodes")

if __name__ == "__main__":
    print("\n===== Token 样例 =====")
    preview_nodes(nodes_token)

    print("\n===== Sentence 样例 =====")
    preview_nodes(nodes_sentence)

    print("\n===== Markdown 样例 =====")
    preview_nodes(nodes_md)

    if nodes_semantic is not None:
        print("\n===== Semantic 样例 =====")
        preview_nodes(nodes_semantic)
