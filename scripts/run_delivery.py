import argparse
import sys
from pathlib import Path

# Make the repository package importable when this file is run directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.creator_delivery import SubscriberUpdate, client_from_environment, process_bounce


def main() -> None:
    parser = argparse.ArgumentParser(description="Process a hard-bounced subscriber.")
    parser.add_argument("--recipient", required=True, help="Subscriber email address")
    args = parser.parse_args()
    update = SubscriberUpdate(
        subscriber_email=args.recipient,
        asset_name="weekly-care-guide.pdf",
        bounce_type="hard",
    )
    result = process_bounce(update, client_from_environment())
    print(result)


if __name__ == "__main__":
    main()
