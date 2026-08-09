from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import engine, Base, get_db
from models import CategoryModel, ProductModel, OrderModel, OrderItemModel
from schemas.product import ProductCreate, ProductUpdate, ProductResponse
from schemas.order import OrderCreate, OrderResponse
from schemas.response import StandardResponse
import uuid

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Ecommerce Management System")

@app.get("/products/", response_model=StandardResponse)
def get_products(category_id: int = None, search: str = None, db: Session = Depends(get_db)):
    query = db.query(ProductModel)
    if category_id:
        query = query.filter(ProductModel.category_id == category_id)
    if search:
        query = query.filter(ProductModel.name.ilike(f"%{search}%"))
        
    products = query.all()
    return StandardResponse(
        statusCode=200, 
        message="Truy vấn danh sách sản phẩm thành công", 
        data=products
    )

@app.post("/products/", response_model=StandardResponse)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    cat_exists = db.query(CategoryModel).filter(CategoryModel.id == product.category_id).first()
    if not cat_exists:
        return StandardResponse(statusCode=404, error="Not Found", message="Category không tồn tại")
        
    code_exists = db.query(ProductModel).filter(ProductModel.product_code == product.product_code).first()
    if code_exists:
        return StandardResponse(statusCode=400, error="Bad Request", message="Mã sản phẩm đã tồn tại")
        
    new_product = ProductModel(**product.dict())
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    
    return StandardResponse(statusCode=201, message="Tạo sản phẩm thành công", data=new_product)

@app.put("/products/{id}", response_model=StandardResponse)
def update_product(id: int, product: ProductUpdate, db: Session = Depends(get_db)):
    db_product = db.query(ProductModel).filter(ProductModel.id == id).first()
    if not db_product:
        return StandardResponse(statusCode=404, error="Not Found", message="Sản phẩm không tồn tại")
        
    if product.price is not None:
        db_product.price = product.price
    if product.stock_quantity is not None:
        db_product.stock_quantity = product.stock_quantity
        
    db.commit()
    db.refresh(db_product)
    
    return StandardResponse(statusCode=200, message="Cập nhật sản phẩm thành công", data=db_product)

@app.post("/orders/", response_model=StandardResponse)
def create_order(order_data: OrderCreate, db: Session = Depends(get_db)):
    try:
        new_order = OrderModel(
            order_code=f"ORD-{str(uuid.uuid4())[:8].upper()}",
            customer_name=order_data.customer_name,
            status="PENDING",
            total_amount=0.0
        )
        db.add(new_order)
        db.flush()
        total = 0.0
        for item in order_data.items:
            product = db.query(ProductModel).filter(ProductModel.id == item.product_id).with_for_update().first()
            
            if not product:
                raise ValueError(f"Sản phẩm ID {item.product_id} không tồn tại")
                
            if product.stock_quantity < item.quantity:
                raise ValueError(f"Sản phẩm {product.name} không đủ số lượng tồn kho")
                
            product.stock_quantity -= item.quantity
            total += product.price * item.quantity
            
            # Ghi OrderItem
            new_item = OrderItemModel(
                order_id=new_order.id,
                product_id=product.id,
                quantity=item.quantity,
                unit_price=product.price
            )
            db.add(new_item)
            
        new_order.total_amount = total
        db.commit()
        db.refresh(new_order)
        
        return StandardResponse(statusCode=201, message="Tạo đơn hàng thành công", data=new_order)
        
    except ValueError as e:
        db.rollback()
        return StandardResponse(statusCode=400, error="Bad Request", message=str(e))
    except Exception as e:
        db.rollback()
        return StandardResponse(statusCode=500, error="Internal Error", message="Lỗi hệ thống")

@app.get("/orders/{id}", response_model=StandardResponse)
def get_order(id: int, db: Session = Depends(get_db)):
    order = db.query(OrderModel).filter(OrderModel.id == id).first()
    if not order:
        return StandardResponse(statusCode=404, error="Not Found", message="Đơn hàng không tồn tại")
        
    items = []
    for item in order.items:
        items.append({
            "id": item.id,
            "product_id": item.product_id,
            "product_name": item.product.name,
            "quantity": item.quantity,
            "unit_price": item.unit_price
        })
        
    data_response = {
        "id": order.id,
        "order_code": order.order_code,
        "customer_name": order.customer_name,
        "total_amount": order.total_amount,
        "status": order.status,
        "items": items
    }
    
    return StandardResponse(statusCode=200, message="Lấy chi tiết đơn hàng thành công", data=data_response)

@app.delete("/categories/{id}", response_model=StandardResponse)
def delete_category(id: int, db: Session = Depends(get_db)):
    category = db.query(CategoryModel).filter(CategoryModel.id == id).first()
    if not category:
        return StandardResponse(statusCode=404, error="Not Found", message="Danh mục không tồn tại")
        
    has_products = db.query(ProductModel).filter(ProductModel.category_id == id).first()
    if has_products:
        return StandardResponse(statusCode=400, error="Bad Request", message="Không thể xóa danh mục đang chứa sản phẩm")
        
    db.delete(category)
    db.commit()
    return StandardResponse(statusCode=200, message="Xóa danh mục thành công", data=None)