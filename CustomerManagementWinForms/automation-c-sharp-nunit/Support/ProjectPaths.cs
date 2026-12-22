namespace CustomerManagementTests.Support;

/// <summary>Finds project files from the folder the tests run in.</summary>
public static class ProjectPaths
{
    public static string Root { get; } = FindRoot();

    public static string App => Path.Combine(
        Root, "CustomerManagementApp", "bin", "Release", "net8.0-windows", "CustomerManagementApp.exe");

    public static string DatabaseScript => Path.Combine(Root, "database", "01_create_database.sql");

    public static string Screenshots => Path.Combine(Root, "automation-c-sharp-nunit", "screenshots");

    private static string FindRoot()
    {
        for (var dir = new DirectoryInfo(AppContext.BaseDirectory); dir != null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, "CustomerManagementApp", "CustomerManagementApp.csproj")))
                return dir.FullName;
        }
        throw new DirectoryNotFoundException("Could not find the folder that contains CustomerManagementApp.");
    }
}
