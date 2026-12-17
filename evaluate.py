"""Compare suggestions to the original labels in the fictional sample CSV."""
import csv
from collections import Counter
from pathlib import Path

from analysis import TextAnalyzer
from models import Category
from sample_data import EXAMPLES


def main():
    analyzer = TextAnalyzer()
    categories = sorted([Category(row[0], row[1]) for row in EXAMPLES], key=lambda c: c.name)
    outcomes = Counter()
    with Path(__file__).with_name("sample_complaints.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            suggestion, _ = analyzer.suggest(row["description"], categories)
            if not suggestion:
                outcomes["No suggestion"] += 1
            elif suggestion == row["manual_category"]:
                outcomes["Correct"] += 1
            else:
                outcomes["Incorrect"] += 1
    total = sum(outcomes.values())
    for label in ["Correct", "Incorrect", "No suggestion"]:
        print(label, outcomes[label])
    if total:
        print(f"Accuracy on fictional examples: {outcomes['Correct']}/{total} = {100*outcomes['Correct']/total:.1f}%")


if __name__ == "__main__":
    main()
