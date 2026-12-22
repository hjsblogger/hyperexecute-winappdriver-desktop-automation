using System.Diagnostics;

namespace CustomerManagementTests.Support;

/// <summary>Starts WinAppDriver if needed, and stops it only if this class started it.</summary>
public sealed class WinAppDriverServer : IDisposable
{
    public static readonly Uri Url = new("http://127.0.0.1:4723");

    private const string DefaultPath =
        @"C:\Program Files (x86)\Windows Application Driver\WinAppDriver.exe";

    private readonly Process? process;

    private WinAppDriverServer(Process? process) => this.process = process;

    public static WinAppDriverServer Start()
    {
        if (IsRunning())
        {
            TestContext.Progress.WriteLine("[WinAppDriver] Already running.");
            return new WinAppDriverServer(null);
        }

        var path = Environment.GetEnvironmentVariable("WINAPPDRIVER_PATH") ?? DefaultPath;
        if (!File.Exists(path))
            throw new FileNotFoundException($"WinAppDriver.exe not found: {path}");

        // WinAppDriver needs its own console window, so start it through the shell.
        var server = new WinAppDriverServer(
            Process.Start(new ProcessStartInfo(path) { UseShellExecute = true }));

        for (var attempt = 0; attempt < 30; attempt++)
        {
            if (IsRunning())
            {
                TestContext.Progress.WriteLine("[WinAppDriver] Ready.");
                return server;
            }
            Thread.Sleep(1000);
        }

        server.Dispose();
        throw new TimeoutException($"WinAppDriver did not start on {Url}.");
    }

    public void Dispose()
    {
        if (process is { HasExited: false })
            process.Kill(entireProcessTree: true);
        process?.Dispose();
    }

    private static bool IsRunning()
    {
        try
        {
            using var client = new HttpClient { Timeout = TimeSpan.FromSeconds(2) };
            using var response = client.GetAsync(new Uri(Url, "/status")).GetAwaiter().GetResult();
            return response.IsSuccessStatusCode;
        }
        catch (Exception error) when (error is HttpRequestException or TaskCanceledException)
        {
            return false;
        }
    }
}
