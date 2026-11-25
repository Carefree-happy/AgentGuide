"""
- Flat：全部挨个比                          
- IVFFlat：先分桶，只查几个桶，桶里向量原样存   
- IVFPQ：先分桶，桶里向量压缩
- HNSW：建图跳着找，不分桶
- PQFastScan：全部挨个比，但是向量压缩了
- SVS：独立第三方库，HNSW 路线竞品
"""