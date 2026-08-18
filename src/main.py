"""CLI entry point: compare a scanned original contract against its amendment.

Usage (run from the project root, as a module so the package imports resolve):
    python -m src.main path/to/original.png path/to/amendment.png [-o report.json]
"""
import argparse
import sys

from .errors import ContractPipelineError
from .pipeline import run_contract_analysis


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Autonomous contract-vs-amendment comparison agent (LegalMove)."
    )
    parser.add_argument("original_image", help="Path to the original contract image (JPEG/PNG).")
    parser.add_argument("amendment_image", help="Path to the amendment image (JPEG/PNG).")
    parser.add_argument("-o", "--output", help="Optional path to write the resulting JSON report to.")
    args = parser.parse_args()

    try:
        result = run_contract_analysis(args.original_image, args.amendment_image)
    except (FileNotFoundError, ValueError, ContractPipelineError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    report = result.model_dump_json(indent=2)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Report written to {args.output}")
    else:
        print(report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
