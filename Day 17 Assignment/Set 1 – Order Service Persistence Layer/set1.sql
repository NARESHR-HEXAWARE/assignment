
CREATE DATABASE OrderServiceDB;
GO
USE OrderServiceDB;
GO

CREATE TABLE Products(
    product_id INT PRIMARY KEY,
    product_name VARCHAR(100) NOT NULL,
    stock INT NOT NULL CHECK(stock>=0),
    price DECIMAL(10,2) NOT NULL
);
GO

CREATE TABLE Orders(
    order_id INT IDENTITY(1,1) PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL CHECK(quantity>0),
    total_amount DECIMAL(12,2) NOT NULL,
    order_status VARCHAR(30) NOT NULL DEFAULT 'PLACED',
    order_date DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    FOREIGN KEY(product_id) REFERENCES Products(product_id)
);
GO

INSERT INTO Products VALUES
(101,'Laptop',50,50000),
(102,'Mouse',100,500),
(103,'Keyboard',80,1500);
GO

CREATE OR ALTER PROCEDURE dbo.usp_PlaceOrder
    @customer_name VARCHAR(100),
    @product_id INT,
    @quantity INT
AS
BEGIN
    SET NOCOUNT ON;

    IF @quantity<=0
        THROW 50001,'Quantity must be greater than zero.',1;

    DECLARE @price DECIMAL(10,2);

    SELECT @price=price
    FROM Products
    WHERE product_id=@product_id;

    IF @price IS NULL
        THROW 50002,'Product not found.',1;

    UPDATE Products
    SET stock=stock-@quantity
    WHERE product_id=@product_id
      AND stock>=@quantity;

    IF @@ROWCOUNT=0
        THROW 50003,'Insufficient stock.',1;

    INSERT INTO Orders(
        customer_name,product_id,quantity,total_amount,order_status
    )
    VALUES(
        @customer_name,@product_id,@quantity,
        @price*@quantity,'PLACED'
    );

    SELECT CAST(SCOPE_IDENTITY() AS INT) AS order_id;
END;
GO

CREATE OR ALTER VIEW dbo.vw_order_summary
AS
SELECT
    o.order_id,
    o.customer_name,
    p.product_name,
    o.quantity,
    o.total_amount,
    o.order_status,
    o.order_date
FROM Orders o
JOIN Products p ON o.product_id=p.product_id;
GO
