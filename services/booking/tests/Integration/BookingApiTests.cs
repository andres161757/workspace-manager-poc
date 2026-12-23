using System.Net;
using System.Net.Http.Json;
using WorkSpaceManager.BookingService.Data;
using WorkSpaceManager.Shared.Common;
using WorkSpaceManager.Shared.DTOs;
using WorkSpaceManager.Shared.Models;
using WorkSpaceManager.Testing;

namespace BookingService.IntegrationTests;

public class BookingApiTests(ServiceFactory<Program, BookingDbContext> factory)
    : IClassFixture<ServiceFactory<Program, BookingDbContext>>, IAsyncLifetime
{
    private readonly Building _building = new() { TenantId = Factory.TenantId, Name = "Central" };
    private Desk _desk = null!;

    private sealed class Factory : ServiceFactory<Program, BookingDbContext>;

    public Task InitializeAsync()
    {
        var floor = new Floor { TenantId = Factory.TenantId, Building = _building, Name = "Planta 1" };
        _desk = new Desk { TenantId = Factory.TenantId, Floor = floor, DeskNumber = "A-01" };
        // La reserva tiene clave ajena a Users: booking e identity comparten base de datos
        var user = new User { Id = Factory.UserId, TenantId = Factory.TenantId, EmployeeId = "E1", Email = "ana@example.com" };
        return factory.SeedAsync(db =>
        {
            db.Users.Add(user);
            db.Desks.Add(_desk);
        });
    }

    public Task DisposeAsync() => Task.CompletedTask;

    [Fact]
    public async Task Reserva_de_extremo_a_extremo()
    {
        var anonymous = factory.CreateClient();
        Assert.Equal(HttpStatusCode.OK, (await anonymous.GetAsync("/health")).StatusCode);
        Assert.Equal(HttpStatusCode.Unauthorized, (await anonymous.GetAsync("/api/bookings/my-bookings")).StatusCode);

        var client = factory.CreateUserClient();
        var request = new CreateBookingRequest
        {
            DeskId = _desk.Id,
            BookingDate = DateTime.UtcNow.Date.AddDays(1),
            StartTime = TimeSpan.FromHours(9),
            EndTime = TimeSpan.FromHours(11)
        };

        var created = await client.PostAsJsonAsync("/api/bookings", request);
        Assert.True(created.IsSuccessStatusCode, await created.Content.ReadAsStringAsync());

        var repeated = await client.PostAsJsonAsync("/api/bookings", request);
        Assert.Equal(HttpStatusCode.BadRequest, repeated.StatusCode);

        var id = (await created.Content.ReadFromJsonAsync<ApiResponse<BookingResponse>>())!.Data!.Id;
        var read = await client.GetFromJsonAsync<ApiResponse<BookingResponse>>($"/api/bookings/{id}");
        Assert.Equal("Central", read!.Data!.BuildingName);
        Assert.Equal("A-01", read.Data.DeskNumber);

        var metrics = await anonymous.GetStringAsync("/metrics");
        Assert.Contains("http_requests_received_total{code=\"200\",method=\"POST\",controller=\"Bookings\"", metrics);
    }
}
