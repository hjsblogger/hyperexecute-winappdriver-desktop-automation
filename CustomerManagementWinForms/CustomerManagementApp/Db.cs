using MySqlConnector;
namespace CustomerManagementApp;
internal static class Db
{
    // Local POC credentials. Change these for any shared environment.
    private const string ConnectionString =
        "Server=localhost;Port=3306;Database=customer_management;User ID=cm_app;Password=cm_app_123;";
    public static MySqlConnection Open()
    {
        var c = new MySqlConnection(ConnectionString);
        c.Open();
        return c;
    }
}
