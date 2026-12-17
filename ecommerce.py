
# E-Commerce Order Processing System

from decimal import Decimal, ROUND_HALF_UP
DEFAULT_CURRENCY = "$"
DISCOUNT_TIERS = ((1000, 0.15), (500, 0.10), (200, 0.05))   
FREE_SHIPPING_THRESHOLD = 500
SHIPPING_FEE = 20
MAX_AMOUNT = 10 ** 9            
DEFAULT_OPTIONS = {
    "include_shipping": True,
    "apply_discount": True,
    "free_shipping_threshold": FREE_SHIPPING_THRESHOLD,
    "shipping_fee": SHIPPING_FEE,
}
BOOLEAN_OPTIONS = ("include_shipping", "apply_discount")
NUMERIC_OPTIONS = ("free_shipping_threshold", "shipping_fee")
STATUSES = ("paid", "pending", "rejected")
DEFAULT_LOW_STOCK_LIMIT = 10
NUMBER_LIMIT = 10 ** 19        
TEXT_LIMIT = 30                


# starter data
def get_starter_products():
    return {
        "P001": {"name": "Laptop", "price": 1200, "category": "Electronics", "stock": 10},
        "P002": {"name": "Mouse", "price": 25, "category": "Accessories", "stock": 50},
        "P003": {"name": "Keyboard", "price": 75, "category": "Accessories", "stock": 20},
        "P004": {"name": "Monitor", "price": 300, "category": "Electronics", "stock": 15},
    }


def get_starter_orders():
    return [
        {"order_id": "ORD001", "customer": "Ali",
         "items": [{"product_id": "P001", "quantity": 1},
                   {"product_id": "P002", "quantity": 2}],
         "payment_status": "paid"},
        {"order_id": "ORD002", "customer": "Ahmed",
         "items": [{"product_id": "P003", "quantity": 2},
                   {"product_id": "P004", "quantity": 1}],
         "payment_status": "paid"},
        {"order_id": "ORD003", "customer": "Ali",
         "items": [{"product_id": "P002", "quantity": 5}],
         "payment_status": "pending"},
    ]


# safe helpers
def describe(value):
    if isinstance(value, str):
        return repr(value[:TEXT_LIMIT]) + ("..." if len(value) > TEXT_LIMIT else "")
    if value is None or isinstance(value, (bool, float)):
        return repr(value)
    if isinstance(value, int):
        return repr(value) if abs(value) < 10 ** 15 else "<very large int>"
    return f"<{type(value).__name__}>"


def is_number(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and value == value and abs(value) <= NUMBER_LIMIT)


def sum_amounts(*amounts):
    return round(sum(a for a in amounts if is_number(a)), 2)


def calculate_total(subtotal, *adjustments):
    return sum_amounts(subtotal, *adjustments)


# validation
def is_valid_amount(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if value != value: 
        return False
    return 0 <= value <= MAX_AMOUNT

def to_cents(value):
    if not is_valid_amount(value):
        return None
    cents = Decimal(str(value))* 100
    if cents != cents.to_integral_value():
        return None
    return int(cents)

def from_cents(cents):
    return cents / 100

def is_valid_money(value):
    return to_cents(value) is not None

def is_valid_whole_number(value, minimum=0):
    return (isinstance(value, int) and not isinstance(value, bool)
            and minimum <= value <= MAX_AMOUNT)


def check_product(product):
    if not isinstance(product, dict):
        return "Invalid product data"
    for field in ("name", "category"):
        if not isinstance(product.get(field), str) or not product[field].strip():
            return f"Invalid product {field}"
        
    price_cents = to_cents(product.get("price"))
    if price_cents is None or price_cents < 1:
        return "Invalid product price"
    if not is_valid_whole_number(product.get("stock")):
        return "Invalid product stock"
    return ""


def validate_order(order, products):
    if not isinstance(order, dict):
        return ["Order is not a valid object"]
    if not isinstance(products, dict) or not products:
        return ["No products available"]

    errors = []
    for field in ("order_id", "customer"):
        if not isinstance(order.get(field), str) or not order[field].strip():
            errors.append(f"Missing or invalid {field}")
    if order.get("payment_status") not in ("paid", "pending"):
        errors.append(f"Invalid payment_status: {describe(order.get('payment_status'))}")

    items = order.get("items")
    if not isinstance(items, list) or not items:
        errors.append("Order has no items")
        return errors

    requested = {}                        
    for item in items:
        if not isinstance(item, dict):
            errors.append("Invalid item entry")
            continue
        pid, qty = item.get("product_id"), item.get("quantity")

        if not isinstance(pid, str) or pid not in products:
            errors.append(f"Invalid product ID: {describe(pid)}")
        elif not is_valid_whole_number(qty, minimum=1):
            errors.append(f"Invalid quantity for {pid}: {describe(qty)}")
        else:
            requested[pid] = requested.get(pid, 0) + qty

    for pid, qty in requested.items():    
        problem = check_product(products[pid])
        if problem:
            errors.append(f"{problem} for {pid}")
        elif qty > products[pid]["stock"]:
            errors.append(f"Insufficient stock for {pid}: requested {qty}, "
                          f"available {products[pid]['stock']}")
    return errors


# calculations
def valid_lines(order, products):
    items = order.get("items") if isinstance(order, dict) else None
    if not isinstance(items, list) or not isinstance(products, dict):
        return []
    return [(i["product_id"], i["quantity"]) for i in items
            if isinstance(i, dict) and isinstance(i.get("product_id"), str)
            and i["product_id"] in products
            and check_product(products[i["product_id"]]) == ""
            and is_valid_whole_number(i.get("quantity"), minimum=1)]


def calculate_order_subtotal(order, products):
    line_items = [{"product_id": pid, "quantity": qty,
                   "line_total": products[pid]["price"] * qty}
                  for pid, qty in valid_lines(order, products)]
    return sum_amounts(*[line["line_total"] for line in line_items]), line_items

def raises_error(exc_type, func, *args, **kwargs):
    """True agar func exc_type raise kare."""
    try:
        func(*args, **kwargs)
    except exc_type:
        return True
    return False
def calculate_discount(subtotal):
    if not is_number(subtotal):
        return 0
    subtotal_cents = int(Decimal(str(subtotal))* 100)
    for minimum, rate in DISCOUNT_TIERS:
        if subtotal_cents >= int(Decimal(str(minimum))* 100):
            discount_cents = (Decimal(subtotal_cents)*Decimal(str(rate))
                               ).quantize(Decimal(1), rounding=ROUND_HALF_UP)
            return from_cents(int(discount_cents))
    return 0


def calculate_shipping(subtotal, free_threshold=FREE_SHIPPING_THRESHOLD,
                       fee=SHIPPING_FEE):
    if not is_valid_money(free_threshold):
        raise ValueError("free_threshold must be a valid amount in whole cents")
    if not is_valid_money(fee):
        raise ValueError("fee must be a valid amount in whole cents")
    return 0 if is_number(subtotal) and subtotal >= free_threshold else fee


# options
def resolve_options(options):
    unknown = sorted(key for key in options if key not in DEFAULT_OPTIONS)
    if unknown:
        return None, f"Unknown option(s): {', '.join(unknown)}"
    merged = {**DEFAULT_OPTIONS, **options}
    bad = [k for k in BOOLEAN_OPTIONS if not isinstance(merged[k], bool)]
    bad += [k for k in NUMERIC_OPTIONS if not is_valid_money(merged[k])]
    if bad:
        return None, f"Invalid value for option(s): {', '.join(sorted(bad))}"
    return merged, None


# processing
def clean_text(value):
    return value.strip() if isinstance(value, str) and value.strip() else "UNKNOWN"


def build_rejection(order, errors):
    is_dict = isinstance(order, dict)
    return {
        "order_id": clean_text(order.get("order_id") if is_dict else None),
        "customer": clean_text(order.get("customer") if is_dict else None),
        "status": "rejected", "items": [], "subtotal": 0, "discount": 0,
        "shipping": 0, "total": 0, "errors": errors,
    }


def update_inventory(order, products):
    for pid, qty in valid_lines(order, products):
        if qty <= products[pid]["stock"]:
            products[pid]["stock"] -= qty


def process_order(order, products, /, processed_ids=None, **options):
    if processed_ids is not None and not  isinstance(processed_ids,set):
       raise TypeError("processed_ids must be a set") 
    opts, option_error = resolve_options(options)
    if option_error:
        return build_rejection(order, [option_error])
    order_id = clean_text(order.get("order_id")if isinstance(order, dict)else None)
    if processed_ids is not None and order_id in processed_ids:
        return build_rejection(order,["Duplicate order_id"])

    errors = validate_order(order, products)
    if errors:
        return build_rejection(order, errors)

    subtotal, line_items = calculate_order_subtotal(order, products)
    discount = calculate_discount(subtotal) if opts["apply_discount"] else 0
    shipping = (calculate_shipping(subtotal, opts["free_shipping_threshold"],
                                   opts["shipping_fee"])
                if opts["include_shipping"] else 0)
    total = calculate_total(subtotal, -discount, shipping)

    if not all(is_valid_amount(amount) for amount in (subtotal, discount, shipping, total)):
        return build_rejection(order, ["Calculated amount is invalid or too large"])

    status = "paid" if order["payment_status"] == "paid" else "pending"
    if status == "paid":
        update_inventory(order, products)

        if processed_ids is not None:
            processed_ids.add(order_id)

    return {
        "order_id": clean_text(order["order_id"]),
        "customer": clean_text(order["customer"]),  
        "status": status, "items": line_items, "subtotal": subtotal,
        "discount": discount, "shipping": shipping, "total": total, "errors": [],
    }


def process_all_orders(orders, products, /, processed_ids, **options):
    if not isinstance(processed_ids, set):
        raise TypeError("processed_ids must be a set")
    
    if not isinstance(orders, list):
        return []




    
    results = []
    for order in orders:
        result = process_order(order, products,processed_ids=processed_ids, **options)
        results.append(result)
    return results


# LEGB closures
def make_money_formatter(symbol=None):
    if not isinstance(symbol, str):       
        symbol = DEFAULT_CURRENCY       

    def format_money(amount):
        
        try:
            return symbol + format(amount, ".2f")
        except (TypeError, ValueError, OverflowError):
            return "N/A"               

    return format_money


def make_status_tracker():
    counts = {status: 0 for status in STATUSES}

    def record(status):
        if status in counts:              
            counts[status] += 1          

    def summary():
        return dict(counts)               

    return record, summary


#  reports
def is_valid_result(result):
    if not isinstance(result, dict) or result.get("status") not in STATUSES:
        return False
    if not all(isinstance(result.get(f), str) for f in ("order_id", "customer")):
        return False
    if result["status"] == "rejected":
        errors = result.get("errors")
        return isinstance(errors, list) and all(isinstance(e, str) for e in errors)
    items = result.get("items")
    if not isinstance(items, list):
        return False
    for line in items:
        if not (isinstance(line, dict) and isinstance(line.get("product_id"), str)
                and is_valid_whole_number(line.get("quantity"), minimum=1)):
            return False
    return all(is_valid_amount(result.get(k))
               for k in ("subtotal", "discount", "shipping", "total"))


def usable_results(processed_orders):
  
    if not isinstance(processed_orders, list):
        return []
    return [o for o in processed_orders if is_valid_result(o)]


def product_label(products, product_id):
    
    record = products.get(product_id) if isinstance(products, dict) else None
    if isinstance(record, dict) and isinstance(record.get("name"), str):
        return record["name"]
    return str(product_id)


def generate_customer_report(processed_orders):
    
    results = usable_results(processed_orders)
    spending = {}
    for order in results:
        if order["status"] == "paid":
            spending[order["customer"]] = sum_amounts(
                spending.get(order["customer"], 0), order["total"])

    ranking = sorted(spending.items(), key=lambda pair: pair[1], reverse=True)
    top = [name for name, amount in ranking if amount == ranking[0][1]]
    return {
        "top_customers": top,
        "top_spend": ranking[0][1] if ranking else 0,
        "ranking": ranking,
     
        "unique_customers": {o["customer"] for o in results
                             if o["status"] != "rejected"},
    }


def generate_product_report(processed_orders, products,
                            low_stock_limit=DEFAULT_LOW_STOCK_LIMIT):
    
    warnings = []
    if not is_valid_whole_number(low_stock_limit):
        warnings.append(f"Invalid low_stock_limit {describe(low_stock_limit)}; "
                        f"using {DEFAULT_LOW_STOCK_LIMIT}")
        low_stock_limit = DEFAULT_LOW_STOCK_LIMIT
    catalogue = products if isinstance(products, dict) else {}

    units = {}
    for order in usable_results(processed_orders):
        if order["status"] == "paid":
            for item in order["items"]:
                units[item["product_id"]] = (
                    units.get(item["product_id"], 0) + item["quantity"])

    ranking = sorted(units.items(), key=lambda pair: pair[1], reverse=True)
    best = [product_label(catalogue, pid)
            for pid, qty in ranking if qty == ranking[0][1]]

    low_stock = sorted(
        [{"product_id": pid, "name": info["name"], "stock": info["stock"]}
         for pid, info in catalogue.items()
         if check_product(info) == "" and info["stock"] <= low_stock_limit],
        key=lambda entry: entry["stock"],
    )
    return {
        "best_products": best,
        "best_product_units": ranking[0][1] if ranking else 0,
        "units_by_product": dict(ranking),
        
        "categories_sold": {catalogue[pid]["category"] for pid in units
                            if check_product(catalogue.get(pid)) == ""},
        "low_stock": low_stock,
        "warnings": warnings,
    }


def generate_sales_report(processed_orders, products,
                          low_stock_limit=DEFAULT_LOW_STOCK_LIMIT):
   
    results = usable_results(processed_orders)
    record, summary = make_status_tracker()
    for order in results:
        record(order["status"])
    counts = summary()

    paid = [o for o in results if o["status"] == "paid"]
    report = {
        "total_orders": len(results),
        "paid_orders": counts["paid"],
        "pending_orders": counts["pending"],
        "rejected_orders": counts["rejected"],
        "total_revenue": sum_amounts(*[o["total"] for o in paid]),
        "total_discount": sum_amounts(*[o["discount"] for o in paid]),
        "total_shipping": sum_amounts(*[o["shipping"] for o in paid]),
        "rejection_details": [{"order_id": o["order_id"], "errors": o["errors"]}
                              for o in results if o["status"] == "rejected"],
    }
    report.update(generate_customer_report(results))
    product_report = generate_product_report(results, products, low_stock_limit)
    report.update(product_report)
    skipped = (len(processed_orders) - len(results)
               if isinstance(processed_orders, list) else 0)
    if skipped:
        report["warnings"] = product_report["warnings"] + [
            f"{skipped} malformed result(s) were ignored"]
    return report


def join_names(value):
   
    if isinstance(value, set):
        value = sorted(str(v) for v in value)
    return ", ".join(str(v) for v in value) if isinstance(value, (list, tuple)) else ""


def print_report(report, processed_orders, money=None):
    
    formatter = money if callable(money) else make_money_formatter()

    def money(amount):                    
        try:
            return str(formatter(amount))
        except Exception:
            return "N/A"

    if not isinstance(report, dict):
        print("No report to display.")
        return
    get = report.get

    print("=" * 56)
    print("ORDER RESULTS")
    print("=" * 56)
    for o in usable_results(processed_orders):
        if o["status"] == "rejected":
            print(f"{o['order_id']}: REJECTED -> {'; '.join(o['errors'])}")
        else:
            print(f"{o['order_id']}: {o['status'].upper():8} "
                  f"subtotal={money(o['subtotal'])} discount={money(o['discount'])} "
                  f"shipping={money(o['shipping'])} total={money(o['total'])}")

    print("\n" + "=" * 56)
    print("SALES REPORT")
    print("=" * 56)
    print(f"Total orders:        {get('total_orders', 0)}")
    print(f"Paid orders:         {get('paid_orders', 0)}")
    print(f"Pending orders:      {get('pending_orders', 0)}")
    print(f"Rejected orders:     {get('rejected_orders', 0)}")
    print(f"Total revenue:       {money(get('total_revenue', 0))}")
    print(f"Discount given:      {money(get('total_discount', 0))}")
    print(f"Shipping collected:  {money(get('total_shipping', 0))}")
    print(f"Top customer(s):     {join_names(get('top_customers')) or 'None'}"
          f" ({money(get('top_spend', 0))})")
    print(f"Best-selling:        {join_names(get('best_products')) or 'None'}"
          f" ({get('best_product_units', 0)} units each)")
    print(f"Unique customers:    {join_names(get('unique_customers'))}")
    print(f"Categories sold:     {join_names(get('categories_sold'))}")
    print("Low-stock products:")
    low_stock = [p for p in (get("low_stock") or []) if isinstance(p, dict)] \
        if isinstance(get("low_stock"), list) else []
    for p in low_stock:
        print(f"  - {p.get('product_id', '?')} {p.get('name', '?')}: {p.get('stock', '?')} left")
    if not low_stock:
        print("  None")
    for warning in (get("warnings") if isinstance(get("warnings"), list) else []):
        print(f"Warning: {warning}")


# tests
def make_order(items, status="paid", order_id="T1", customer="Test"):
    return {"order_id": order_id, "customer": customer,
            "items": items, "payment_status": status}


def item_of(product_id, quantity):
    return {"product_id": product_id, "quantity": quantity}


def mouse(qty):
    return [{"product_id": "P002", "quantity": qty}]


# main
def main():

    products = get_starter_products()
    orders = get_starter_orders() + [
       
        {"order_id": "ORD004", "customer": "Sara",
         "items": [{"product_id": "P999", "quantity": 1}], "payment_status": "paid"},
        {"order_id": "ORD005", "customer": "Sara",
         "items": [{"product_id": "P001", "quantity": 50}], "payment_status": "paid"},
        {"order_id": "ORD006", "customer": "Bilal",
         "items": [{"product_id": "P002", "quantity": -2}], "payment_status": "paid"},
        {"order_id": "ORD001", "customer": "Ali",            
         "items": [{"product_id": "P002", "quantity": 1}], "payment_status": "paid"},
    ]

    money = make_money_formatter()
    processed = process_all_orders(orders, products, processed_ids=set())
    report = generate_sales_report(processed, products)
    print_report(report, processed, money)

    print("\nInventory after processing (real product data is updated):")
    for pid, info in products.items():
        print(f"  {pid} {info['name']}: {info['stock']}")

    print("\n--- Same orders with apply_discount=False, include_shipping=False ---")
    products_2 = get_starter_products()
    processed_2 = process_all_orders(orders, products_2,processed_ids=set(),
                                     apply_discount=False, include_shipping=False)
    report_2 = generate_sales_report(processed_2, products_2)
    print(f"Revenue: {money(report_2['total_revenue'])} | "
          f"Discount: {money(report_2['total_discount'])} | "
          f"Shipping: {money(report_2['total_shipping'])}")


if __name__ == "__main__":
    main()
