# Threads & Trends Store Manager

A desktop app for Threads & Trends, a clothing and accessories retailer opening stores around Rochester, NY. It tracks each store's inventory, sales revenue and expenses, and makes monthly income statements and best-seller reports.

Built in Python with tkinter for the window and SQLite for saving data. Made for MGIS-350 Developing Business Applications, Saunders College of Business, RIT.

## Features

- **Multiple locations.** Each store has its own inventory and financial records.
- **Weekly restocking.** Recording a purchase adds to the store's inventory and to its expenses, at cost.
- **Daily sales.** Recording a sale takes from inventory and adds to sales revenue, at the sale price. A store can't sell more than it has in stock.
- **Fix mistakes.** Edit or delete any restock or sale. Deleting asks for confirmation, and no change can leave a store with less than zero of an item.
- **Inventory view.** Shows what each store has on hand and what that stock is worth at cost. Can be filtered by location.
- **Monthly income statement.** Shows sales revenue, inventory purchases, fixed expenses (rent, utilities, labor, equipment lease), total expenses and net income. Has a column for each location plus a company total.
- **Items sold report.** Shows how many of each item every store sold, by month or for all time, with best sellers first.
- **Charts.** Both reports can be shown as bar charts using matplotlib.
- **Automatic saving.** Every entry is saved right away to a local SQLite database.

## Requirements

| Requirement | Notes |
| --- | --- |
| Python 3.8 or newer | [python.org/downloads](https://www.python.org/downloads/) |
| tkinter | Comes with the python.org installer |
| sqlite3 | Comes with Python |
| matplotlib | **Install separately.** Only needed for the charts |

## Installation

1. Install Python from [python.org](https://www.python.org/downloads/).
   - **Windows:** tick **Add python.exe to PATH** on the first screen of the installer.
2. Install matplotlib:

   ```bash
   # Windows
   pip install matplotlib

   # Mac
   pip3 install matplotlib
   ```

3. Clone or download this repository:

   ```bash
   git clone https://github.com/3wanr/ThreadsAndTrends.git
   cd ThreadsAndTrends
   ```

## Running the program

```bash
# Windows
python Threads_and_Trends.py

# Mac
python3 Threads_and_Trends.py
```

You can also open `Threads_and_Trends.py` in IDLE and press **F5**.

The first time it runs, the program creates `threads_and_trends.db` in the same folder.

## How to use it

1. **Locations tab:** add each store.
2. **Restock / Sales tab:** choose a location, date (YYYY-MM-DD), item and quantity. Then click **Restock (Purchase)** or **Record Sale**.
   - **To fix a mistake,** click the record in the list, then click **Edit Selected** (change the fields, then **Save Changes**) or **Delete Selected** (confirm in the pop-up; this cannot be undone).
3. **Inventory tab:** check stock levels for each location.
4. **Income Statement tab:** enter a month (YYYY-MM), then click **Generate Report** or **Show Chart**.
5. **Items Sold tab:** enter a month, or leave it blank for all time. Then click **Generate Report** or **Show Chart**.

The user and setup manual has full instructions.

## Changing prices and expenses

Item costs, sale prices and monthly fixed expenses are set in two lists at the top of `Threads_and_Trends.py`:

```python
# [item name, cost per item, sale price]
ITEMS = [
    ["T-Shirt", 6.00, 18.00],
    ...
]

# [expense name, monthly amount per location]
FIXED_EXPENSES = [
    ["Rent", 2500.00],
    ...
]
```

Edit the numbers, or add and remove lines in the same pattern, then restart the program. Transactions already recorded keep the price they were saved with.

## Data storage

All data is saved in `threads_and_trends.db`, a SQLite database with two tables:

| Table | Columns |
| --- | --- |
| `locations` | `name` |
| `transactions` | `id`, `date`, `location`, `type` (Purchase or Sale), `item`, `quantity`, `unit_price`, `total` |

To back up the data, close the program and copy `threads_and_trends.db` somewhere safe.

The database holds the store's real business data, so keep it out of the repository. Add this line to `.gitignore`:

```
threads_and_trends.db
```

## Project structure

```
.
├── Threads_and_Trends.py    # the whole program
├── README.md
└── .gitignore
```

`threads_and_trends.db` is created when the program first runs. It isn't part of the repository.

## Team

| Name | Role |
| --- | --- |
| Ewan | Developer |
| Carlos | Documentation |