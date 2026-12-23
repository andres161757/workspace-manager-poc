using System.Security.Claims;
using System.Text.Encodings.Web;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Storage;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace WorkSpaceManager.Testing;

/// <summary>
/// Arranca un servicio real contra un SQL Server real, con una base de datos propia por clase de prueba.
/// La cadena de conexión del servidor llega en la variable TEST_SQL.
/// </summary>
public class ServiceFactory<TProgram, TContext> : WebApplicationFactory<TProgram>
    where TProgram : class
    where TContext : DbContext
{
    public static readonly Guid UserId = Guid.NewGuid();
    public static readonly Guid TenantId = Guid.NewGuid();

    private readonly string _connection =
        (Environment.GetEnvironmentVariable("TEST_SQL")
            ?? throw new InvalidOperationException("Falta la variable TEST_SQL"))
        + $";Database=test_{Guid.NewGuid():N}";

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseSetting("ConnectionStrings:DefaultConnection", _connection);
        builder.UseSetting("JWT:Secret", $"{Guid.NewGuid():N}{Guid.NewGuid():N}");
        builder.ConfigureTestServices(services =>
        {
            services.AddAuthentication()
                .AddScheme<AuthenticationSchemeOptions, TestUserHandler>(TestUserHandler.Scheme, _ => { });
            services.PostConfigure<AuthenticationOptions>(o =>
            {
                o.DefaultAuthenticateScheme = TestUserHandler.Scheme;
                o.DefaultChallengeScheme = TestUserHandler.Scheme;
            });
        });
    }

    /// <summary>Crea las tablas y permite cargar datos de partida.</summary>
    public async Task SeedAsync(Action<TContext> seed)
    {
        using var scope = Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<TContext>();
        var creator = db.GetService<IRelationalDatabaseCreator>();
        if (!await creator.ExistsAsync())
        {
            await creator.CreateAsync();
        }

        await creator.CreateTablesAsync();
        seed(db);
        await db.SaveChangesAsync();
    }

    /// <summary>Cliente autenticado con el usuario de prueba.</summary>
    public HttpClient CreateUserClient()
    {
        var client = CreateClient();
        client.DefaultRequestHeaders.Add(TestUserHandler.Header, $"{UserId}|{TenantId}");
        return client;
    }

    private sealed class TestUserHandler(
        IOptionsMonitor<AuthenticationSchemeOptions> options, ILoggerFactory logger, UrlEncoder encoder)
        : AuthenticationHandler<AuthenticationSchemeOptions>(options, logger, encoder)
    {
        public new const string Scheme = "Test";
        public const string Header = "X-Test-User";

        protected override Task<AuthenticateResult> HandleAuthenticateAsync()
        {
            var parts = Request.Headers[Header].ToString().Split('|');
            if (parts.Length != 2)
            {
                return Task.FromResult(AuthenticateResult.NoResult());
            }

            var identity = new ClaimsIdentity(
                [new Claim(ClaimTypes.NameIdentifier, parts[0]), new Claim("tenant_id", parts[1])], Scheme);
            return Task.FromResult(AuthenticateResult.Success(
                new AuthenticationTicket(new ClaimsPrincipal(identity), Scheme)));
        }
    }
}
