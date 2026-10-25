"""
main.py - PromptOpt Root Application Entry Point

Runs the PromptOpt Prompt Analysis & Evaluation module dynamically.
Workflow: User input -> Prompt Analysis Module -> Evaluation -> Results
"""

import sys
import os

# Append current directory
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from member1.integration_demo import main

if __name__ == "__main__":
    main()
