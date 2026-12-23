using System.Net;
using System.Net.Http.Json;
using WorkSpaceManager.AuditService.Data;
using WorkSpaceManager.Shared.Common;
using WorkSpaceManager.Shared.DTOs;
using WorkSpaceManager.Testing;

namespace AuditService.IntegrationTests;

public class AuditApiTests(ServiceFactory<Program, AuditDbContext> factory)
    : IClassFixture<ServiceFactory<Program, AuditDbContext>>
{
    [Fact]
    public async Task Registra_una_accion_con_el_usuario_del_token()
    {
        await factory.SeedAsync(_ => { });
        var request = new CreateAuditLogRequest { Action = "BOOKING_CREATED", Resource = "Booking" };

        var anonymous = factory.CreateClient();
        Assert.Equal(HttpStatusCode.OK, (await anonymous.GetAsync("/health")).StatusCode);
        Assert.Equal(HttpStatusCode.Unauthorized, (await anonymous.PostAsJsonAsync("/api/audit", request)).StatusCode);

        var client = factory.CreateUserClient();
        var created = await client.PostAsJsonAsync("/api/audit", request);
        Assert.Equal(HttpStatusCode.OK, created.StatusCode);
        var body = await created.Content.ReadFromJsonAsync<ApiResponse<AuditLogResponse>>();
        Assert.Equal(ServiceFactory<Program, AuditDbContext>.UserId, body!.Data!.UserId);
    }
}
