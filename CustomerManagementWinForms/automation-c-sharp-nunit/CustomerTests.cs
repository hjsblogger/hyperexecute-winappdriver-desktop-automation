using CustomerManagementTests.Support;
using OpenQA.Selenium;
using OpenQA.Selenium.Appium;
using OpenQA.Selenium.Appium.Windows;
using OpenQA.Selenium.Support.UI;

namespace CustomerManagementTests;

[TestFixture]
public class CustomerTests
{
    private const string CustomerName = "Maya Fernandes";
    private const string CustomerEmail = "maya.fernandes@example.com";
    private const string CustomerPhone = "9876543210";

    private WinAppDriverServer? server;
    private WindowsDriver<WindowsElement>? session;

    private WindowsDriver<WindowsElement> Session =>
        session ?? throw new InvalidOperationException("The app session has not started.");

    [SetUp]
    public void StartApp()
    {
        Assert.That(ProjectPaths.App, Does.Exist, "Build CustomerManagementApp in Release first.");

        Database.Initialise();
        server = WinAppDriverServer.Start();

        var options = new AppiumOptions();
        options.AddAdditionalCapability("platformName", "Windows");
        options.AddAdditionalCapability("deviceName", "WindowsPC");
        options.AddAdditionalCapability("app", ProjectPaths.App);
        session = new WindowsDriver<WindowsElement>(WinAppDriverServer.Url, options, TimeSpan.FromSeconds(60));
    }

    [TearDown]
    public void StopApp()
    {
        try
        {
            if (TestContext.CurrentContext.Result.Outcome.Status == NUnit.Framework.Interfaces.TestStatus.Failed)
                SaveScreenshot("failure");
            session?.Quit();
        }
        finally
        {
            session = null;
            server?.Dispose();
            server = null;
        }
    }

    // HyperExecute discovers tests by the "Should_" prefix (see yaml/hyperexecute-nunit.yaml).
    [Test]
    public void Should_AddAndFindCustomer()
    {
        // Log in
        Type("txtUsername", "admin");
        Type("txtPassword", "Admin@123");
        SaveScreenshot("01-login");
        Find("btnLogin").Click();

        SwitchToMainWindow();
        SaveScreenshot("02-main-window");

        // Add a customer
        Type("txtCustomerName", CustomerName);
        Type("txtEmail", CustomerEmail);
        Type("txtPhone", CustomerPhone);
        Find("btnAddCustomer").Click();
        WaitForStatus("Customer added successfully.");
        SaveScreenshot("03-customer-added");

        // Search for the customer
        Type("txtSearchCustomer", CustomerName);
        Find("btnSearchCustomer").Click();
        WaitForStatus("customer record(s) displayed.");
        SaveScreenshot("04-search-result");

        Assert.That(GridValues(), Has.Some.Contains(CustomerName),
            $"'{CustomerName}' was not found in the search results.");
    }

    private WindowsElement Find(string automationId) =>
        Wait($"control '{automationId}'").Until(_ =>
        {
            var element = Session.FindElementByAccessibilityId(automationId);
            return element.Displayed && element.Enabled ? element : null;
        })!;

    private void Type(string automationId, string text)
    {
        var element = Find(automationId);
        element.Click();
        element.Clear();
        element.SendKeys(text);
    }

    /// <summary>The main window replaces the login window, so the session must switch to it.</summary>
    private void SwitchToMainWindow() =>
        Wait("the main window").Until(_ =>
        {
            foreach (var handle in Session.WindowHandles)
            {
                Session.SwitchTo().Window(handle);
                if (Session.Title.Length > 0 && !Session.Title.Contains("Login"))
                    return true;
            }
            return false;
        });

    private void WaitForStatus(string text) =>
        Wait($"status '{text}'").Until(_ => Find("lblStatus").Text.Contains(text));

    private List<string> GridValues() =>
        Find("gridCustomers").FindElementsByXPath(".//*")
            .SelectMany(cell => new[] { cell.Text, cell.GetAttribute("Value.Value") })
            .Where(value => !string.IsNullOrEmpty(value))
            .ToList();

    private DefaultWait<WindowsDriver<WindowsElement>> Wait(string description)
    {
        var wait = new DefaultWait<WindowsDriver<WindowsElement>>(Session)
        {
            Timeout = TimeSpan.FromSeconds(20),
            PollingInterval = TimeSpan.FromMilliseconds(500),
            Message = $"Waiting for {description}"
        };
        wait.IgnoreExceptionTypes(typeof(WebDriverException));
        return wait;
    }

    /// <summary>A failed screenshot must not fail the test.</summary>
    private void SaveScreenshot(string name)
    {
        try
        {
            Directory.CreateDirectory(ProjectPaths.Screenshots);
            var path = Path.Combine(ProjectPaths.Screenshots, $"{name}.png");
            File.WriteAllBytes(path, Session.GetScreenshot().AsByteArray);
            TestContext.AddTestAttachment(path);
        }
        catch (Exception error)
        {
            TestContext.Progress.WriteLine($"[Screenshot] {name} failed: {error.Message}");
        }
    }
}
