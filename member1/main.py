"""
main.py - Member 1 Application Entry Point

Runs the Prompt Analysis & Evaluation module dynamically.
Workflow: User input -> Prompt Analysis Module -> Evaluation -> Results
"""

import sys
import os

# Append workspace root directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from member1.integration_demo import main

if __name__ == "__main__":
    main()
