
CREATE DATABASE Day17Tasks;
GO
USE Day17Tasks;
GO

CREATE TABLE BankAccounts(
    account_id INT PRIMARY KEY,
    account_holder VARCHAR(100) NOT NULL,
    balance DECIMAL(12,2) NOT NULL CHECK(balance>=0)
);
GO

CREATE TABLE TransferHistory(
    transfer_id INT IDENTITY(1,1) PRIMARY KEY,
    from_account INT NOT NULL,
    to_account INT NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    transfer_status VARCHAR(30) NOT NULL,
    transfer_date DATETIME2 DEFAULT SYSDATETIME()
);
GO

INSERT INTO BankAccounts VALUES
(101,'Arun',10000),
(102,'Priya',8000),
(103,'Kumar',12000);
GO

CREATE OR ALTER PROCEDURE dbo.usp_BankTransfer
    @from_account INT,
    @to_account INT,
    @amount DECIMAL(12,2),
    @status VARCHAR(30) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    SET @status='FAILED';

    BEGIN TRY
        BEGIN TRANSACTION;

        IF @amount<=0
            THROW 50001,'Transfer amount must be positive.',1;

        IF @from_account=@to_account
            THROW 50002,'Source and destination must differ.',1;

        UPDATE BankAccounts WITH (UPDLOCK,ROWLOCK)
        SET balance=balance-@amount
        WHERE account_id=@from_account
          AND balance>=@amount;

        IF @@ROWCOUNT=0
            THROW 50003,'Insufficient balance or source account not found.',1;

        UPDATE BankAccounts
        SET balance=balance+@amount
        WHERE account_id=@to_account;

        IF @@ROWCOUNT=0
            THROW 50004,'Destination account not found.',1;

        INSERT INTO TransferHistory(
            from_account,to_account,amount,transfer_status
        )
        VALUES(
            @from_account,@to_account,@amount,'SUCCESS'
        );

        COMMIT TRANSACTION;
        SET @status='SUCCESS';
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT>0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
