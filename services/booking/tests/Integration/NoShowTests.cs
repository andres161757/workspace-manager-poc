using Microsoft.Extensions.DependencyInjection;
using WorkSpaceManager.BookingService.Data;
using WorkSpaceManager.BookingService.Services;
using WorkSpaceManager.Shared.Models;
using WorkSpaceManager.Testing;

namespace BookingService.IntegrationTests;

public class NoShowTests(ServiceFactory<Program, BookingDbContext> factory)
    : IClassFixture<ServiceFactory<Program, BookingDbContext>>
{
    private static readonly Guid Tenant = ServiceFactory<Program, BookingDbContext>.TenantId;

    [Fact]
    public async Task Marca_solo_las_reservas_de_hoy_vencidas_sin_check_in()
    {
        var now = DateTime.UtcNow;
        var user = new User { TenantId = Tenant, EmployeeId = "E1", Email = "ana@example.com" };
        Booking At(TimeSpan start) => new()
        {
            TenantId = Tenant,
            UserId = user.Id,
            BookingDate = now.Date,
            StartTime = start,
            EndTime = TimeSpan.FromHours(23),
            Status = BookingStatus.Confirmed
        };
        var missed = At(TimeSpan.Zero);
        var recent = At(now.TimeOfDay);
        await factory.SeedAsync(db =>
        {
            db.Users.Add(user);
            db.Bookings.AddRange(missed, recent);
        });

        using var scope = factory.Services.CreateScope();
        await scope.ServiceProvider.GetRequiredService<IBookingService>().MarkNoShowBookingsAsync();

        var db = scope.ServiceProvider.GetRequiredService<BookingDbContext>();
        Assert.Equal(now.Hour >= 2, (await db.Bookings.FindAsync(missed.Id))!.IsNoShow); // antes de las 2:00 no ha vencido
        Assert.False((await db.Bookings.FindAsync(recent.Id))!.IsNoShow);
    }
}
