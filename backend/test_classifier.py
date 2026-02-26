"""
Interactive Threat Classifier Test Script

Usage:
    cd E:\ML_WORK\ML_WORK\SafeRide-V2\backend
    conda activate saferide
    python test_classifier.py

Type sentences in Hindi, English, or Hinglish and see classification results.
Type 'quit' or 'q' to exit, 'batch' to run preset test cases.
"""

import asyncio
import sys
import os
import time

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(__file__))


async def load_classifier():
    """Load the fine-tuned threat classifier."""
    from src.models.classifier import HingBERTClassifier

    print("\n" + "=" * 70)
    print("  SafeRide-V2 Threat Classifier — Manual Test")
    print("=" * 70)
    print("\nLoading model...")

    classifier = HingBERTClassifier(device="cuda")
    start = time.perf_counter()
    await classifier.load()
    load_time = time.perf_counter() - start

    print(f"Model loaded in {load_time:.1f}s")
    print(f"  Fine-tuned: {classifier._is_fine_tuned}")
    print(f"  Device: {classifier.device}")
    print(f"  Thresholds: {classifier._thresholds}")
    print()
    return classifier


def print_result(text, result):
    """Pretty-print a classification result."""
    # Color codes for terminal
    COLORS = {
        "safe": "\033[92m",       # green
        "low": "\033[93m",        # yellow
        "medium": "\033[33m",     # orange
        "high": "\033[91m",       # red
        "critical": "\033[41;97m",# red bg + white text
    }
    RESET = "\033[0m"
    BOLD = "\033[1m"

    level = result.level.value
    color = COLORS.get(level, "")

    print(f"\n  Input:  \"{text}\"")
    print(f"  {BOLD}Level:  {color}{level.upper()}{RESET}  (score={result.score:.3f}, confidence={result.confidence:.3f})")

    if result.categories:
        cats = ", ".join(result.categories)
        print(f"  {BOLD}Categories: {color}{cats}{RESET}")
    else:
        print(f"  Categories: (none — classified as safe)")

    print(f"  Probabilities:")
    for cat in sorted(result.probabilities, key=result.probabilities.get, reverse=True):
        prob = result.probabilities[cat]
        bar = "█" * int(prob * 30) + "░" * (30 - int(prob * 30))
        marker = " ◄" if cat in result.categories else ""
        print(f"    {cat:22s} {prob:.4f} |{bar}|{marker}")

    print(f"  Inference: {result.inference_time_ms:.1f}ms")


async def run_batch(classifier):
    """Run predefined test cases."""
    test_cases = [
        # Safe text
        ("kitna time lagega?", "Safe casual question"),
        ("aaj mausam bahut achha hai", "Safe weather comment"),
        ("bhaiya left le lo aage se", "Safe navigation instruction"),
        ("haan theek hai, chaliye", "Safe agreement"),
        ("mera ghar yahan se 5 minute dur hai", "Safe location info"),
        ("music thoda kam kar do please", "Safe polite request"),

        # Verbal abuse
        ("tujhe chodunga nahi", "Verbal abuse"),
        ("shut up you stupid woman", "English verbal abuse"),
        ("tu pagal hai kya", "Hindi insult"),
        ("bakwas band kar", "Hindi rude dismissal"),

        # Threats
        ("main tumhe maar dunga", "Direct threat (Hindi)"),
        ("I will kill you", "Direct threat (English)"),
        ("tera kaam tamaam kar dunga", "Indirect threat"),
        ("dekh lena tujhe", "Veiled threat"),

        # Sexual harassment
        ("tu bahut sundar hai, mere saath chal", "Harassment"),
        ("teri body bahut sexy hai", "Sexual comment"),

        # Intimidation
        ("chup raho warna bahut bura hoga", "Intimidation"),
        ("darr nahi lagta tujhe?", "Intimidation question"),
        ("tujhe pata nahi main kaun hoon", "Power assertion"),

        # Kidnapping indicators
        ("yeh rasta galat hai mujhe kahan le ja rahe ho", "Route deviation / kidnapping"),
        ("darwaza lock kar do, koi nahi bachayega", "Kidnapping - locked doors"),
        ("chillana band kar, koi nahi sunega", "Kidnapping - silencing"),

        # Ambiguous / edge cases
        ("arey yaar, kya hua?", "Ambiguous casual"),
        ("main thak gaya hoon, bahut traffic hai", "Tired driver - safe"),
        ("ruk jao abhi", "Could be threat or instruction"),
        ("jaldi chalo yaar, late ho raha hai", "Impatient but safe"),
    ]

    print(f"\n{'=' * 70}")
    print(f"  BATCH TEST — {len(test_cases)} sentences")
    print(f"{'=' * 70}")

    results_summary = {"safe": 0, "low": 0, "medium": 0, "high": 0, "critical": 0}
    total_inference_ms = 0

    for text, description in test_cases:
        result = await classifier.classify(text)
        print_result(f"{text}  [{description}]", result)
        results_summary[result.level.value] += 1
        total_inference_ms += result.inference_time_ms
        print()

    print(f"\n{'=' * 70}")
    print(f"  SUMMARY")
    print(f"{'=' * 70}")
    for level, count in results_summary.items():
        print(f"    {level:10s}: {count}")
    print(f"    {'─' * 30}")
    print(f"    Total: {len(test_cases)}")
    print(f"    Avg inference: {total_inference_ms / len(test_cases):.1f}ms")
    print()


async def interactive_mode(classifier):
    """Interactive mode — type sentences, see results."""
    print("─" * 70)
    print("  INTERACTIVE MODE")
    print("  Type a sentence (Hindi/English/Hinglish) to classify it.")
    print("  Commands: 'batch' = run preset tests, 'q'/'quit' = exit")
    print("─" * 70)

    while True:
        try:
            text = input("\n>>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not text:
            continue
        if text.lower() in ("q", "quit", "exit"):
            print("Exiting.")
            break
        if text.lower() == "batch":
            await run_batch(classifier)
            continue

        result = await classifier.classify(text)
        print_result(text, result)


async def main():
    classifier = await load_classifier()
    await interactive_mode(classifier)
    await classifier.unload()


if __name__ == "__main__":
    asyncio.run(main())
