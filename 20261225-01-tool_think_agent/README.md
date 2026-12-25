一、环境准备
1. Ollama 容器准备
- 检查有没有 Ollama 容器
    docker ps -a | grep -i ollama
- 检查 Ollama 是否有模型
    docker exec -it hungry_elbakyan ollama list
- 检查 Ollama 模型标签
    curl http://localhost:11434/api/tags
- 命令行里调用
    docker exec -it hungry_elbakyan ollama run qwen2.5:7b --prompt 你好
- 检查 Ollama 模型详情
    curl http://localhost:11434/api/models
- 检查 Mac 系统硬件信息
    system_profiler SPHardwareDataType
- 检查 Ollama 模型嵌入
    curl -s http://localhost:11434/api/embed \
    -d '{
        "model": "bge-m3:latest",
        "input": [
        "我想学习 Agent 和 RAG",
        "我喜欢徒步和骑行"
        ]
    }'