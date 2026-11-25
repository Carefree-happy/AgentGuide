from sentence_transformers import SparseEncoder

model = SparseEncoder("naver/v-splade-efficient", cache_folder="./hf_cache", trust_remote_code=True)

queries = [
    "A contour plot with shaded confidence regions",
    "How much was spent on natural resources in 1971?",
]
images = [
    "https://huggingface.co/datasets/sentence-transformers/example-documents/resolve/main/doc1.jpg",
    "https://huggingface.co/datasets/sentence-transformers/example-documents/resolve/main/doc2.jpg",
]

def run():
    query_embeddings = model.encode_query(queries)
    document_embeddings = model.encode_document(images)

    similarities = model.similarity(query_embeddings, document_embeddings)
    print(similarities)
# tensor([[1.9358, 0.0000],
#         [0.0000, 2.6950]], device='cuda:0')