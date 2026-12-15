import mysql.connector
from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel, Field
import logging
import time


class Book(BaseModel):
    title: str=Field(min_length=1)
    author: str=Field(min_length=1)
    price: float=Field(ge=0)
    stock: int=Field(ge=0)
    category: str=Field(min_length=1)


def get_connection(use_db = True):
    if use_db:
        return mysql.connector.connect(
            host="localhost",
            user="root", 
            port="3306",
            password="kodkod", 
            database="kodkod_library_db",
            use_pure=True
        )
    return mysql.connector.connect(
            host="localhost",
            user="root", 
            port="3306",
            password="kodkod", 
            use_pure=True
        )
    
    
def init_db():
    conn = get_connection(use_db=False)
    cursor = conn.cursor()
    try:
        cursor.execute("CREATE DATABASE IF NOT EXISTS kodkod_library_db")
        conn.commit()
    finally:
        conn.close()
        cursor.close()
    conn= get_connection(use_db=True)
    cursor= conn.cursor()
    try:
        cursor.execute("""CREATE TABLE IF NOT EXISTS books(
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(100) NOT NULL,
            author VARCHAR(50) NOT NULL,
            price INT NOT NULL,
            stock INT NOT NULL,
            category VARCHAR(50) NOT NULL
            )"""
        )
        conn.commit()
    finally:
        conn.close()
        cursor.close()


def insert_books():
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id, title, author, price, stock, category FROM books")
        books = cursor.fetchall()
        if books is None:
            cursor.execute("""INSERT INTO books (title, author, price, stock, category) VALUES
                        ('HARRY POTTER', 'DAN', 100, 10, 'programming'),
                        ('THE SECRET', 'AVI', 50, 10, 'fiction'),
                        ('THE CHAMBER', 'SHIR', 30, 10, 'programming'),
                        ('GADI HAGEVER', 'YAM', 115, 10, 'fiction'),
                        ('POTATO', 'NOA', 100, 3, 'programming')
                        """
                        )
            conn.commit()
    finally:
        conn.close()
        cursor.close()


init_db()
insert_books()


logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


app = FastAPI()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    ms = round((time.time() - start) * 1000, 1)
    logging.info(request.method + " " + request.url.path + " -> "
                 + str(response.status_code) + " (" + str(ms) + " ms)")
    return response
            

@app.post("/books")
def create_book(book:Book):
    conn = get_connection(use_db=True)
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "INSERT INTO books (title, author, price, stock, category) VALUES (%s, %s, %s, %s, %s)",
            (book.title, book.author, book.price, book.stock, book.category))
        conn.commit()
        new_id = cursor.lastrowid
        cursor.execute("SELECT id, title, author, price, stock, category FROM books WHERE id = %s", (new_id, ),)
        return {"success": "true", "data":cursor.fetchone()}
    finally:
        conn.close()
        cursor.close()
    

@app.get("/stats/inventory-value")
def sum_inventory_value():
    conn = get_connection(use_db=True)
    cursor = conn.cursor(dictionary=True)    
    try:
        cursor.execute("SELECT id, title, author, price, stock, category FROM books")
        books = cursor.fetchall()
        books_count = 0
        inventory_value = 0
        for book in books:
            price = book["price"]
            stock = book["stock"]
            inventory_value += price * stock
            books_count += 1
            return {"success": "true", "data": {"books count": books_count, "inventory_value": inventory_value}}
    finally:
        conn.close()
        cursor.close()


@app.put("/books/{book_id}")
def update_book(book:Book, book_id):
    conn = get_connection(use_db=True)
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM books WHERE id=%s", (book_id, ),)
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail={"success": "false",  "message":"Book not found"})
        cursor.execute(
            "UPDATE books SET title = %s, author = %s, price = %s, stock = %s, category = %s WHERE id = %s",
            (book.title, book.author, book.price, book.stock, book.category, book_id))
        conn.commit()
        cursor.execute("SELECT id, title, author, price, stock, category FROM books WHERE id = %s", (book_id, ), )
        return {"success": "true", "data": cursor.fetchone()}
    finally:
        conn.close()
        cursor.close()
   

@app.delete("/books/{book_id}")
def delete_book(book_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT id FROM books WHERE id=%s", (book_id, ),)
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail={"success": "false",  "message":"Book not found"})
        cursor.execute("DELETE FROM books WHERE id = %s", (book_id,))
        conn.commit()
        return {"success": "true", "data": {"delelted_id": book_id}}
    finally:
        conn.close()
        cursor.close()

        
@app.get("/books")
def get_books_by_category(category: str | None=None):
    conn = get_connection(use_db=True)
    cursor = conn.cursor(dictionary=True)
    try:
        if category == None:
            cursor.execute("SELECT id, title, author, price, stock, category FROM books")
        else:
            cursor.execute("SELECT id, title, author, price, stock, category FROM books WHERE category = %s", (category, ), )
        books = cursor.fetchall()
        return {"success": "true", "data": books}
    finally:
        conn.close()
        cursor.close()
           
        
@app.get("/boobs/{book_id}")
def get_book_by_id(book_id: int):
    conn = get_connection(use_db=True)
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, title, author, price, stock, category FROM books WHERE id = %s", (book_id, ), )
        book = cursor.fetchone()
        if book is None:
            raise HTTPException(status_code=404, detail={"success": "false", "message": "Book not found"}) 
        return {"success": "true", "data": book}
    finally:
        conn.close()
        cursor.close()
        
               
@app.get("/books/{book_id}/sale_price")
def after_discount(book_id: int,  discount_percent:int):
    conn = get_connection(use_db=True)
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, title, author, price, stock, category FROM books WHERE id = %s", (book_id, ), )
        book = cursor.fetchone()
        if book is None:
            raise HTTPException(status_code=404, detail= "Book not found")
        if not isinstance(discount_percent, int) or int(discount_percent) > 100 or int(discount_percent) < 0:
            raise HTTPException(status_code=400, detail= "discount_percent must be between 0 and 100")
        price = int(book["price"])
        sale_price = round(price * (100 - discount_percent) / 100, 2)
        return {"success": "true", "data":{"book id": book_id, "original_price": price, "discount_percent": discount_percent, "sale price": sale_price}}
    finally:
        conn.close()
        cursor.close()