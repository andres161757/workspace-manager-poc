using System.Net;
using Microsoft.AspNetCore.Mvc.Testing;

namespace ApiGateway.IntegrationTests;

public class GatewayTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    [Theory]
    [InlineData("/health", HttpStatusCode.OK)]
    [InlineData("/api/bookings", HttpStatusCode.Unauthorized)]
    [InlineData("/no-existe", HttpStatusCode.NotFound)]
    public async Task Responde_segun_la_ruta(string path, HttpStatusCode expected)
    {
        var response = await factory.CreateClient().GetAsync(path);

        Assert.Equal(expected, response.StatusCode);
    }
}
