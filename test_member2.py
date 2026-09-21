import json
import logging
from app.member2.optimizer import PromptOptimizer

# Suppress debug logs for cleaner output
logging.getLogger('app.member2').setLevel(logging.WARNING)

# MOCK EVALUATOR: Simulates Member 1's scoring module
def mock_evaluator(test_prompt: str) -> float:
    # Fake heuristic: longer prompts get higher scores (max 100)
    return min(100.0, len(test_prompt) * 0.5)

def run_test():
    optimizer = PromptOptimizer()
    
    print("Running Prompt Optimization Pipeline...\n")
    
    result = optimizer.optimize(
        prompt="Explain machine learning.",
        score=45.0,
        weaknesses=["Low Context", "Low Specificity", "No Format"],
        evaluator=mock_evaluator
    )
    
    print("Optimization Complete. Final Result:")
    print(json.dumps(result, indent=4))

if __name__ == "__main__":
    run_test()