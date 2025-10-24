# Overview

This python module performs analysis and visualization of credit card spending.

CSV files containing transactions are mapped against a custom set of rules and then displayed.

This is part of my lightweight and automated personal financial system, which requires only minutes of my time to operate per month.

# Use Cases

## Single Statement

![Example Single Statement Report](demos/single_statement/report.png)

This report represents a single credit card statement; one month of transactions.

Practical insight:
- There were multiple days with zero Priority Category spend
- All of the Uncategorized spend comes from a single Large Transaction

## Multiple Statements

![Example Multiple Statement Report](demos/multiple_statements/report.png)

This report represents multiple credit card statements.

Practical insight:
- Groceries remain consistent, even while Resturants and Uber Eats trend downward
- Continued streak of zero Coffee Shop spend (since getting my own espresso machine)

## Recent Activity

![Example Recent Activity  Report](demos/recent_activity/report.png)

Statements can also be analyzed before they are finalized. To avoid ambiguity between a finalized statement and an active statement (which may accrue more transactions), a hatch pattern is plotted.

# Getting Started

1) Clone the repository: `git clone git@github.com:bfeilbach/finance.git`

2) Run `pipenv install` in this directory to install and resolve dependencies in a virtual environment

3) Run one of the demos, from the Use Cases above:

    - `pipenv run python3 main.py demos/single_statement`
    - `pipenv run python3 main.py demos/multiple_statements`
    - `pipenv run python3 main.py demos/recent_activity`

# Author Info

Brian Feilbach

brian.feilbach@gmail.com