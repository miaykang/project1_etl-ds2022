"""Allow `python -m penguin_etl` to run the pipeline."""
import sys

from penguin_etl.pipeline import main

if __name__ == "__main__":
    sys.exit(main())
