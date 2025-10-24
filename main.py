import argparse
import logging
from pathlib import Path
from transactions import TransactionManager

def main():
    logging.basicConfig(format='%(levelname)-7s: %(message)s', level=logging.INFO)

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "statement_path",
        help="Path to a single credit card statement csv file or a directory containing multiple statement csv files."
    )

    args = parser.parse_args()
    csv_files = _get_csv_files(args)

    tm = TransactionManager()
    
    for file in csv_files:
        tm.parse_transactions(file)

    tm.create_report(transaction_output_filename="complete4.txt")

    # Next:
    #   1. Add params to the ArgumentParser constructor, can help make `-h` more useful
    #   2. Argument to write transaction dataframe into a text file. Could be a boolean or a string (path) and NoOp if not provided.
    #       Note: This is less useful when packaged into an exe / when source code not available, especially if mapping fails.
    #   3. Argument for saving the report automatically?

def _get_csv_files(args):
    path = Path(args.statement_path)

    if not path.exists():
        raise ValueError(f"The path '{path}' does not exist.")

    csv_files = []
    
    if path.is_dir():
        csv_files = [item for item in path.iterdir() if item.is_file() and item.suffix == '.csv']
    elif path.is_file() and path.suffix == '.csv':
        csv_files = [path]
    else:
        raise ValueError(f"The path '{path}' is not a CSV file.")
    
    if not csv_files:
        raise ValueError(f"No CSV files found in the path '{path}'.")
    
    return csv_files

if __name__ == "__main__":
    # execute only if run as a script
    main()