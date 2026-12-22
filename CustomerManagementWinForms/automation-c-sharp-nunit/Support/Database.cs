using MySqlConnector;

namespace CustomerManagementTests.Support;

/// <summary>Creates the demo database and the account the app uses.</summary>
public static class Database
{
    public static void Initialise()
    {
        var settings = new MySqlConnectionStringBuilder
        {
            Server = "127.0.0.1",
            Port = 3306,
            UserID = Environment.GetEnvironmentVariable("MYSQL_ADMIN_USER") ?? "root",
            Password = Environment.GetEnvironmentVariable("MYSQL_ADMIN_PASSWORD") ?? "",
            // The script contains 'user'@'host', which is otherwise read as a parameter.
            AllowUserVariables = true
        };

        using var connection = new MySqlConnection(settings.ConnectionString);
        connection.Open();

        Execute(connection, File.ReadAllText(ProjectPaths.DatabaseScript));

        // CREATE USER IF NOT EXISTS does not reset the password of an existing account.
        Execute(connection, "ALTER USER 'cm_app'@'localhost' IDENTIFIED BY 'cm_app_123';");

        TestContext.Progress.WriteLine("[MySQL] Database is ready.");
    }

    private static void Execute(MySqlConnection connection, string sql)
    {
        using var command = new MySqlCommand(sql, connection);
        command.ExecuteNonQuery();
    }
}
