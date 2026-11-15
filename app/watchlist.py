"""Step 9 (demo version): is this filing from one of our 10 companies?

The list lives in watchlist.csv (symbol, company_name). A filing counts if its
company name matches, ignoring capitals, dots, commas and extra spaces, and
treating "Ltd" the same as "Limited". NSE writes names both ways, e.g.
"Hindalco Industries Limited" and "HINDALCO INDUSTRIES LIMITED".

We don't use the symbol in the file name: Hindalco's files start with
HINDALCOIND_ but its symbol is HINDALCO.
"""

import csv
import re


def normalise(name: str) -> str:
    name = name.lower().replace(".", " ").replace(",", " ")
    name = re.sub(r"\s+", " ", name).strip()
    name = re.sub(r"\bltd$", "limited", name)
    return name


class Watchlist:
    def __init__(self, rows):
        self.by_name = {normalise(name): symbol for symbol, name in rows}

    @classmethod
    def from_csv(cls, path):
        with open(path, newline="", encoding="utf-8") as file:
            rows = [(r["symbol"].strip(), r["company_name"].strip()) for r in csv.DictReader(file)]
        return cls(rows)

    def symbol_for(self, company: str):
        """The symbol if this company is on our list, otherwise None."""
        return self.by_name.get(normalise(company))

    def __len__(self):
        return len(self.by_name)
