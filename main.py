
import csv
import json
import os
from datetime import datetime

# FILE NAMES
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CSV_FILE = os.path.join(BASE_DIR, "products.csv")
INVENTORY_FILE = os.path.join(BASE_DIR, "inventory.json")
TRANSACTIONS_FILE = os.path.join(BASE_DIR, "transactions.json")


# LOAD PRODUCTS
def load_products():

    # Check if saved inventory exists
    if os.path.exists(INVENTORY_FILE):
        try:
            with open(INVENTORY_FILE, "r") as file:
                saved_products = json.load(file)

                if isinstance(saved_products, list) and saved_products:
                    print("Loading saved inventory...")
                    return saved_products

        except (json.JSONDecodeError, OSError):
            print("Loading original products from CSV...")

    # Read products from CSV
    products = []

    try:
        with open(CSV_FILE, "r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            for row in reader:
                products.append({
                    "product_id": row["product_id"].strip(),
                    "product_name": row["product_name"].strip(),
                    "price": float(row["price"]),
                    "stock": int(row["stock"])
                })

        print("Products loaded:", len(products))

    except (FileNotFoundError, KeyError, ValueError) as error:
        print("Error loading products:", error)

    return products


# LOAD PREVIOUS TRANSACTIONS
def load_transactions():

    if os.path.exists(TRANSACTIONS_FILE):
        try:
            with open(TRANSACTIONS_FILE, "r") as file:
                data = json.load(file)

                if isinstance(data, list):
                    return data

        except (json.JSONDecodeError, OSError):
            print("No previous transactions found.")

    return []


products = load_products()
transactions = load_transactions()


# SAVE FILES
def save_inventory():
    with open(INVENTORY_FILE, "w") as file:
        json.dump(products, file, indent=4)


def save_transactions():
    try:
        with open(TRANSACTIONS_FILE, "w", encoding="utf-8") as file:
            json.dump(transactions, file, indent=4)

        print("Transactions saved successfully!")

    except (OSError, TypeError) as error:
        print("Error saving transactions:", error)
        raise

# DISPLAY PRODUCTS
def display_products():

    print("\n========== AVAILABLE PRODUCTS ==========")
    print(f"{'ID':<10}{'PRODUCT':<20}{'PRICE':>12}{'STOCK':>10}")
    print("-" * 52)

    for product in products:
        print(
            f"{product['product_id']:<10}"
            f"{product['product_name']:<20}"
            f"₱{product['price']:>10,.2f}"
            f"{product['stock']:>10}"
        )

    print("-" * 52)


# CALCULATE DISCOUNT
def calculate_discount(total):

    if total < 0:
        raise ValueError("Invalid purchase amount.")

    if total < 2000:
        rate = 0
    elif total < 5000:
        rate = 0.05
    elif total < 10000:
        rate = 0.10
    else:
        rate = 0.15

    discount = total * rate

    return discount, rate


# GENERATE RECEIPT
def generate_receipt(transaction):

    print("\n==========================================")
    print("          COMPUTER ACCESSORIES")
    print("                  STORE")
    print("==========================================")

    print("Transaction ID:", transaction["transaction_id"])
    print("Date:", transaction["date"])

    print("------------------------------------------")
    print(f"{'PRODUCT':<18}{'QTY':>5}{'PRICE':>10}")
    print("------------------------------------------")

    for item in transaction["items"]:
        print(
            f"{item['product_name']:<18}"
            f"{item['quantity']:>5}"
            f"{item['price']:>10,.2f}"
        )

    print("------------------------------------------")
    print(f"Subtotal:       ₱{transaction['subtotal']:,.2f}")
    print(f"Discount:       ₱{transaction['discount']:,.2f}")
    print(f"Total Amount:   ₱{transaction['total']:,.2f}")
    print("==========================================")
    print("       THANK YOU FOR YOUR PURCHASE!")
    print("==========================================")


# PURCHASE PRODUCTS
def purchase_products():

    if not products:
        print("No products available.")
        return

    display_products()

    cart = []

    try:
        while True:

            product_id = input(
                "\nEnter Product ID (or DONE to finish): "
            ).strip().upper()

            if product_id == "DONE":
                break

            product = None

            for p in products:
                if p["product_id"] == product_id:
                    product = p
                    break

            if product is None:
                raise ValueError("Product ID does not exist.")

            quantity = int(input("Enter quantity: "))

            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero.")

            already_ordered = 0

            for item in cart:
                if item["product_id"] == product_id:
                    already_ordered += item["quantity"]

            available_stock = product["stock"] - already_ordered

            if quantity > available_stock:
                raise ValueError(
                    f"Insufficient stock! Available: {available_stock}"
                )

            cart.append({
                "product_id": product["product_id"],
                "product_name": product["product_name"],
                "price": product["price"],
                "quantity": quantity,
                "subtotal": product["price"] * quantity
            })

            print("Product added to cart!")

            another = input(
                "Add another product? (Y/N): "
            ).strip().upper()

            if another != "Y":
                break

        if not cart:
            raise ValueError("Your cart is empty.")

        subtotal = sum(item["subtotal"] for item in cart)

        discount, rate = calculate_discount(subtotal)

        total = subtotal - discount

        print("\n========== ORDER SUMMARY ==========")

        for item in cart:
            print(
                f"{item['product_name']} x {item['quantity']} "
                f"= ₱{item['subtotal']:,.2f}"
            )

        print(f"\nSubtotal: ₱{subtotal:,.2f}")
        print(f"Discount ({rate * 100:.0f}%): ₱{discount:,.2f}")
        print(f"Total: ₱{total:,.2f}")

        confirm = input(
            "\nConfirm purchase? (Y/N): "
        ).strip().upper()

        if confirm != "Y":
            print("Purchase cancelled.")
            return

        # Create transaction record
        transaction = {
            "transaction_id": "TRX-" + datetime.now().strftime(
                "%Y%m%d%H%M%S%f"
            ),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "items": cart,
            "subtotal": subtotal,
            "discount_rate": rate,
            "discount": discount,
            "total": total
        }

        # Update product stocks
        for item in cart:
            for product in products:
                if product["product_id"] == item["product_id"]:
                    product["stock"] -= item["quantity"]

        transactions.append(transaction)

        # Save inventory and transactions
        try:
            save_inventory()
            save_transactions()

        except OSError as error:
            # Restore stocks if saving fails
            for item in cart:
                for product in products:
                    if product["product_id"] == item["product_id"]:
                        product["stock"] += item["quantity"]

            transactions.pop()

            print("Unable to save transaction:", error)
            print("Purchase was not completed.")
            return

        print("\nPurchase completed successfully!")

        generate_receipt(transaction)

    except ValueError as error:
        print("\nInvalid transaction:", error)
        print("Please try again.")

    except Exception as error:
        print("\nAn error occurred:", error)


# RESTOCK PRODUCTS
def restock_products():

    if not products:
        print("No products available.")
        return

    display_products()

    try:
        product_id = input(
            "\nEnter Product ID to restock: "
        ).strip().upper()

        product = None

        for p in products:
            if p["product_id"] == product_id:
                product = p
                break

        if product is None:
            raise ValueError("Product ID does not exist.")

        quantity = int(input("Enter quantity to add: "))

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        product["stock"] += quantity

        save_inventory()

        print("\nStock updated successfully!")
        print("Product:", product["product_name"])
        print("New stock:", product["stock"])

    except ValueError as error:
        print("\nInvalid restock:", error)

    except OSError as error:
        print("\nUnable to save inventory:", error)

    except Exception as error:
        print("\nAn error occurred:", error)


# SALES SUMMARY
def sales_summary():

    print("\n========== SALES SUMMARY ==========")

    if not transactions:
        print("No sales transactions recorded.")
        return

    total_sales = 0
    total_discount = 0
    total_items_sold = 0

    product_sales = {}

    for transaction in transactions:

        total_sales += transaction["total"]
        total_discount += transaction["discount"]

        for item in transaction["items"]:

            total_items_sold += item["quantity"]

            name = item["product_name"]

            if name not in product_sales:
                product_sales[name] = 0

            product_sales[name] += item["quantity"]

    print("Total Transactions:", len(transactions))
    print("Total Items Sold:", total_items_sold)
    print(f"Total Discounts: ₱{total_discount:,.2f}")
    print(f"Total Sales: ₱{total_sales:,.2f}")

    print("\n========== PRODUCTS SOLD ==========")

    for name, quantity in product_sales.items():
        print(f"{name}: {quantity} sold")


# MAIN MENU
def main():

    while True:

        print("\n====================================")
        print(" COMPUTER ACCESSORIES STORE SYSTEM")
        print("====================================")
        print("[1] Display All Products")
        print("[2] Purchase Products")
        print("[3] Restock Products")
        print("[4] Sales Summary")
        print("[5] Exit")
        print("====================================")

        try:
            choice = input("Enter your choice: ").strip()

            if choice == "1":
                display_products()

            elif choice == "2":
                purchase_products()

            elif choice == "3":
                restock_products()

            elif choice == "4":
                sales_summary()

            elif choice == "5":
                print("\nThank you for using the system!")
                break

            else:
                raise ValueError("Invalid choice. Select 1-5.")

        except ValueError as error:
            print("\nError:", error)

        except Exception as error:
            print("\nUnexpected error:", error)


# RUN PROGRAM
if __name__ == "__main__":
    main()
