import ecommerce as op
from ecommerce import(make_order,raises_error,item_of,mouse,describe,get_starter_products,process_all_orders,process_order,generate_customer_report,generate_product_report,generate_sales_report)

results = []                                    # (test name, passed?)

def check(name, condition):
    results.append((name, bool(condition)))

def fresh():
    return op.get_starter_products()

def item(pid, qty):
    return {"product_id": pid, "quantity": qty}

def order(items, status="paid", oid="T1", customer="Test"):
    return {"order_id": oid, "customer": customer, "items": items, "payment_status": status}

def is_rejected(an_order, products=None):
    """True if the order is rejected AND the products were left untouched."""
    products = fresh() if products is None else products
    before = repr(products)
    return op.process_order(an_order, products)["status"] == "rejected" and repr(products) == before

def report_for(orders, products, **options):
    return op.generate_sales_report(op.process_all_orders(orders, products,processed_ids=set()), products, **options)

def raises_type_error(func, *args, **kwargs):
    """True agar func TypeError raise kare."""
    try:
        func(*args, **kwargs)
    except TypeError:
        return True
    return False

def required_edge_cases():
    check("1. unknown product ID", is_rejected(order([item("P999", 1)])))
    check("2. zero quantity", is_rejected(order([item("P002", 0)])))
    check("3. negative quantity", is_rejected(order([item("P002", -2)])))
    p = fresh()
    check("4a. quantity above stock", is_rejected(order([item("P001", 11)])))
    check("4b. quantity equal to stock is accepted",
          op.process_order(order([item("P001", 10)]), p)["status"] == "paid" and p["P001"]["stock"] == 0)
    check("5. order with no items", is_rejected(order([])) and is_rejected(order(None)))
    check("6. invalid payment status",
          all(is_rejected(order([item("P002", 1)], s)) for s in ("refunded", "PAID", None)))
    check("7a. empty products dictionary", is_rejected(order([item("P001", 1)]), {}))
    check("7b. report with empty products",
          report_for([order([item("P001", 1)])], {})["rejected_orders"] == 1)
    report = report_for([], fresh())
    check("8a. empty orders list", op.process_all_orders([],fresh(),processed_ids=set()) == [])
    check("8b. empty report is all zeros", report["total_orders"] == 0 and report["total_revenue"] == 0
          and report["top_customers"] == [] and report["best_products"] == [])
    report = report_for([order([item("P002", 4)], oid="A", customer="Ali"),
                         order([item("P002", 4)], oid="B", customer="Ali"),
                         order([item("P003", 1)], oid="C", customer="Sara")], fresh())
    check("9. same customer: spend combined, counted once",
          report["top_customers"] == ["Ali"] and report["top_spend"] == 240
          and report["unique_customers"] == {"Ali", "Sara"})
    report = report_for(op.get_starter_orders(), fresh())
    check("10. tie in top-selling products", sorted(report["best_products"]) == ["Keyboard", "Mouse"])
    check("11a. no low-stock products", report_for([], fresh(), low_stock_limit=5)["low_stock"] == [])
    check("11b. low-stock product appears when stock is low",
          [e["name"] for e in report["low_stock"]] == ["Laptop"])

def business_rules():
    check("discount tiers", [op.calculate_discount(s) for s in (199.99, 200, 500, 1000)] == [0, 10, 50, 150])
    check("shipping rule", op.calculate_shipping(499.99) == 20 and op.calculate_shipping(500) == 0)
    p = fresh()
    r = op.process_order(order([item("P002", 8)]), p)               # $200 -> 5% off + $20
    check("paid order totals and stock",
          (r["discount"], r["shipping"], r["total"]) == (10, 20, 210) and p["P002"]["stock"] == 42)
    p = fresh()
    r = op.process_order(order([item("P002", 5)], "pending"), p)
    check("pending: stock kept, amount due kept",
          r["status"] == "pending" and r["total"] == 145 and p["P002"]["stock"] == 50)
    p = fresh()
    report = report_for(op.get_starter_orders(), p)
    check("starter data report", (report["paid_orders"], report["pending_orders"]) == (2, 1)
          and report["total_revenue"] == 1510 and report["total_discount"] == 210
          and report["total_shipping"] == 20 and report["top_customers"] == ["Ali"])
    check("real inventory updated", [p[k]["stock"] for k in sorted(p)] == [9, 48, 18, 14])

def extra_edge_cases():
    p = fresh()
    done = op.process_all_orders([order([item("P002", 1)], oid="A"),
                                  order([item("P002", 1)], oid="A")], p,
                                 processed_ids=set())
    check("duplicate order ID rejected, stock reduced once",
          [r["status"] for r in done] == ["paid", "rejected"] and p["P002"]["stock"] == 49)
    r = op.process_order(order([item("P002", 8)]), fresh(), apply_discount=False, include_shipping=False)
    check("options turn off discount and shipping", r["total"] == 200)
    check("misspelled option is rejected",
          op.process_order(order([item("P002", 1)]), fresh(), apply_discont=False)["status"] == "rejected")
    nan_catalogue = {"P1": {"name": "X", "category": "Y", "price": float("nan"), "stock": 5}}
    check("NaN price rejected", is_rejected(order([item("P1", 1)]), nan_catalogue))
    check("garbage orders never crash", all(is_rejected(o) for o in (None, {}, [], "text", 42)))

def new_review_fixes():
    # --- Problem 1: duplicate protection across batches and direct calls ---
    p = fresh()
    shared = set()
    op.process_all_orders([order([item("P002", 1)], oid="A")], p, processed_ids=shared)
    second = op.process_all_orders([order([item("P002", 1)], oid="A")], p, processed_ids=shared)
    check("duplicate across separate batches rejected, stock reduced once",
          second[0]["status"] == "rejected" and p["P002"]["stock"] == 49)

    p = fresh()
    shared = set()
    op.process_order(order([item("P002", 1)], oid="B"), p, processed_ids=shared)
    again = op.process_order(order([item("P002", 1)], oid="B"), p, processed_ids=shared)
    check("duplicate direct calls rejected, stock reduced once",
          again["status"] == "rejected" and p["P002"]["stock"] == 49)

    
    p = fresh()
    p["P002"]["price"] = 0.001
    check("fractional-cent price rejected, stock untouched",
          is_rejected(order([item("P002", 1)]), p))
    check("to_cents conversion",
          op.to_cents(26.75) == 2675 and op.to_cents(0.001) is None
          and op.to_cents(19.999) is None)

    
    check("discount rounds half up consistently",
          op.calculate_discount(200.50) == 10.03 and op.calculate_discount(201.10) == 10.06)

def processed_ids_check_tests():
    bad_values = ([], frozenset(), {}, (), "ORD1", 5)

    # ---- process_order: galat type par error ----
    ok = True
    for bad in bad_values:
        p = fresh()
        raised = raises_type_error(op.process_order, order([item("P002", 2)]), p,
                                   processed_ids=bad)
        if not (raised and p["P002"]["stock"] == 50):
            ok = False
    check("process_order: non-set processed_ids raises TypeError, stock untouched", ok)

    check("process_order: check runs before order validation",
          raises_type_error(op.process_order, "not an order", fresh(), processed_ids=[]))

    check("process_order: check runs before option validation",
          raises_type_error(op.process_order, order([item("P002", 2)]), fresh(),
                            processed_ids=[], bad_option=1))

    # ---- process_order: sahi input ----
    p = fresh()
    ids = set()
    r = op.process_order(order([item("P002", 2)]), p, processed_ids=ids)
    check("process_order: set accepted, ID recorded, stock reduced",
          r["status"] == "paid" and "T1" in ids and p["P002"]["stock"] == 48)

    p = fresh()
    r = op.process_order(order([item("P002", 2)]), p, processed_ids=None)
    check("process_order: None still allowed",
          r["status"] == "paid" and p["P002"]["stock"] == 48)

    p = fresh()
    r = op.process_order(order([item("P002", 2)]), p)
    check("process_order: processed_ids omitted still works",
          r["status"] == "paid" and p["P002"]["stock"] == 48)

    # ---- process_all_orders: galat type par error ----
    ok = True
    for bad in bad_values + (None,):
        p = fresh()
        raised = raises_type_error(op.process_all_orders, [order([item("P002", 2)])], p,
                                   processed_ids=bad)
        if not (raised and p["P002"]["stock"] == 50):
            ok = False
    check("process_all_orders: non-set (and None) raises TypeError, stock untouched", ok)

    check("process_all_orders: check runs before orders-is-list check",
          raises_type_error(op.process_all_orders, "not a list", fresh(), processed_ids=[]))

    # ---- process_all_orders: sahi input ----
    p = fresh()
    ids = set()
    res = op.process_all_orders([order([item("P002", 2)])], p, processed_ids=ids)
    check("process_all_orders: set accepted, ID recorded, stock reduced",
          res[0]["status"] == "paid" and "T1" in ids and p["P002"]["stock"] == 48)

    check("process_all_orders: valid set + non-list orders returns []",
          op.process_all_orders("not a list", fresh(), processed_ids=set()) == [])

    # ---- regression: purana behavior na tootay ----
    p = fresh()
    ids = set()
    op.process_order(order([item("P002", 2)], status="pending"), p, processed_ids=ids)
    check("pending order: stock unchanged, ID not recorded",
          p["P002"]["stock"] == 50 and ids == set())

    p = fresh()
    ids = set()
    r = op.process_order(order([item("P999", 1)]), p, processed_ids=ids)
    check("invalid order with valid set: rejected (not raised), ID not recorded",
          r["status"] == "rejected" and ids == set() and p["P002"]["stock"] == 50)

def shipping_helper_tests():
    bad_values = (-1, 0.001, float("nan"), "500", None, True, 10 ** 10)

    # galat threshold par error
    check("calculate_shipping: invalid threshold raises ValueError",
          all(op.raises_error(ValueError, op.calculate_shipping, 300, free_threshold=b)
              for b in bad_values))

    # galat fee par error
    check("calculate_shipping: invalid fee raises ValueError",
          all(op.raises_error(ValueError, op.calculate_shipping, 300, fee=b)
              for b in bad_values))

    # sahi values pehle jaisa kaam karein
    check("calculate_shipping: defaults still work",
          op.calculate_shipping(499.99) == 20 and op.calculate_shipping(500) == 0)

    check("calculate_shipping: custom valid threshold and fee",
          op.calculate_shipping(100, 50, 5) == 0 and op.calculate_shipping(40, 50, 5) == 5)

    check("calculate_shipping: zero fee and zero threshold are valid",
          op.calculate_shipping(10, 500, 0) == 0 and op.calculate_shipping(0, 0, 20) == 0)

    # process_order ka raasta abhi bhi reject karta hai, crash nahi
    r1 = op.process_order(order([item("P002", 1)]), fresh(), shipping_fee=-5)
    r2 = op.process_order(order([item("P002", 1)]), fresh(), free_shipping_threshold="abc")
    check("process_order: invalid shipping options still rejected, not raised",
          r1["status"] == "rejected" and r2["status"] == "rejected")

    # sahi custom options process_order mein kaam karein
    r = op.process_order(order([item("P002", 1)]), fresh(),
                         free_shipping_threshold=10, shipping_fee=3, apply_discount=False)
    check("process_order: valid custom shipping options applied",
          r["status"] == "paid" and r["shipping"] == 0)   # 25 >= 10, free shipping



if __name__ == "__main__":
    required_edge_cases()
    business_rules()
    extra_edge_cases()
    new_review_fixes()
    processed_ids_check_tests() 
    shipping_helper_tests()  
    
    for name, ok in results:
        print(("PASS  " if ok else "FAIL  ") + name)
    failed = [name for name, ok in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} tests passed")
    if failed:
        raise SystemExit(1)