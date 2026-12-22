# Windows Desktop App Automation with WinAppDriver

![Windows Desktop App Automation with WinAppDriver](CustomerManagementWinForms/docs/images/banner.png)

A proof of concept that tests a Windows desktop app through its user interface. The test is written twice, in C# with NUnit and in Python with pytest, and both use WinAppDriver. You can run it on your own Windows PC or on a Windows VM in HyperExecute.

The sample app is a small .NET 8 Windows Forms customer management system backed by MySQL.

## What the test does
1. Logs in to the app
2. Adds a customer
3. Searches for that customer
4. Checks that the customer appears in the results

It saves a screenshot at each main step. On HyperExecute, the job also builds the app, prepares MySQL and records the screen.

![Search results in the sample app during a HyperExecute run](CustomerManagementWinForms/docs/images/04-search-result.png)

## Quick start on HyperExecute
You need a LambdaTest account with HyperExecute access. You do not need a Windows PC.

1. Clone the repo and open the project folder:

```bash
git clone https://github.com/hjsblogger/hyperexecute-winappdriver-desktop-automation.git
cd hyperexecute-winappdriver-desktop-automation/CustomerManagementWinForms
```

2. Download the HyperExecute CLI into that folder. This example is for macOS; see the [full guide](CustomerManagementWinForms/README.md#run-on-hyperexecute) for Windows and Linux:

```bash
curl -LO https://downloads.lambdatest.com/hyperexecute/darwin/hyperexecute
chmod +x hyperexecute
```

3. Start the job with your username and access key:

```bash
# C# with NUnit
./hyperexecute --user <username> --key <access_key> --config yaml/hyperexecute-nunit.yaml

# Python with pytest
./hyperexecute --user <username> --key <access_key> --config yaml/hyperexecute.yaml
```

The CLI prints a link to the job, where you can see the logs, screenshots and recording.

## Guides
- [Run the C# NUnit test on your own Windows PC](CustomerManagementWinForms/README.md#run-the-c-nunit-test-locally)
- [Run the Python test on your own Windows PC](CustomerManagementWinForms/README.md#run-the-python-test-locally)
- [Run the test on HyperExecute](CustomerManagementWinForms/README.md#run-on-hyperexecute)
- [Find UI elements with Inspect.exe](CustomerManagementWinForms/README.md#inspect-ui-elements-with-inspectexe)
- [See all the test screenshots](CustomerManagementWinForms/README.md#test-screenshots)

## Built with

| Part | Technology |
|---|---|
| Sample app | C#, .NET 8, Windows Forms |
| Database | MySQL 8 |
| C# UI test | .NET 8, NUnit 4, Appium.WebDriver 4, WinAppDriver |
| Python UI test | Python 3.12, pytest, Selenium 3.141.0, WinAppDriver |
| Cloud run | HyperExecute on a Windows VM |

## Project structure

| Path in `CustomerManagementWinForms/` | Contents |
|---|---|
| `CustomerManagementApp/` | The Windows Forms app |
| `automation-c-sharp-nunit/` | The C# NUnit UI test |
| `automation-python/` | The Python pytest UI test |
| `database/` | MySQL schema and demo data |
| `scripts/` | MySQL reset script for the HyperExecute VM only |
| `yaml/` | HyperExecute configuration for each test |
| `docs/images/` | Images used in the README files |

## Before you use it
- **Do not run `scripts/reset-mysql-root.ps1` on your own machine.** It sets the MySQL root password to empty and is only for the temporary HyperExecute VM.
- This is a demo, not production software. The passwords in the code are for the demo only.

## Licence
This project is available under the [MIT License](LICENSE).

The Inspect.exe screenshot (`inspect-microsoft.png`) is by Microsoft and is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
