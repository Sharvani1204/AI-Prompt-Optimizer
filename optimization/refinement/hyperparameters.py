"""
Hyperparameters for PromptOpt - Member 2 Optimization Engine.
"""

# Minimum desired prompt quality score before stopping optimization.
QUALITY_THRESHOLD = 70.0

# Maximum number of optimization iterations.
MAX_ITERATIONS = 20

# Controls exploration versus exploitation in candidate selection (Bayesian Search).
EXPLORATION_WEIGHT = 0.3

# Used to avoid selecting duplicate or highly similar prompts.
SIMILARITY_THRESHOLD = 0.85

# Controls the strength of textual refinement changes.
LEARNING_RATE = 0.1