# hyperexecute-winappdriver-desktop-automation

Proof of concept for testing a Windows desktop app with WinAppDriver and pytest, locally or on HyperExecute.

The sample is a .NET 8 Windows Forms customer management app backed by MySQL.

| Path in `CustomerManagementWinForms/` | Contents |
|---|---|
| `CustomerManagementApp/` | The Windows Forms app |
| `automation/` | The pytest UI test |
| `database/` | MySQL schema and demo data |
| `scripts/` | MySQL reset script for the HyperExecute VM only |
| `yaml/` | HyperExecute configuration |
| `docs/images/` | Images used in the README files |

![Search results in the sample app during a HyperExecute run](CustomerManagementWinForms/docs/images/04-search-result.png)

Setup and run instructions are in [CustomerManagementWinForms/README.md](CustomerManagementWinForms/README.md).

> **Warning:** `scripts/reset-mysql-root.ps1` sets the MySQL root password to empty. Do not run it on your own machine.
