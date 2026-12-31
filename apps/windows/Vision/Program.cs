// Scaffold: wire WinUI shell to BrainClient.
class BrainClient { public string Base = "http://127.0.0.1:8000";
    public string HealthUrl => Base + "/health"; }
class Program { static void Main() => System.Console.WriteLine("Vision"); }
