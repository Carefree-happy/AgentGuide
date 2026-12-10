
from typing import Dict, List

import numpy as np
from ragas.metrics import Faithfulness

class FaithfulnessWithDetails(Faithfulness):
    """记录 Faithfulness 的 Claims 和 Verdicts"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.details = []

    async def _ascore(self, row, callbacks):

        # 1. 提取 Claims
        statements_result = await self._create_statements(
            row, callbacks
        )
        claims = statements_result.statements

        if not claims:
            self.details.append({
                **self._original_data(row),
                "claims": [],
                "claim_verdicts": [],
                "faithfulness": None,
            })
            return np.nan

        # 2. 对 Claims 进行判定
        verdicts = await self._create_verdicts(
            row, claims, callbacks
        )

        # 3. 整理判定结果
        claim_verdicts = [
            {
                "claim": item.statement,
                "verdict": item.verdict,
                "reason": item.reason,
            }
            for item in verdicts.statements
        ]

        # 4. 计算 Faithfulness
        score = self._compute_score(verdicts)

        # 5. 保存结果
        self.details.append({
            **self._original_data(row),
            "claims": claims,
            "claim_verdicts": claim_verdicts,
            "faithfulness": (
                None if np.isnan(score) else float(score)
            ),
        })

        return score

    @staticmethod
    def _original_data(row):
        return {
            "user_input": row.get("user_input"),
            "retrieved_contexts": row.get("retrieved_contexts"),
            "response": row.get("response"),
            "reference": row.get("reference"),
        }

import json
from datetime import datetime
from pathlib import Path
from app.util.config.settings import settings

def save_ragas_faithfulness_result(faithfulness_metric, result):
    """
    打印评估结果，并按时间戳保存 faithfulness details 到 json
    :param faithfulness_metric: ragas faithfulness metric 对象（带 .details）
    :param result: ragas 评估 result，支持 .to_pandas()
    """
    # 打印结果
    print(f"\n查看结果: {result}")
    print(f"\n查看结果pandas:\n{result.to_pandas()}")

    # 缓存目录与时间戳文件名
    cache_file = save_ragas_eval_data(faithfulness_metric)
    return cache_file

def save_ragas_eval_data(eval_data: List[Dict]) -> Path:
    cache_dir = Path(settings.CACHE_DIR)
    cache_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = cache_dir / f"{ts}_ragas_faithfulness_details.json"

    with out_file.open("w", encoding="utf-8") as f:
        json.dump(
            eval_data.details,
            f,
            ensure_ascii=False,
            indent=4,
        )

    print(f"\nClaims 和判定结果已保存: {out_file}")
    return out_file

def load_ragas_eval_data() -> List[Dict]:
    file_path = Path(settings.CACHE_DIR) / "ragas_data.json"
    fp = Path(file_path)
    with fp.open("r", encoding="utf-8") as f:
        return json.load(f)