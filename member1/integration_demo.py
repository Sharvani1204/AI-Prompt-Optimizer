"""
PromptOpt - Prompt Analysis & Evaluation Runner (Member 1)

Production runner that accepts real user input dynamically:
- Interactive mode (default when run in terminal)
- Command-line arguments mode (for automation/scripting)

Workflow:
User input -> Prompt Analysis Module -> Evaluation -> Results
"""

import sys
import os
import argparse
from typing import Optional

# Append workspace directory to ensure imports work from any working directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from member1 import (
    analyze_prompt,
    detect_weaknesses,
    calculate_prompt_score,
    evaluate_response
)


def run_prompt_analysis(prompt: str) -> None:
    """
    Runs Prompt Analysis, Scorer, and Weakness Detection on a dynamic prompt.
    """
    print("\n" + "=" * 80)
    print("PROMPT ANALYSIS RESULTS")
    print("=" * 80)
    print(f"Prompt text:\n{prompt}\n")

    try:
        # Step A: Analyze Prompt Heuristics
        analysis = analyze_prompt(prompt)

        # Step B: Score Prompt Quality
        score_data = calculate_prompt_score(analysis)

        # Step C: Detect Weaknesses
        weaknesses = detect_weaknesses(analysis)

        # Display results
        print("Metric Scores:")
        for metric, score in analysis["metrics"].items():
            print(f"  - {metric.replace('_', ' ').capitalize()}: {score:.2f}")

        print(f"\nOverall Quality Score: {score_data['score']}/100")
        print(f"Grade: {score_data['grade']}")

        if weaknesses:
            print("\nDetected Weaknesses:")
            for weakness in weaknesses:
                print(f"  [!] {weakness}")
        else:
            print("\n  [✓] No significant weaknesses detected! Prompt is strong.")

    except (ValueError, TypeError) as e:
        print(f"[!] Input Error: {e}")
    except Exception as e:
        print(f"[!] An unexpected error occurred during prompt analysis: {e}")


def run_response_evaluation(original_response: str, optimized_response: str) -> None:
    """
    Runs Response Evaluation comparing original and optimized responses.
    """
    print("\n" + "=" * 80)
    print("RESPONSE EVALUATION RESULTS")
    print("=" * 80)
    print(f"Original Response:\n{original_response}\n")
    print(f"Optimized Response:\n{optimized_response}\n")

    try:
        eval_report = evaluate_response(original_response, optimized_response)

        print("Evaluation Metrics:")
        for metric, score in eval_report["metrics"].items():
            print(f"  - {metric.replace('_', ' ').capitalize()}: {score:.2f}")

        print(f"\nOptimized Response Overall Score: {eval_report['overall_score']}/100")
        print(f"Improvement: {eval_report['improvement']}%")
        print(f"Better Response Decision: {eval_report['better_response'].upper()}")

    except (ValueError, TypeError) as e:
        print(f"[!] Input Error: {e}")
    except Exception as e:
        print(f"[!] An error occurred during response evaluation: {e}")


def run_interactive() -> None:
    """
    Interactive CLI loop accepting real user input dynamically.
    """
    print("=" * 80)
    print("PROMPTOPT: PROMPT ANALYSIS & EVALUATION MODULE")
    print("=" * 80)
    print("Enter prompts and responses dynamically to evaluate their effectiveness.")

    while True:
        try:
            print("\n" + "-" * 80)
            user_prompt = input("Enter prompt to analyze (or press Enter to exit): ").strip()

            if not user_prompt:
                print("Exiting PromptOpt. Goodbye!")
                break

            # 1. Analyze user prompt dynamically
            run_prompt_analysis(user_prompt)

            # 2. Optionally evaluate response quality dynamically
            eval_choice = input("\nWould you like to evaluate and compare responses? (y/n) [default: n]: ").strip().lower()
            if eval_choice in ("y", "yes"):
                print("\nEnter the response generated from the original prompt:")
                orig_resp = input("> ").strip()
                while not orig_resp:
                    print("Original response cannot be empty.")
                    orig_resp = input("> ").strip()

                print("\nEnter the response generated from the optimized prompt:")
                opt_resp = input("> ").strip()
                while not opt_resp:
                    print("Optimized response cannot be empty.")
                    opt_resp = input("> ").strip()

                run_response_evaluation(orig_resp, opt_resp)

        except (KeyboardInterrupt, EOFError):
            print("\nSession interrupted. Exiting PromptOpt.")
            break


def main() -> None:
    """
    Entry point handling both CLI arguments and interactive mode.
    """
    parser = argparse.ArgumentParser(
        description="PromptOpt - Dynamic Prompt Analysis and Response Evaluation"
    )
    parser.add_argument(
        "--prompt", "-p",
        type=str,
        default=None,
        help="Prompt string to analyze dynamically."
    )
    parser.add_argument(
        "--original", "-orig",
        type=str,
        default=None,
        help="Original response text for response evaluation."
    )
    parser.add_argument(
        "--optimized", "-opt",
        type=str,
        default=None,
        help="Optimized response text for response evaluation."
    )

    args = parser.parse_args()

    # If arguments are passed, run in direct/automated mode
    if args.prompt is not None:
        run_prompt_analysis(args.prompt)
        if args.original is not None and args.optimized is not None:
            run_response_evaluation(args.original, args.optimized)
    else:
        # Otherwise run in dynamic interactive mode
        run_interactive()


if __name__ == "__main__":
    main()
