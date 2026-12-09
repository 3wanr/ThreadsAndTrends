import sqlite3
import os
import datetime
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox

# matplotlib is only needed for the charts (pip install matplotlib)
# if it isn't installed the rest of the program still works
try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    has_matplotlib = True
except ImportError:
    has_matplotlib = False

# ---------------- settings ----------------
# NOTE: change these numbers to match the appendices in the project instructions
# each item is [item name, cost per item (what the store pays), sale price (what the customer pays)]
ITEMS = [
    ["T-Shirt", 6.00, 18.00],
    ["Jeans", 18.00, 45.00],
    ["Hoodie", 15.00, 40.00],
    ["Dress", 20.00, 55.00],
    ["Jacket", 30.00, 80.00],
    ["Hat", 5.00, 15.00],
    ["Scarf", 4.00, 12.00],
    ["Handbag", 22.00, 60.00],
]

# fixed expenses that each location pays every month
FIXED_EXPENSES = [
    ["Rent", 2500.00],
    ["Utilities", 400.00],
    ["Labor", 6000.00],
    ["Equipment Lease", 300.00],
]

# the database is saved in the same folder as this program
DATA_FOLDER = os.path.dirname(os.path.abspath(__file__))
DATABASE_FILE = os.path.join(DATA_FOLDER, "threads_and_trends.db")

locations = []
# each transaction is [date, location, type, item, quantity, unit price, total, id]
# type is either "Purchase" (restocking) or "Sale"
# id is the record's id number in the database
transactions = []

# the id of the record being edited, or None when nothing is being edited
editing_id = None


# ---------------- database functions ----------------
def create_tables():
    # makes the tables the first time the program runs
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute("""CREATE TABLE IF NOT EXISTS locations (
                        name TEXT PRIMARY KEY)""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT,
                        location TEXT,
                        type TEXT,
                        item TEXT,
                        quantity INTEGER,
                        unit_price REAL,
                        total REAL)""")
    conn.commit()
    conn.close()


def load_data():
    create_tables()
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM locations ORDER BY rowid")
    for row in cursor.fetchall():
        locations.append(row[0])

    cursor.execute("SELECT date, location, type, item, quantity, unit_price, total, id FROM transactions ORDER BY id")
    for row in cursor.fetchall():
        transactions.append(list(row))

    conn.close()


def save_location(name):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO locations (name) VALUES (?)", (name,))
    conn.commit()
    conn.close()


def save_transaction(t):
    # saves a new transaction and returns the id number the database gave it
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute("""INSERT INTO transactions (date, location, type, item, quantity, unit_price, total)
                      VALUES (?, ?, ?, ?, ?, ?, ?)""", t[0:7])
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_transaction(t):
    # saves the changes to a transaction that is already in the database
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute("""UPDATE transactions
                      SET date = ?, location = ?, type = ?, item = ?, quantity = ?, unit_price = ?, total = ?
                      WHERE id = ?""", t)
    conn.commit()
    conn.close()


def delete_transaction(trans_id):
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id = ?", (trans_id,))
    conn.commit()
    conn.close()


# ---------------- helper functions ----------------
def format_money(amount):
    if amount < 0:
        return "-$" + format(-amount, ",.2f")
    return "$" + format(amount, ",.2f")


def get_item_names():
    names = []
    for item in ITEMS:
        names.append(item[0])
    return names


def find_transaction(trans_id):
    for t in transactions:
        if t[7] == trans_id:
            return t
    return None


def find_item(name):
    for item in ITEMS:
        if item[0] == name:
            return item
    return None


def get_on_hand(location, item_name, trans_list=None):
    # purchases add to the inventory and sales take away from it
    # trans_list lets us test a change before saving it; normally it's every transaction
    if trans_list is None:
        trans_list = transactions
    quantity = 0
    for t in trans_list:
        if t[1] == location and t[3] == item_name:
            if t[2] == "Purchase":
                quantity += t[4]
            else:
                quantity -= t[4]
    return quantity


def clean_date(text):
    # returns the date as YYYY-MM-DD, or "" if it isn't a real date
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        return ""


def clean_month(text):
    # returns the month as YYYY-MM, or "" if it isn't a real month
    try:
        return datetime.datetime.strptime(text, "%Y-%m").strftime("%Y-%m")
    except ValueError:
        return ""


def setup_columns(tree, headings):
    # the report tables have one column per location, so the columns get rebuilt each time
    ids = []
    for i in range(len(headings)):
        ids.append("c" + str(i))
    tree["columns"] = ids
    for i in range(len(ids)):
        tree.heading(ids[i], text=headings[i])
        if i == 0:
            tree.column(ids[i], width=180, anchor="w", stretch=False)
        else:
            tree.column(ids[i], width=120, anchor="e", stretch=False)

    for row in tree.get_children():
        tree.delete(row)


# ---------------- locations tab ----------------
def add_location():
    name = location_entry.get().strip()

    if name == "":
        messagebox.showerror("Error", "Location name can't be blank!")
        return

    for loc in locations:
        if loc.lower() == name.lower():
            messagebox.showerror("Error", "That location already exists!")
            return

    locations.append(name)
    save_location(name)

    location_entry.delete(0, tk.END)
    location_entry.focus()

    show_locations()
    update_location_lists()


def show_locations():
    location_list.delete(0, tk.END)
    for loc in locations:
        location_list.insert(tk.END, loc)


def update_location_lists():
    trans_location_box["values"] = locations
    if trans_location_box.get() == "" and len(locations) > 0:
        trans_location_box.set(locations[0])

    inventory_filter_box["values"] = ["All"] + locations

    update_on_hand()
    show_inventory()


# ---------------- transactions tab ----------------
def read_form():
    # checks the form and returns [location, date, item name, quantity], or None if something is wrong
    location = trans_location_box.get()
    date = clean_date(date_entry.get().strip())
    item_name = item_box.get()
    quantity = quantity_entry.get().strip()

    if location == "":
        messagebox.showerror("Error", "Pick a location first! (Add one on the Locations tab)")
        return None

    if date == "":
        messagebox.showerror("Error", "Date must be in the form YYYY-MM-DD!")
        return None

    if item_name == "":
        messagebox.showerror("Error", "Pick a clothing item!")
        return None

    if quantity == "":
        messagebox.showerror("Error", "Quantity can't be blank!")
        return None

    try:
        quantity = int(quantity)
    except ValueError:
        messagebox.showerror("Error", "Quantity must be a whole number!")
        return None

    if quantity <= 0:
        messagebox.showerror("Error", "Quantity must be a positive number!")
        return None

    return [location, date, item_name, quantity]


def record(trans_type):
    form = read_form()
    if form is None:
        return
    location = form[0]
    date = form[1]
    item_name = form[2]
    quantity = form[3]

    item = find_item(item_name)

    if trans_type == "Purchase":
        unit_price = item[1]
    else:
        unit_price = item[2]
        on_hand = get_on_hand(location, item_name)
        if quantity > on_hand:
            messagebox.showerror("Error", location + " only has " + str(on_hand) + " " + item_name + " in stock!")
            return

    total = round(quantity * unit_price, 2)
    t = [date, location, trans_type, item_name, quantity, unit_price, total]
    new_id = save_transaction(t)
    t.append(new_id)
    transactions.append(t)

    quantity_entry.delete(0, tk.END)
    quantity_entry.focus()

    if trans_type == "Purchase":
        status_label.config(text="Restocked " + str(quantity) + " " + item_name + " at " + location + " for " + format_money(total))
    else:
        status_label.config(text="Sold " + str(quantity) + " " + item_name + " at " + location + " for " + format_money(total))

    refresh_all()


def purchase():
    record("Purchase")


def sale():
    record("Sale")


def update_on_hand(event=None):
    location = trans_location_box.get()
    item = find_item(item_box.get())
    if location == "" or item is None:
        on_hand_label.config(text="On Hand: N/A")
        return

    text = "On Hand: " + str(get_on_hand(location, item[0]))
    text += "     Cost: " + format_money(item[1])
    text += "     Price: " + format_money(item[2])
    on_hand_label.config(text=text)


def show_transactions():
    for row in trans_tree.get_children():
        trans_tree.delete(row)

    # newest transactions at the top
    # each row's iid is the record's id, so we know which record is selected
    for i in range(len(transactions) - 1, -1, -1):
        t = transactions[i]
        trans_tree.insert("", tk.END, iid=str(t[7]), values=(t[0], t[1], t[2], t[3], t[4], format_money(t[5]), format_money(t[6])))


def refresh_all():
    update_on_hand()
    show_transactions()
    show_inventory()


def describe(t):
    # a short description of a record, used in messages
    return t[2] + " on " + t[0] + ": " + str(t[4]) + " " + t[3] + " at " + t[1] + " (" + format_money(t[6]) + ")"


def get_selected_record():
    selected = trans_tree.selection()
    if len(selected) == 0:
        messagebox.showerror("Error", "Click a record in the list first!")
        return None
    return find_transaction(int(selected[0]))


def stock_ok(old, new):
    # checks that a change doesn't leave a store with less than 0 of an item
    # old is the record before the change, new is the record after (None when deleting)
    test_list = []
    for t in transactions:
        if t[7] == old[7]:
            if new is not None:
                test_list.append(new)
        else:
            test_list.append(t)

    # check the old store and item, and the new ones if they changed
    checks = [[old[1], old[3]]]
    if new is not None:
        checks.append([new[1], new[3]])

    for check in checks:
        on_hand = get_on_hand(check[0], check[1], test_list)
        if on_hand < 0:
            messagebox.showerror("Error", "That change would leave " + check[0] + " with " + str(on_hand) + " " + check[1] + "!\n\nSome of these items have already been sold.")
            return False
    return True


def delete_record():
    t = get_selected_record()
    if t is None:
        return

    answer = messagebox.askyesno("Delete Record",
                                 "Are you sure you want to delete this record?\n\n" + describe(t) + "\n\nThis cannot be undone.",
                                 icon="warning")
    if not answer:
        return

    if not stock_ok(t, None):
        return

    delete_transaction(t[7])
    transactions.remove(t)

    if editing_id == t[7]:
        cancel_edit()

    status_label.config(text="Deleted " + describe(t))
    refresh_all()


def edit_record():
    global editing_id
    t = get_selected_record()
    if t is None:
        return

    # put the record's values in the form
    trans_location_box.set(t[1])
    date_entry.delete(0, tk.END)
    date_entry.insert(0, t[0])
    item_box.set(t[3])
    quantity_entry.delete(0, tk.END)
    quantity_entry.insert(0, str(t[4]))

    editing_id = t[7]
    purchase_button.config(state="disabled")
    sale_button.config(state="disabled")
    save_button.config(state="normal")
    cancel_button.config(state="normal")
    status_label.config(text="Editing " + describe(t) + ". Change the fields, then click Save Changes.", fg="blue")
    update_on_hand()


def save_changes():
    old = find_transaction(editing_id)
    if old is None:
        cancel_edit()
        return

    form = read_form()
    if form is None:
        return
    location = form[0]
    date = form[1]
    item_name = form[2]
    quantity = form[3]

    # the type stays the same; keep the saved price unless the item changed
    if item_name == old[3]:
        unit_price = old[5]
    elif old[2] == "Purchase":
        unit_price = find_item(item_name)[1]
    else:
        unit_price = find_item(item_name)[2]

    total = round(quantity * unit_price, 2)
    new = [date, location, old[2], item_name, quantity, unit_price, total, old[7]]

    if not stock_ok(old, new):
        return

    update_transaction(new)
    for i in range(len(transactions)):
        if transactions[i][7] == old[7]:
            transactions[i] = new

    cancel_edit()
    status_label.config(text="Saved changes: " + describe(new))
    refresh_all()


def cancel_edit():
    global editing_id
    editing_id = None
    quantity_entry.delete(0, tk.END)
    purchase_button.config(state="normal")
    sale_button.config(state="normal")
    save_button.config(state="disabled")
    cancel_button.config(state="disabled")
    status_label.config(text="", fg="green")


def set_today():
    date_entry.delete(0, tk.END)
    date_entry.insert(0, datetime.date.today().strftime("%Y-%m-%d"))


# ---------------- inventory tab ----------------
def show_inventory(event=None):
    for row in inventory_tree.get_children():
        inventory_tree.delete(row)

    selected = inventory_filter_box.get()

    for loc in locations:
        if selected == "All" or selected == "" or loc == selected:
            for item in ITEMS:
                on_hand = get_on_hand(loc, item[0])
                inventory_tree.insert("", tk.END, values=(loc, item[0], on_hand, format_money(on_hand * item[1])))


def clear_inventory_filter():
    inventory_filter_box.set("All")
    show_inventory()


# ---------------- income statement tab ----------------
def add_money_row(tree, label, amounts, tag=""):
    # adds a row with one amount per location and the company total at the end
    values = [label]
    total = 0
    for amount in amounts:
        values.append(format_money(amount))
        total += amount
    values.append(format_money(total))
    tree.insert("", tk.END, values=values, tags=(tag,))


def get_income_numbers(month):
    # adds up the numbers for each location for one month
    # returns four lists (one number per location): revenue, purchases, total expenses, net income
    revenue = []
    purchases = []
    for loc in locations:
        loc_revenue = 0
        loc_purchases = 0
        for t in transactions:
            if t[1] == loc and t[0].startswith(month):
                if t[2] == "Sale":
                    loc_revenue += t[6]
                else:
                    loc_purchases += t[6]
        revenue.append(loc_revenue)
        purchases.append(loc_purchases)

    total_expenses = []
    net_income = []
    for i in range(len(locations)):
        expenses = purchases[i]
        for expense in FIXED_EXPENSES:
            expenses += expense[1]
        total_expenses.append(expenses)
        net_income.append(revenue[i] - expenses)

    return revenue, purchases, total_expenses, net_income


def show_income_statement():
    month = clean_month(month_entry.get().strip())

    if month == "":
        messagebox.showerror("Error", "Month must be in the form YYYY-MM!")
        return

    setup_columns(income_tree, ["Month: " + month] + locations + ["Company Total"])

    revenue, purchases, total_expenses, net_income = get_income_numbers(month)

    add_money_row(income_tree, "Sales Revenue", revenue, "bold")
    income_tree.insert("", tk.END, values=[""])
    income_tree.insert("", tk.END, values=["Expenses"], tags=("bold",))
    add_money_row(income_tree, "    Inventory Purchases", purchases)

    for expense in FIXED_EXPENSES:
        amounts = []
        for i in range(len(locations)):
            amounts.append(expense[1])
        add_money_row(income_tree, "    " + expense[0], amounts)

    add_money_row(income_tree, "Total Expenses", total_expenses, "bold")
    income_tree.insert("", tk.END, values=[""])
    add_money_row(income_tree, "Net Income", net_income, "bold")


def chart_income_statement():
    month = clean_month(month_entry.get().strip())

    if month == "":
        messagebox.showerror("Error", "Month must be in the form YYYY-MM!")
        return

    if len(locations) == 0:
        messagebox.showerror("Error", "Add a location first!")
        return

    revenue, purchases, total_expenses, net_income = get_income_numbers(month)

    series = [
        ["Sales Revenue", revenue],
        ["Total Expenses", total_expenses],
        ["Net Income", net_income],
    ]
    show_bar_chart("Income Statement - " + month, locations, series, "Dollars ($)")


# ---------------- items sold tab ----------------
def get_items_sold_month():
    # returns the month as YYYY-MM, "" for all time, or None if what was typed isn't valid
    month_text = sold_month_entry.get().strip()
    if month_text == "":
        return ""
    month = clean_month(month_text)
    if month == "":
        messagebox.showerror("Error", "Month must be in the form YYYY-MM, or blank for all time!")
        return None
    return month


def get_quantity_sold(location, item_name, month):
    quantity = 0
    for t in transactions:
        # startswith("") is always True, so a blank month counts every sale
        if t[2] == "Sale" and t[1] == location and t[3] == item_name and t[0].startswith(month):
            quantity += t[4]
    return quantity


def show_items_sold():
    month = get_items_sold_month()
    if month is None:
        return

    setup_columns(sold_tree, ["Item"] + locations + ["Total Sold"])

    rows = []
    for item in ITEMS:
        values = [item[0]]
        total = 0
        for loc in locations:
            quantity = get_quantity_sold(loc, item[0], month)
            values.append(quantity)
            total += quantity
        values.append(total)
        rows.append(values)

    # best sellers at the top
    rows.sort(key=lambda r: r[-1], reverse=True)
    for values in rows:
        sold_tree.insert("", tk.END, values=values)


def chart_items_sold():
    month = get_items_sold_month()
    if month is None:
        return

    if len(locations) == 0:
        messagebox.showerror("Error", "Add a location first!")
        return

    # one set of bars for each location
    series = []
    for loc in locations:
        quantities = []
        for item in ITEMS:
            quantities.append(get_quantity_sold(loc, item[0], month))
        series.append([loc, quantities])

    if month == "":
        title = "Items Sold - All Time"
    else:
        title = "Items Sold - " + month
    show_bar_chart(title, get_item_names(), series, "Quantity Sold")


# ---------------- charts ----------------
def show_bar_chart(title, labels, series, y_label):
    # labels are the groups along the bottom
    # series is a list of [name, list of numbers], one bar in each group for each series
    if not has_matplotlib:
        messagebox.showerror("Error", "Charts need matplotlib. Install it with:  pip install matplotlib")
        return

    figure = Figure(figsize=(9, 5))
    ax = figure.add_subplot(111)

    bar_width = 0.8 / len(series)
    for i in range(len(series)):
        positions = []
        for x in range(len(labels)):
            positions.append(x + i * bar_width)
        ax.bar(positions, series[i][1], bar_width, label=series[i][0])

    # put each label under the middle of its group of bars
    middles = []
    for x in range(len(labels)):
        middles.append(x + bar_width * (len(series) - 1) / 2)
    ax.set_xticks(middles)
    ax.set_xticklabels(labels, rotation=20, ha="right")

    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title(title)
    ax.set_ylabel(y_label)
    ax.legend()
    figure.tight_layout()

    chart_window = tk.Toplevel(window)
    chart_window.title(title)
    canvas = FigureCanvasTkAgg(figure, master=chart_window)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)


# ---------------- make the window ----------------
load_data()

window = tk.Tk()
window.title("Threads & Trends - Store Manager")
window.geometry("900x560")

notebook = ttk.Notebook(window)
notebook.pack(fill="both", expand=True, padx=10, pady=10)

# ----- locations tab -----
locations_tab = tk.Frame(notebook)
notebook.add(locations_tab, text="Locations")

loc_input_frame = tk.LabelFrame(locations_tab, text="Add a Location", padx=10, pady=10)
loc_input_frame.pack(fill="x", padx=10, pady=10)

tk.Label(loc_input_frame, text="Location Name:").grid(row=0, column=0, sticky="w")
location_entry = tk.Entry(loc_input_frame, width=35)
location_entry.grid(row=0, column=1, padx=5, pady=3)
tk.Button(loc_input_frame, text="Add Location", command=add_location).grid(row=0, column=2, padx=5)

tk.Label(locations_tab, text="Current Locations:").pack(anchor="w", padx=10)
location_list = tk.Listbox(locations_tab, width=40, height=15)
location_list.pack(anchor="w", padx=10, pady=5)

# ----- transactions tab -----
trans_tab = tk.Frame(notebook)
notebook.add(trans_tab, text="Restock / Sales")

trans_input_frame = tk.LabelFrame(trans_tab, text="Record a Transaction", padx=10, pady=10)
trans_input_frame.pack(fill="x", padx=10, pady=10)

tk.Label(trans_input_frame, text="Location:").grid(row=0, column=0, sticky="w")
trans_location_box = ttk.Combobox(trans_input_frame, state="readonly", width=32)
trans_location_box.grid(row=0, column=1, padx=5, pady=3, sticky="w")
trans_location_box.bind("<<ComboboxSelected>>", update_on_hand)

tk.Label(trans_input_frame, text="Date (YYYY-MM-DD):").grid(row=1, column=0, sticky="w")
date_entry = tk.Entry(trans_input_frame, width=35)
date_entry.grid(row=1, column=1, padx=5, pady=3, sticky="w")
tk.Button(trans_input_frame, text="Today", command=set_today).grid(row=1, column=2, sticky="w")

tk.Label(trans_input_frame, text="Clothing Item:").grid(row=2, column=0, sticky="w")
item_box = ttk.Combobox(trans_input_frame, state="readonly", width=32, values=get_item_names())
item_box.grid(row=2, column=1, padx=5, pady=3, sticky="w")
item_box.bind("<<ComboboxSelected>>", update_on_hand)

tk.Label(trans_input_frame, text="Quantity:").grid(row=3, column=0, sticky="w")
quantity_entry = tk.Entry(trans_input_frame, width=35)
quantity_entry.grid(row=3, column=1, padx=5, pady=3, sticky="w")

on_hand_label = tk.Label(trans_input_frame, text="On Hand: N/A")
on_hand_label.grid(row=4, column=1, sticky="w", padx=5)

button_frame = tk.Frame(trans_input_frame)
button_frame.grid(row=5, column=1, sticky="w", pady=5)
purchase_button = tk.Button(button_frame, text="Restock (Purchase)", width=18, command=purchase)
purchase_button.pack(side="left", padx=5)
sale_button = tk.Button(button_frame, text="Record Sale", width=18, command=sale)
sale_button.pack(side="left", padx=5)
save_button = tk.Button(button_frame, text="Save Changes", width=14, command=save_changes, state="disabled")
save_button.pack(side="left", padx=5)
cancel_button = tk.Button(button_frame, text="Cancel Edit", width=12, command=cancel_edit, state="disabled")
cancel_button.pack(side="left", padx=5)

status_label = tk.Label(trans_input_frame, text="", fg="green")
status_label.grid(row=6, column=0, columnspan=3, sticky="w")

record_buttons_frame = tk.Frame(trans_tab)
record_buttons_frame.pack(fill="x", padx=10)
tk.Label(record_buttons_frame, text="Made a mistake? Click a record below, then:").pack(side="left")
tk.Button(record_buttons_frame, text="Edit Selected", command=edit_record).pack(side="left", padx=5)
tk.Button(record_buttons_frame, text="Delete Selected", command=delete_record).pack(side="left")

trans_tree_frame = tk.Frame(trans_tab)
trans_tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

trans_tree = ttk.Treeview(trans_tree_frame, columns=("Date", "Location", "Type", "Item", "Qty", "Unit", "Total"), show="headings", selectmode="browse")
trans_tree.heading("Date", text="Date")
trans_tree.heading("Location", text="Location")
trans_tree.heading("Type", text="Type")
trans_tree.heading("Item", text="Item")
trans_tree.heading("Qty", text="Quantity")
trans_tree.heading("Unit", text="Unit Price")
trans_tree.heading("Total", text="Total")
trans_tree.column("Date", width=90)
trans_tree.column("Location", width=150)
trans_tree.column("Type", width=80)
trans_tree.column("Item", width=120)
trans_tree.column("Qty", width=70, anchor="e")
trans_tree.column("Unit", width=90, anchor="e")
trans_tree.column("Total", width=100, anchor="e")

trans_scrollbar = tk.Scrollbar(trans_tree_frame, command=trans_tree.yview)
trans_tree.configure(yscrollcommand=trans_scrollbar.set)
trans_tree.pack(side="left", fill="both", expand=True)
trans_scrollbar.pack(side="right", fill="y")

# ----- inventory tab -----
inventory_tab = tk.Frame(notebook)
notebook.add(inventory_tab, text="Inventory")

inventory_filter_frame = tk.Frame(inventory_tab)
inventory_filter_frame.pack(fill="x", padx=10, pady=10)

tk.Label(inventory_filter_frame, text="Filter by Location:").pack(side="left")
inventory_filter_box = ttk.Combobox(inventory_filter_frame, state="readonly", values=["All"])
inventory_filter_box.set("All")
inventory_filter_box.pack(side="left", padx=5)
inventory_filter_box.bind("<<ComboboxSelected>>", show_inventory)
tk.Button(inventory_filter_frame, text="Clear Filter", command=clear_inventory_filter).pack(side="left")

inventory_tree_frame = tk.Frame(inventory_tab)
inventory_tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

inventory_tree = ttk.Treeview(inventory_tree_frame, columns=("Location", "Item", "OnHand", "Value"), show="headings")
inventory_tree.heading("Location", text="Location")
inventory_tree.heading("Item", text="Item")
inventory_tree.heading("OnHand", text="Quantity On Hand")
inventory_tree.heading("Value", text="Value at Cost")
inventory_tree.column("Location", width=200)
inventory_tree.column("Item", width=150)
inventory_tree.column("OnHand", width=130, anchor="e")
inventory_tree.column("Value", width=130, anchor="e")

inventory_scrollbar = tk.Scrollbar(inventory_tree_frame, command=inventory_tree.yview)
inventory_tree.configure(yscrollcommand=inventory_scrollbar.set)
inventory_tree.pack(side="left", fill="both", expand=True)
inventory_scrollbar.pack(side="right", fill="y")

# ----- income statement tab -----
income_tab = tk.Frame(notebook)
notebook.add(income_tab, text="Income Statement")

income_input_frame = tk.Frame(income_tab)
income_input_frame.pack(fill="x", padx=10, pady=10)

tk.Label(income_input_frame, text="Month (YYYY-MM):").pack(side="left")
month_entry = tk.Entry(income_input_frame, width=12)
month_entry.insert(0, datetime.date.today().strftime("%Y-%m"))
month_entry.pack(side="left", padx=5)
tk.Button(income_input_frame, text="Generate Report", command=show_income_statement).pack(side="left")
tk.Button(income_input_frame, text="Show Chart", command=chart_income_statement).pack(side="left", padx=5)

income_tree_frame = tk.Frame(income_tab)
income_tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

income_tree = ttk.Treeview(income_tree_frame, show="headings")
income_tree.tag_configure("bold", font=("Arial", 10, "bold"))

income_x_scrollbar = tk.Scrollbar(income_tree_frame, orient="horizontal", command=income_tree.xview)
income_tree.configure(xscrollcommand=income_x_scrollbar.set)
income_x_scrollbar.pack(side="bottom", fill="x")
income_tree.pack(fill="both", expand=True)

# ----- items sold tab -----
sold_tab = tk.Frame(notebook)
notebook.add(sold_tab, text="Items Sold")

sold_input_frame = tk.Frame(sold_tab)
sold_input_frame.pack(fill="x", padx=10, pady=10)

tk.Label(sold_input_frame, text="Month (YYYY-MM, blank = all time):").pack(side="left")
sold_month_entry = tk.Entry(sold_input_frame, width=12)
sold_month_entry.pack(side="left", padx=5)
tk.Button(sold_input_frame, text="Generate Report", command=show_items_sold).pack(side="left")
tk.Button(sold_input_frame, text="Show Chart", command=chart_items_sold).pack(side="left", padx=5)

sold_tree_frame = tk.Frame(sold_tab)
sold_tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

sold_tree = ttk.Treeview(sold_tree_frame, show="headings")

sold_x_scrollbar = tk.Scrollbar(sold_tree_frame, orient="horizontal", command=sold_tree.xview)
sold_tree.configure(xscrollcommand=sold_x_scrollbar.set)
sold_x_scrollbar.pack(side="bottom", fill="x")
sold_tree.pack(fill="both", expand=True)

# ----- fill everything in with the saved data -----
set_today()
show_locations()
update_location_lists()
show_transactions()
show_income_statement()
show_items_sold()

location_entry.focus()
window.mainloop()