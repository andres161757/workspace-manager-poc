using System.Text.Json;

namespace ApiGateway.UnitTests;

/// <summary>Las rutas de Ocelot son configuración: un error aquí no lo ve el compilador.</summary>
public class RoutesTests
{
    private static readonly string[] Known =
        ["booking-service", "space-service", "identity-service", "audit-service"];

    private static readonly JsonElement[] Routes = JsonDocument.Parse(
            File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "ocelot.json")),
            new JsonDocumentOptions { CommentHandling = JsonCommentHandling.Skip })
        .RootElement.GetProperty("Routes").EnumerateArray().ToArray();

    [Fact]
    public void Todas_las_rutas_apuntan_a_un_servicio_conocido()
    {
        var hosts = Routes.SelectMany(r => r.GetProperty("DownstreamHostAndPorts").EnumerateArray())
            .Select(h => h.GetProperty("Host").GetString());

        Assert.All(hosts, h => Assert.Contains(h, Known));
    }

    [Theory]
    [InlineData("/api/bookings")]
    [InlineData("/api/buildings")]
    [InlineData("/api/desks")]
    public void Las_rutas_de_negocio_exigen_token(string path)
    {
        var route = Routes.First(r => r.GetProperty("UpstreamPathTemplate").GetString() == path);

        Assert.Equal("Bearer",
            route.GetProperty("AuthenticationOptions").GetProperty("AuthenticationProviderKey").GetString());
    }
}
