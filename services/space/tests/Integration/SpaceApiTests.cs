using System.Net;
using System.Net.Http.Json;
using WorkSpaceManager.Shared.Common;
using WorkSpaceManager.Shared.DTOs;
using WorkSpaceManager.Shared.Models;
using WorkSpaceManager.SpaceManagementService.Data;
using WorkSpaceManager.Testing;

namespace SpaceManagementService.IntegrationTests;

public class SpaceApiTests(ServiceFactory<Program, SpaceDbContext> factory)
    : IClassFixture<ServiceFactory<Program, SpaceDbContext>>
{
    [Fact]
    public async Task Consulta_un_edificio_guardado_en_sql_server()
    {
        var building = new Building
        {
            TenantId = ServiceFactory<Program, SpaceDbContext>.TenantId,
            Name = "Central"
        };
        await factory.SeedAsync(db => db.Buildings.Add(building));

        var anonymous = factory.CreateClient();
        Assert.Equal(HttpStatusCode.OK, (await anonymous.GetAsync("/health")).StatusCode);
        Assert.Equal(HttpStatusCode.Unauthorized, (await anonymous.GetAsync($"/api/buildings/{building.Id}")).StatusCode);

        var read = await factory.CreateUserClient()
            .GetFromJsonAsync<ApiResponse<BuildingResponse>>($"/api/buildings/{building.Id}");
        Assert.Equal("Central", read!.Data!.Name);

        var metrics = await anonymous.GetStringAsync("/metrics");
        Assert.Contains("http_requests_received_total{code=\"200\",method=\"GET\",controller=\"Buildings\"", metrics);
    }
}
