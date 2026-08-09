import re

def clean_and_validate_products(raw_products):
    valid_products = []
    pattern = re.compile(r'^P\d{3}$')
    
    for p in raw_products:
        code = p.get("product_code", "").strip().upper()
        if pattern.match(code):
            p["product_code"] = code
            valid_products.append(p)
            
    return valid_products

def binary_search_product(products, target_code):
    target_code = target_code.strip().upper()
    left, right = 0, len(products) - 1
    
    while left <= right:
        mid = (left + right) // 2
        mid_code = products[mid]["product_code"]
        
        if mid_code == target_code:
            return products[mid]
        elif mid_code < target_code:
            left = mid + 1
        else:
            right = mid - 1
            
    return None

def sort_products_by_price_desc(products):
    if len(products) <= 1:
        return products
        
    mid = len(products) // 2
    left = sort_products_by_price_desc(products[:mid])
    right = sort_products_by_price_desc(products[mid:])
    
    sorted_list = []
    i = j = 0
    
    while i < len(left) and j < len(right):
        if left[i]["price"] >= right[j]["price"]:
            sorted_list.append(left[i])
            i += 1
        else:
            sorted_list.append(right[j])
            j += 1
            
    sorted_list.extend(left[i:])
    sorted_list.extend(right[j:])
    
    return sorted_list

def analyze_order_stats(orders):
    total_revenue = 0.0
    max_order = None
    max_amount = -1
    
    for o in orders:
        if o["status"] == "COMPLETED":
            total_revenue += o["amount"]
            
        if o["amount"] > max_amount:
            max_amount = o["amount"]
            max_order = o
            
    return {
        "total_revenue": total_revenue,
        "max_order": max_order
    }