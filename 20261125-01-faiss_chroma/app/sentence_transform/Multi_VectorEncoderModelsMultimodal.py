from sentence_transformers import MultiVectorEncoder

# 1. Load a model that matches text queries against page images, no OCR step
model = MultiVectorEncoder("vidore/colqwen2.5-v0.2")

queries = [
    "What is the variable represented on the y-axis of the graph?",
    "Total outlay is maximum in which year?",
]
# Image documents are passed as URLs, local paths, or PIL images
images = [
    "https://huggingface.co/datasets/sentence-transformers/example-documents/resolve/main/doc1.jpg",
    "https://huggingface.co/datasets/sentence-transformers/example-documents/resolve/main/doc2.jpg",
    "https://huggingface.co/datasets/sentence-transformers/example-documents/resolve/main/doc3.jpg",
    "https://huggingface.co/datasets/sentence-transformers/example-documents/resolve/main/doc4.jpg",
]

def run():
    # 2. Encode with the same two calls as for text
    query_embeddings = model.encode_query(queries)
    document_embeddings = model.encode_document(images)

    # A page yields far more vectors than a query: one per image patch
    print(query_embeddings[0].shape, document_embeddings[0].shape)
    # torch.Size([25, 128]) torch.Size([755, 128])

    # 3. Score query text tokens against document image patches with MaxSim
    scores = model.similarity(query_embeddings, document_embeddings)
    print(scores)
    # tensor([[13.8672, 12.3115, 12.1670, 11.0293],
    #         [ 7.2012, 14.7207,  6.9414,  6.9746]])