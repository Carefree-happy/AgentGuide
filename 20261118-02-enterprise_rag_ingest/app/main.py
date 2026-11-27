# main.py / 其他业务文件
from settings import get_settings

cfg = get_settings()
print(cfg.MODEL_ID)
# 拿到的是同一个实例
cfg2 = get_settings()
print(cfg is cfg2)