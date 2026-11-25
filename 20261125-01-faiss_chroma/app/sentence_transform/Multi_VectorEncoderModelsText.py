from sentence_transformers import MultiVectorEncoder

# 1. Load a pretrained MultiVectorEncoder model
model = MultiVectorEncoder("lightonai/LateOn")

queries = ["What is the capital of France?"]
documents = [
    "Paris is the capital of France.",
    "Berlin is the capital of Germany.",
]
def run():
    # 2. Encode queries and documents (note the asymmetric encode_query / encode_document split)
    query_embeddings = model.encode_query(queries)
    document_embeddings = model.encode_document(documents)

    # Each entry is a 2D tensor of shape (num_tokens_i, embedding_dim), variable-length per input.
    print(query_embeddings[0].shape)
    # torch.Size([10, 128])

    # 3. Score with MaxSim
    scores = model.similarity(query_embeddings, document_embeddings)
    print(scores)
    # tensor([[9.1129, 8.8769]], device='cuda:0')