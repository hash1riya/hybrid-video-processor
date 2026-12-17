import sys

import cli

if __name__ == "__main__":
    try:
        config = cli.parse_args()
    except ValueError as e:
        print(e)
        sys.exit(1)