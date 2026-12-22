# Customer Management System: WinAppDriver POC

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

## Two versions of the UI test

| | C# | Python |
|---|---|---|
| Framework | NUnit | pytest |
| Folder | `automation-c-sharp-nunit/` | `automation-python/` |
| HyperExecute config | `yaml/hyperexecute-nunit.yaml` | `yaml/hyperexecute.yaml` |

Both versions test the same app, use the same database script and follow the same steps.

## Run the C# NUnit test locally
The test in `automation-c-sharp-nunit/CustomerTests.cs` logs in, adds a customer, searches for it and checks that it appears in the grid.

You also need:
- [WinAppDriver](https://github.com/microsoft/WinAppDriver/releases), with Windows Developer Mode turned on
- MySQL Server 8.x running on port 3306

From this folder (`CustomerManagementWinForms`), in PowerShell:
```powershell
dotnet build CustomerManagementApp/CustomerManagementApp.csproj -c Release

$env:MYSQL_ADMIN_USER = "root"
$env:MYSQL_ADMIN_PASSWORD = "<your MySQL admin password>"
dotnet test automation-c-sharp-nunit/CustomerManagementTests.csproj -c Release
```

The test starts WinAppDriver if it is not running, but MySQL must already be running. It uses the admin account to run the SQL script and to set the `cm_app` password. If WinAppDriver is not in its default location, set `WINAPPDRIVER_PATH` to the full path of `WinAppDriver.exe`.

Do not use the mouse or keyboard while the test runs. Each run adds another demo customer to the local database.

Keep `Appium.WebDriver` on version 4. WinAppDriver does not support the W3C protocol that later versions use.

To add a test, start its method name with `Should_`. The HyperExecute job uses that prefix to find the tests.

## Run the Python test locally
The test in `automation-python/test_customer_management.py` logs in, adds a customer, searches for it and checks that it appears in the grid.

You also need:
- Python 3.12
- [WinAppDriver](https://github.com/microsoft/WinAppDriver/releases), with Windows Developer Mode turned on
- MySQL Server 8.x running as a Windows service on port 3306, with the `mysql.exe` client installed

From this folder (`CustomerManagementWinForms`), in PowerShell:
```powershell
dotnet build CustomerManagementApp/CustomerManagementApp.csproj -c Release

python -m venv automation-python/venv
automation-python/venv/Scripts/Activate.ps1
python -m pip install -r automation-python/requirements.txt

$env:MYSQL_ADMIN_USER = "root"
$env:MYSQL_ADMIN_PASSWORD = "<your MySQL admin password>"
pytest -v -s automation-python/test_customer_management.py
```

The test starts MySQL and WinAppDriver if they are not running. It uses the admin account to run the SQL script and to set the `cm_app` password. If WinAppDriver is not in its default location, set `WINAPPDRIVER_PATH` to the full path of `WinAppDriver.exe`.

Do not use the mouse or keyboard while the test runs. Each run adds another demo customer to the local database.

## Run on HyperExecute
1. Download the HyperExecute CLI into this folder: [Windows](https://downloads.lambdatest.com/hyperexecute/windows/hyperexecute.exe), [macOS](https://downloads.lambdatest.com/hyperexecute/darwin/hyperexecute) or [Linux](https://downloads.lambdatest.com/hyperexecute/linux/hyperexecute). On macOS and Linux, run `chmod +x hyperexecute`.
2. From this folder, start the job with your LambdaTest username and access key. These commands run the C# NUnit test. For the Python test, use `yaml/hyperexecute.yaml` instead.

```bash
# macOS / Linux
./hyperexecute --user <username> --key <access_key> --config yaml/hyperexecute-nunit.yaml
```
```powershell
# Windows
.\hyperexecute.exe --user <username> --key <access_key> --config yaml/hyperexecute-nunit.yaml
```

The job builds the app, prepares MySQL and runs the test on a Windows VM. The screenshots are uploaded as the `Screenshots` artefact. The test results are uploaded as `Test-Results` for NUnit, and the log as `Pytest-Logs` for Python. A screen recording of the test is available on the HyperExecute job page. Do not commit your access key.

> **Warning: do not run `scripts/reset-mysql-root.ps1` on your own machine.**
> It stops MySQL and sets the `root@localhost` password to empty. It is only for the temporary HyperExecute VM, where both HyperExecute jobs run it automatically. It is not needed for a local run.

## Test screenshots
Taken by the Python test during a passing HyperExecute run on a Windows VM. The NUnit test saves the same four.

**1. Log in**

![Login window with the demo username and password entered](docs/images/01-login.png)

**2. Main window opens**

![Customers tab showing the two demo customers](docs/images/02-main-window.png)

**3. Add a customer**

![Customer grid with Maya Fernandes added](docs/images/03-customer-added.png)

**4. Search for the customer**

![Search results showing only Maya Fernandes](docs/images/04-search-result.png)

Each run saves its own screenshots to `automation-python/screenshots/` or `automation-c-sharp-nunit/screenshots/`, which Git ignores.

## Inspect UI elements with Inspect.exe
WinAppDriver finds controls through their Windows UI Automation properties, such as `AutomationId` and `Name`. `Inspect.exe` shows these properties for any control on screen, so you can choose a locator before writing test code.

You only need it to write or fix locators, not to run the test.

### Install the Windows SDK
`Inspect.exe` comes with the Windows SDK and has no separate download.

1. Download the installer from the [Windows SDK downloads page](https://learn.microsoft.com/en-us/windows/apps/windows-sdk/downloads).
2. Run it and keep the default features selected.
3. Find `inspect.exe` in PowerShell:

```powershell
Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\inspect.exe"
```

The usual location is `C:\Program Files (x86)\Windows Kits\10\bin\<version>\x64\inspect.exe`. On an ARM PC, look in `arm64` instead of `x64`.

### Inspect a control
1. Start the app (see [Build and run](#build-and-run)) and log in.
2. Open `inspect.exe`. It does not normally need administrator rights, but if the app runs as administrator, run Inspect as administrator too.
3. In the **Options** menu, select **UI Automation Mode**, **Watch Cursor** and **Show Highlight Rectangle**.
4. Hover over a control, such as the **Add Customer** button. A rectangle marks the selected control.
5. Read its properties in the data view. The tree view shows its parent and child controls.

This example from Microsoft shows Inspect with the **Edit** menu in Notepad selected. The tree view is on the left and the data view is on the right. Your version may look slightly different.

![Inspect window with the title bar, menu bar, toolbar, tree view and data view labelled](docs/images/inspect-microsoft.png)

*Image: "[Inspect](https://learn.microsoft.com/en-us/windows/win32/winauto/inspect-objects)" by Microsoft, from the [Win32 documentation](https://github.com/MicrosoftDocs/win32), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Unmodified.*

### Turn the properties into a locator
For the **Add Customer** button, look for these values:

| Property in Inspect | Value | Locator |
|---|---|---|
| `AutomationId` | `btnAddCustomer` | `//*[@AutomationId='btnAddCustomer']` |
| `Name` | `Add Customer` | `//*[@Name='Add Customer']` |

Use `AutomationId` when there is one. In this app it comes from the control's `Name` in the C# code, so it stays the same when the visible text changes. Check that the value is unique in the window.

The C# test finds its controls by `AutomationId`:
```csharp
session.FindElementByAccessibilityId("btnAddCustomer")
```

The Python test uses the XPath locator:
```python
driver.find_element(By.XPATH, "//*[@AutomationId='btnAddCustomer']")
```

Both tests have a helper that waits until the control is ready: `Find` in `CustomerTests.cs` and `find_control` in `test_customer_management.py`. If the Python helper cannot find a control, it prints the current UI tree to help you compare.

Microsoft now describes Inspect as a legacy tool and recommends [Accessibility Insights for Windows](https://accessibilityinsights.io/docs/windows/overview/), whose Live Inspect feature shows the same kind of information. See also the [Inspect documentation](https://learn.microsoft.com/en-us/windows/win32/winauto/inspect-objects).

### AutomationId values in this app
- **Login:** `txtUsername`, `txtPassword`, `btnLogin`
- **Customers:** `tabMain`, `txtCustomerName`, `txtEmail`, `txtPhone`, `btnAddCustomer`, `txtSearchCustomer`, `btnSearchCustomer`, `gridCustomers`
- **Transactions:** `numTransactionCustomerId`, `cmbTransactionType`, `numAmount`, `btnCreateTransaction`, `gridTransactions`

The tests use the Login and Customers values, except `tabMain`. Check the others with Inspect before using them.

## MySQL connection
Update the connection string in `CustomerManagementApp/Db.cs` if MySQL is not on localhost. Keep credentials local and do not commit real passwords.

## POC limitations
This is intentionally not production software. It has no customer edit/delete UI, robust validation, audit logging, or production-grade authentication. SHA-256 is used only to keep the demo self-contained. Use a proper salted password-hashing approach for a real application. The transaction form requires a valid existing CustomerID.
