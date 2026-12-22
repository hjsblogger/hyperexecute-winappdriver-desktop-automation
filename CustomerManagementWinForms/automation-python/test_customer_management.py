import os
import re
import time
import socket
import shutil
import subprocess
import urllib.request
from pathlib import Path

import pytest

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

WINAPPDRIVER_URL = "http://127.0.0.1:4723"

MYSQL_HOST = "127.0.0.1"
MYSQL_PORT = 3306

# MySQL administrator credentials.
# Configure these as HyperExecute environment variables.
MYSQL_ADMIN_USER = os.environ.get("MYSQL_ADMIN_USER", "root")
MYSQL_ADMIN_PASSWORD = os.environ.get("MYSQL_ADMIN_PASSWORD", "")

# Application database credentials.
MYSQL_APP_USER = "cm_app"
MYSQL_APP_PASSWORD = "cm_app_123"
MYSQL_DATABASE = "customer_management"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

APP_PATH = (
    PROJECT_ROOT
    / "CustomerManagementApp"
    / "bin"
    / "Release"
    / "net8.0-windows"
    / "CustomerManagementApp.exe"
)

SQL_SCRIPT_PATH = (
    PROJECT_ROOT
    / "database"
    / "01_create_database.sql"
)

# Screenshots taken during the test, uploaded as a HyperExecute artefact.
SCREENSHOT_DIR = PROJECT_ROOT / "automation-python" / "screenshots"

DEFAULT_WINAPPDRIVER_PATH = (
    r"C:\Program Files (x86)\Windows Application Driver"
    r"\WinAppDriver.exe"
)

WINAPPDRIVER_PATH = os.environ.get(
    "WINAPPDRIVER_PATH",
    DEFAULT_WINAPPDRIVER_PATH
)


# --------------------------------------------------
# MYSQL DATABASE SERVICE
# --------------------------------------------------

def is_mysql_running():

    try:
        with socket.create_connection(
            (MYSQL_HOST, MYSQL_PORT),
            timeout=3
        ):
            return True

    except OSError:
        return False


def start_mysql():

    print("\n[MySQL] Checking database availability...")

    if is_mysql_running():

        print(
            f"[MySQL] Already running on "
            f"{MYSQL_HOST}:{MYSQL_PORT}"
        )

        return

    print("[MySQL] Searching for installed MySQL services...")

    powershell_command = (
        "$services = Get-CimInstance Win32_Service | "
        "Where-Object { "
        "$_.PathName -match '(?i)mysqld(\\.exe)?' -or "
        "$_.Name -match '(?i)mysql' -or "
        "$_.DisplayName -match '(?i)mysql' "
        "}; "
        "$services | "
        "Sort-Object "
        "@{Expression={if ($_.State -eq 'Running') {0} else {1}}}, "
        "Name | "
        "ForEach-Object { $_.Name }"
    )

    result = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            powershell_command
        ],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:

        raise RuntimeError(
            "[MySQL] Could not discover MySQL services.\n"
            + result.stderr
        )

    services = [
        service.strip()
        for service in result.stdout.splitlines()
        if service.strip()
    ]

    if not services:

        raise RuntimeError(
            "[MySQL] No installed MySQL Windows service was found."
        )

    print("[MySQL] Discovered services:", services)

    for service_name in services:

        if is_mysql_running():

            print("[MySQL] Database is available.")
            return

        print(
            f"[MySQL] Starting service: {service_name}"
        )

        escaped_name = service_name.replace("'", "''")

        start_command = (
            "$ErrorActionPreference = 'Stop'; "
            f"Start-Service -Name '{escaped_name}'"
        )

        start_result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                start_command
            ],
            capture_output=True,
            text=True
        )

        if start_result.returncode != 0:

            print(
                f"[MySQL] Could not start {service_name}:"
            )
            print(start_result.stderr)

            continue

        for attempt in range(30):

            if is_mysql_running():

                print(
                    f"[MySQL] Service {service_name} is ready."
                )

                print(
                    f"[MySQL] Available at "
                    f"{MYSQL_HOST}:{MYSQL_PORT}"
                )

                return

            print(
                f"[MySQL] Waiting for database... "
                f"{attempt + 1}/30"
            )

            time.sleep(1)

    raise RuntimeError(
        "[MySQL] Unable to start MySQL or connect on "
        f"{MYSQL_HOST}:{MYSQL_PORT}."
    )


# --------------------------------------------------
# LOCATE MYSQL CLIENT
# --------------------------------------------------

def find_mysql_client():
    print("[MySQL] Locating mysql.exe...", flush=True)

    candidates = [
        Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"),
        Path(r"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe"),
        Path(r"C:\Program Files (x86)\MySQL\MySQL Server 8.0\bin\mysql.exe"),
        Path(r"C:\Program Files (x86)\MySQL\MySQL Server 8.4\bin\mysql.exe"),
    ]

    # Check known MySQL 8.x installation paths first. The client must match
    # the MySQL80 server: an older 5.7 client on PATH fails the SSL handshake
    # (ERROR 2026) and cannot use caching_sha2_password authentication.
    for candidate in candidates:
        print(f"[MySQL] Checking: {candidate}", flush=True)

        if candidate.is_file():
            print(f"[MySQL] Found: {candidate}", flush=True)
            return candidate

    # Fall back to PATH, skipping MySQL 5.x clients.
    mysql_path = shutil.which("mysql.exe")
    if mysql_path and "mysql-5." not in mysql_path.lower():
        print(f"[MySQL] Found in PATH: {mysql_path}", flush=True)
        return Path(mysql_path)
    if mysql_path:
        print(f"[MySQL] Skipping incompatible client in PATH: {mysql_path}", flush=True)

    # Derive mysql.exe location from the MySQL Windows service
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Service -Filter \"Name='MySQL80'\").PathName"
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

        service_path = result.stdout.strip().strip('"')

        if service_path:
            mysqld_path = Path(service_path.split('"')[0])
            candidate = mysqld_path.parent / "mysql.exe"

            print(f"[MySQL] Checking service-derived path: {candidate}", flush=True)

            if candidate.is_file():
                return candidate

    except Exception as exc:
        print(f"[MySQL] Service path lookup failed: {exc}", flush=True)

    raise FileNotFoundError(
        "[MySQL] mysql.exe not found. "
        "The MySQL command-line client may not be installed."
    )


# --------------------------------------------------
# EXECUTE MYSQL COMMANDS
# --------------------------------------------------

def execute_mysql(mysql_exe, sql, username, password):

    command = [
        str(mysql_exe),
        "--protocol=TCP",
        f"--host={MYSQL_HOST}",
        f"--port={MYSQL_PORT}",
        f"--user={username}",
        "--default-character-set=utf8mb4",
        "--batch",
        "--show-warnings"
    ]

    environment = os.environ.copy()

    # Avoid exposing the password in the command-line arguments.
    if password:
        environment["MYSQL_PWD"] = password
    else:
        environment.pop("MYSQL_PWD", None)

    result = subprocess.run(
        command,
        input=sql,
        capture_output=True,
        text=True,
        env=environment,
        timeout=120
    )

    if result.stdout:
        print(result.stdout)

    if result.returncode != 0:

        raise RuntimeError(
            f"[MySQL] SQL execution failed for user "
            f"'{username}'.\n"
            f"Output: {result.stdout}\n"
            f"Error: {result.stderr}"
        )

    if result.stderr:
        print(result.stderr)

    return result.stdout


# --------------------------------------------------
# INITIALISE DATABASE AND APPLICATION USER
# --------------------------------------------------

def initialise_mysql_database():

    print("\n[MySQL] Initialising customer database...")

    if not SQL_SCRIPT_PATH.exists():

        raise FileNotFoundError(
            f"MySQL SQL script not found: {SQL_SCRIPT_PATH}"
        )

    print("[MySQL] Searching for mysql.exe...", flush=True)

    mysql_exe = find_mysql_client()

    if not mysql_exe:
        raise RuntimeError(
            "[MySQL] mysql.exe not found. "
            "The MySQL command-line client may not be installed on the HyperExecute VM."
        )

    print(f"[MySQL] Found mysql.exe: {mysql_exe}", flush=True)

    print(
        "[MySQL] Using administrator account:",
        MYSQL_ADMIN_USER
    )

    # Execute the existing database creation script.
    sql_script = SQL_SCRIPT_PATH.read_text(
        encoding="utf-8-sig"
    )

    execute_mysql(
        mysql_exe,
        sql_script,
        MYSQL_ADMIN_USER,
        MYSQL_ADMIN_PASSWORD
    )

    print(
        "[MySQL] Database creation script executed."
    )

    # Ensure the application account has the expected password.
    # CREATE USER IF NOT EXISTS alone does not update an
    # existing account's password.
    account_setup_sql = """
    CREATE USER IF NOT EXISTS
        'cm_app'@'localhost'
        IDENTIFIED BY 'cm_app_123';

    ALTER USER
        'cm_app'@'localhost'
        IDENTIFIED BY 'cm_app_123';

    GRANT SELECT, INSERT, UPDATE, DELETE
        ON customer_management.*
        TO 'cm_app'@'localhost';

    FLUSH PRIVILEGES;
    """

    execute_mysql(
        mysql_exe,
        account_setup_sql,
        MYSQL_ADMIN_USER,
        MYSQL_ADMIN_PASSWORD
    )

    print(
        "[MySQL] Application user configured."
    )

    # Verify application credentials and database access.
    verification_sql = (
        "SELECT DATABASE(), CURRENT_USER(), "
        "COUNT(*) AS user_count FROM users;"
    )

    verification_result = execute_mysql(
        mysql_exe,
        "USE customer_management;\n" + verification_sql,
        MYSQL_APP_USER,
        MYSQL_APP_PASSWORD
    )

    print("[MySQL] Application database verification:")
    print(verification_result)

    print(
        "[MySQL] Database initialisation completed successfully."
    )


# --------------------------------------------------
# WINAPPDRIVER SERVICE
# --------------------------------------------------

def is_winappdriver_running():

    try:

        request = urllib.request.Request(
            WINAPPDRIVER_URL + "/status"
        )

        with urllib.request.urlopen(
            request,
            timeout=2
        ) as response:

            return response.status == 200

    except Exception:

        return False


def start_winappdriver():

    if is_winappdriver_running():

        print("[WinAppDriver] Already running.")

        return False

    executable = Path(WINAPPDRIVER_PATH)

    print(
        "[WinAppDriver] Checking executable:",
        executable
    )

    if not executable.exists():

        raise FileNotFoundError(
            f"WinAppDriver.exe not found: {executable}"
        )

    print("[WinAppDriver] Opening WinAppDriver.exe")

    # Same launch approach as Java Desktop.getDesktop().open()
    os.startfile(str(executable))

    print(
        "[WinAppDriver] Waiting for server on port 4723..."
    )

    for attempt in range(30):

        if is_winappdriver_running():

            print("[WinAppDriver] Server is ready.")

            return True

        print(
            f"[WinAppDriver] Waiting... "
            f"{attempt + 1}/30"
        )

        time.sleep(1)

    raise TimeoutError(
        "WinAppDriver did not become ready on "
        "http://127.0.0.1:4723/status"
    )


def stop_winappdriver(started_by_test):

    if not started_by_test:

        print(
            "[WinAppDriver] Service was already running. "
            "Leaving it running."
        )

        return

    print("[WinAppDriver] Stopping process...")

    result = subprocess.run(
        [
            "taskkill",
            "/F",
            "/IM",
            "WinAppDriver.exe"
        ],
        capture_output=True,
        text=True
    )

    print("[WinAppDriver] Stop command output:")
    print(result.stdout)
    print(result.stderr)

    print("[WinAppDriver] Stop command completed.")


# --------------------------------------------------
# PYTEST DRIVER FIXTURE
# --------------------------------------------------

@pytest.fixture
def driver():

    print(
        "[Application] Checking application executable..."
    )

    if not APP_PATH.exists():

        raise FileNotFoundError(
            f"Application executable not found: {APP_PATH}"
        )

    # STEP 1: Start MySQL.
    start_mysql()

    # STEP 2: Initialise database and verify credentials.
    initialise_mysql_database()

    # STEP 3: Start WinAppDriver.
    winappdriver_started = False
    app_driver = None

    try:

        winappdriver_started = start_winappdriver()

        capabilities = {
            "platformName": "Windows",
            "deviceName": "WindowsPC",
            "app": str(APP_PATH)
        }

        print(
            "[Application] Launching Windows Forms application..."
        )

        print("[Application] Application:", APP_PATH)
        print("[Application] WinAppDriver:", WINAPPDRIVER_URL)

        app_driver = webdriver.Remote(
            command_executor=WINAPPDRIVER_URL,
            desired_capabilities=capabilities
        )

        print("[Application] WebDriver session created.")

        yield app_driver

    finally:

        if app_driver is not None:

            try:

                app_driver.quit()

                print("[Application] Session closed.")

            except Exception as error:

                print(
                    "[Application] Error closing session:",
                    error
                )

        stop_winappdriver(winappdriver_started)


# --------------------------------------------------
# HELPER: FIND CONTROL USING AUTOMATION ID
# --------------------------------------------------

def find_control(
    wait,
    driver,
    automation_id,
    description
):

    print(
        f"\nWaiting for control: {description}"
    )

    print(
        f"AutomationId: {automation_id}"
    )

    try:

        element = wait.until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    f"//*[@AutomationId='{automation_id}']"
                )
            )
        )

        print(f"Found: {description}")

        return element

    except Exception:

        print(
            f"\nFAILED: Could not find {description}"
        )

        print("Current window:", driver.title)

        print("Current UI tree:")
        print(driver.page_source)

        raise


# --------------------------------------------------
# HELPER: SWITCH TO MAIN APPLICATION WINDOW
# --------------------------------------------------

def switch_to_main_window(driver):

    print(
        "\nChecking available application windows..."
    )

    for attempt in range(10):

        handles = driver.window_handles

        print(f"\nAttempt {attempt + 1}")

        print(
            "Available window handles:",
            handles
        )

        for handle in handles:

            try:

                driver.switch_to.window(handle)

                title = driver.title

                print("Window handle:", handle)
                print("Window title:", title)

                if title and "Login" not in title:

                    print(
                        "Main application window found:",
                        title
                    )

                    return True

            except Exception as error:

                print(
                    "Could not inspect window:",
                    error
                )

        time.sleep(2)

    print(
        "\nMain application window was not found."
    )

    print("Current window:", driver.title)

    print("Current UI tree:")
    print(driver.page_source)

    return False


# --------------------------------------------------
# HELPER: SAVE SCREENSHOT
# --------------------------------------------------

def save_screenshot(driver, name):

    # A failed screenshot must not fail the test.
    try:

        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

        path = SCREENSHOT_DIR / f"{name}.png"

        if driver.get_screenshot_as_file(str(path)):
            print("[Screenshot] Saved:", path)
        else:
            print("[Screenshot] Could not save:", path)

    except Exception as error:

        print(f"[Screenshot] Failed for {name}:", error)


# --------------------------------------------------
# TEST: LOGIN, ADD AND SEARCH CUSTOMER
# --------------------------------------------------

def test_login_add_and_search_customer(driver):

    wait = WebDriverWait(driver, 20)

    # --------------------------------------------------
    # STEP 1: LOGIN
    # --------------------------------------------------

    print("\n===================================")
    print("STEP 1: LOGIN")
    print("===================================")

    username = find_control(
        wait,
        driver,
        "txtUsername",
        "Username"
    )

    password = find_control(
        wait,
        driver,
        "txtPassword",
        "Password"
    )

    login_button = find_control(
        wait,
        driver,
        "btnLogin",
        "Login Button"
    )

    username.click()
    username.clear()
    username.send_keys("admin")

    password.click()
    password.clear()
    password.send_keys("Admin@123")

    print("\nLogin credentials entered")

    save_screenshot(driver, "01-login")

    login_button.click()

    print("Login button clicked")

    time.sleep(3)

    # --------------------------------------------------
    # STEP 2: SWITCH TO MAIN WINDOW
    # --------------------------------------------------

    print("\n===================================")
    print("STEP 2: MAIN APPLICATION WINDOW")
    print("===================================")

    if not switch_to_main_window(driver):

        pytest.fail(
            "Login was submitted, but the main application "
            "window could not be located."
        )

    print(
        "Successfully switched to main application."
    )

    save_screenshot(driver, "02-main-window")

    wait = WebDriverWait(driver, 20)

    # --------------------------------------------------
    # STEP 3: ADD CUSTOMER
    # --------------------------------------------------

    print("\n===================================")
    print("STEP 3: ADD CUSTOMER")
    print("===================================")

    customer_name = "Maya Fernandes"
    customer_email = "maya.fernandes@example.com"
    customer_phone = "9876543210"

    customer_name_field = find_control(
        wait,
        driver,
        "txtCustomerName",
        "Customer Name"
    )

    email_field = find_control(
        wait,
        driver,
        "txtEmail",
        "Email"
    )

    phone_field = find_control(
        wait,
        driver,
        "txtPhone",
        "Phone"
    )

    add_button = find_control(
        wait,
        driver,
        "btnAddCustomer",
        "Add Customer Button"
    )

    customer_name_field.click()
    customer_name_field.clear()
    customer_name_field.send_keys(customer_name)

    email_field.click()
    email_field.clear()
    email_field.send_keys(customer_email)

    phone_field.click()
    phone_field.clear()
    phone_field.send_keys(customer_phone)

    print("\nCustomer details entered")

    add_button.click()

    print("Add Customer button clicked")

    time.sleep(2)

    save_screenshot(driver, "03-customer-added")

    # --------------------------------------------------
    # STEP 4: SEARCH CUSTOMER
    # --------------------------------------------------

    print("\n===================================")
    print("STEP 4: SEARCH CUSTOMER")
    print("===================================")

    search_field = find_control(
        wait,
        driver,
        "txtSearchCustomer",
        "Search Customer"
    )

    search_button = find_control(
        wait,
        driver,
        "btnSearchCustomer",
        "Search Button"
    )

    search_field.click()
    search_field.clear()
    search_field.send_keys(customer_name)

    search_button.click()

    print("\nCustomer search submitted")

    time.sleep(2)

    # --------------------------------------------------
    # STEP 5: VERIFY CUSTOMER
    # --------------------------------------------------

    print("\n===================================")
    print("STEP 5: VERIFY CUSTOMER")
    print("===================================")

    customer_grid = find_control(
        wait,
        driver,
        "gridCustomers",
        "Customer Grid"
    )

    time.sleep(2)

    grid_text = (
        customer_grid.get_attribute("Name") or ""
    )

    print("\nGrid Name:", grid_text)

    grid_children = customer_grid.find_elements(
        By.XPATH,
        ".//*"
    )

    print("\nGrid child elements:")

    for element in grid_children:

        name = element.get_attribute("Name")
        value = element.get_attribute("Value")
        text = element.text

        print(
            "Name:", name,
            "| Value:", value,
            "| Text:", text
        )

        if (
            customer_name in (name or "")
            or customer_name in (value or "")
            or customer_name in (text or "")
        ):

            grid_text += " " + customer_name

    save_screenshot(driver, "04-search-result")

    assert customer_name in grid_text, (
        f"Customer '{customer_name}' "
        "was not found in search results."
    )

    print("\nTEST PASSED")

    print(
        f"Customer {customer_name} found in search results."
    )

