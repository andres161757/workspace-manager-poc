using System.Net;
using System.Net.Http.Json;
using WorkSpaceManager.IdentityService.Data;
using WorkSpaceManager.Shared.Common;
using WorkSpaceManager.Shared.DTOs;
using WorkSpaceManager.Testing;

namespace IdentityService.IntegrationTests;

public class AuthApiTests(ServiceFactory<Program, IdentityDbContext> factory)
    : IClassFixture<ServiceFactory<Program, IdentityDbContext>>
{
    [Fact]
    public async Task Registro_y_acceso()
    {
        await factory.SeedAsync(_ => { });
        var client = factory.CreateClient();
        Assert.Equal(HttpStatusCode.OK, (await client.GetAsync("/health")).StatusCode);

        var password = $"Aa1!{Guid.NewGuid():N}";
        var register = await client.PostAsJsonAsync("/api/auth/register", new RegisterRequest
        {
            FirstName = "Ana",
            LastName = "Ruiz",
            Email = "ana@example.com",
            Password = password,
            ConfirmPassword = password
        });
        Assert.Equal(HttpStatusCode.OK, register.StatusCode);

        var login = await client.PostAsJsonAsync("/api/auth/login",
            new LoginRequest { Email = "ana@example.com", Password = password });
        Assert.Equal(HttpStatusCode.OK, login.StatusCode);
        var body = await login.Content.ReadFromJsonAsync<ApiResponse<LoginResponse>>();
        Assert.NotEmpty(body!.Data!.AccessToken);

        var wrong = await client.PostAsJsonAsync("/api/auth/login",
            new LoginRequest { Email = "ana@example.com", Password = "incorrecta" });
        Assert.False(wrong.IsSuccessStatusCode);
    }
}
