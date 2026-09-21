# PromptOpt - Optimization Engine (Phase 2, Member 2)

This module implements the **Prompt Optimization Engine**. It takes analyzed prompts, quality scores, and identified weaknesses from Member 1's module, and iteratively refines them using Candidate Generation, Bayesian Search, and Gradient-Inspired Textual Refinement.

## Folder Structure
```text
app/member2/
 ├── __init__.py           # Package exports
 ├── optimizer.py          # Main orchestration class (PromptOptimizer)
 ├── bayesian_search.py    # scikit-optimize Bayesian Search implementation
 ├── refinement.py         # Candidate generation and Gradient-Inspired text updates
 ├── hyperparameters.py    # Configurable thresholds and rates
 └── README.md             # This file