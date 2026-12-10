from ragas import EvaluationDataset, evaluate
from ragas.llms import LlamaIndexLLMWrapper
from ragas.run_config import RunConfig
from app.util.agents.llm import llm 
from app.util.evaluate.ragas_output import FaithfulnessWithDetails, save_ragas_faithfulness_result, load_ragas_eval_data

def run_ragas_test():
    run_config = RunConfig(
        timeout=600,
        max_retries=5,
        max_wait=60,
        max_workers=1,
        log_tenacity=True,
    )

    eval_llm = LlamaIndexLLMWrapper(llm, run_config=run_config)

    eval_data = load_ragas_eval_data()

    dataset = EvaluationDataset.from_list(eval_data)

    faithfulness_metric = FaithfulnessWithDetails(llm=eval_llm)

    result = evaluate(
        dataset=dataset,
        metrics=[faithfulness_metric],
        run_config=run_config
    )

    save_ragas_faithfulness_result(faithfulness_metric, result)

if __name__ == "__main__":
    run_ragas_test()
# uv run python -m app.util.evaluate.ragas_test
