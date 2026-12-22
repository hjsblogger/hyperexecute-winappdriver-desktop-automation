# Customer Management System. WinAppDriver POC

A small C#/.NET 8 Windows Forms desktop application backed by MySQL.

## Included
- Login screen
- Add, list and search customers
- Create and list transactions
- MySQL schema and demo records
- Named controls for UI automation

## Requirements
- Windows 10/11
- .NET 8 SDK
- MySQL Server 8.x
- Visual Studio 2022 (optional; CLI works too)

## Database setup
1. Open MySQL Workbench as an administrator.
2. Open and execute `database/01_create_database.sql`.
3. It creates database `customer_management` and local application account `cm_app` / `cm_app_123`.

## Demo login
- Username: `admin`
- Password: `Admin@123`

## Build and run
Open PowerShell in `CustomerManagementApp` and run:
```powershell
dotnet restore
dotnet build
dotnet run
```
Or open the `.csproj` in Visual Studio 2022 and run it.

## App workflow
1. Log in.
2. In Customers, add a customer and note the CustomerID shown in the grid.
3. Open Transactions, enter that CustomerID, choose a transaction type and amount, then create the transaction.
4. Refresh the grids to verify the records.

## Run the UI test locally
The test in `automation/test_customer_management.py` logs in, adds a customer, searches for it and checks that it appears in the grid.

You also need:
- Python 3.12
- [WinAppDriver](https://github.com/microsoft/WinAppDriver/releases), with Windows Developer Mode turned on
- MySQL Server 8.x running as a Windows service on port 3306, with the `mysql.exe` client installed

From this folder (`CustomerManagementWinForms`), in PowerShell:
```powershell
dotnet build CustomerManagementApp/CustomerManagementApp.csproj -c Release

python -m venv automation/venv
automation/venv/Scripts/Activate.ps1
python -m pip install -r automation/requirements.txt

$env:MYSQL_ADMIN_USER = "root"
$env:MYSQL_ADMIN_PASSWORD = "<your MySQL admin password>"
pytest -v -s automation/test_customer_management.py
```

The test starts MySQL and WinAppDriver if they are not running. It uses the admin account to run the SQL script and to set the `cm_app` password. If WinAppDriver is not in its default location, set `WINAPPDRIVER_PATH` to the full path of `WinAppDriver.exe`.

Do not use the mouse or keyboard while the test runs. Each run adds another demo customer to the local database.

## Run on HyperExecute
1. Download the HyperExecute CLI into this folder: [Windows](https://downloads.lambdatest.com/hyperexecute/windows/hyperexecute.exe), [macOS](https://downloads.lambdatest.com/hyperexecute/darwin/hyperexecute) or [Linux](https://downloads.lambdatest.com/hyperexecute/linux/hyperexecute). On macOS and Linux, run `chmod +x hyperexecute`.
2. From this folder, start the job with your LambdaTest username and access key:

```bash
# macOS / Linux
./hyperexecute --user <username> --key <access_key> --config yaml/hyperexecute.yaml
```
```powershell
# Windows
.\hyperexecute.exe --user <username> --key <access_key> --config yaml/hyperexecute.yaml
```

The job installs the Python packages, builds the app, prepares MySQL and runs the test on a Windows VM. The pytest log is uploaded as the `Pytest-Logs` artefact. Do not commit your access key.

> **Warning: do not run `scripts/reset-mysql-root.ps1` on your own machine.**
> It stops MySQL and sets the `root@localhost` password to empty. It is only for the temporary HyperExecute VM, where `yaml/hyperexecute.yaml` runs it automatically. It is not needed for a local run.

## Automation locator candidates
Login: `txtUsername`, `txtPassword`, `btnLogin`
Customers: `tabMain`, `txtCustomerName`, `txtEmail`, `txtPhone`, `btnAddCustomer`, `txtSearchCustomer`, `btnSearchCustomer`, `gridCustomers`
Transactions: `numTransactionCustomerId`, `cmbTransactionType`, `numAmount`, `btnCreateTransaction`, `gridTransactions`

Inspect the running app with Accessibility Insights or Inspect.exe and confirm the actual UI Automation properties before writing locators. WinAppDriver may expose WinForms control identifiers differently depending on runtime/framework.

## MySQL connection
Update the connection string in `CustomerManagementApp/Db.cs` if MySQL is not on localhost. Keep credentials local and do not commit real passwords.

## POC limitations
This is intentionally not production software. It has no customer edit/delete UI, robust validation, audit logging, or production-grade authentication. SHA-256 is used only to keep the demo self-contained. Use a proper salted password-hashing approach for a real application. The transaction form requires a valid existing CustomerID.
