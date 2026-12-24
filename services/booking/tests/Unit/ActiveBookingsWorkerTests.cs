using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging.Abstractions;
using WorkSpaceManager.BookingService.Data;
using WorkSpaceManager.BookingService.Services;
using WorkSpaceManager.Shared.Models;

namespace BookingService.UnitTests;

public class ActiveBookingsWorkerTests
{
    [Fact]
    public async Task Cuenta_solo_las_reservas_confirmadas_de_hoy()
    {
        var name = Guid.NewGuid().ToString();
        await using var services = new ServiceCollection()
            .AddDbContext<BookingDbContext>(o => o.UseInMemoryDatabase(name)).BuildServiceProvider();
        using (var scope = services.CreateScope())
        {
            var db = scope.ServiceProvider.GetRequiredService<BookingDbContext>();
            var today = DateTime.UtcNow.Date;
            db.Bookings.AddRange(
                new Booking { BookingDate = today, Status = BookingStatus.Confirmed },
                new Booking { BookingDate = today, Status = BookingStatus.Cancelled },
                new Booking { BookingDate = today.AddDays(1), Status = BookingStatus.Confirmed });
            await db.SaveChangesAsync();
        }

        using var worker = Create(services);
        await worker.TryUpdateAsync(CancellationToken.None);

        Assert.Equal(1, ActiveBookingsWorker.ActiveBookings.Value);
    }

    [Fact]
    public async Task Un_fallo_de_la_base_de_datos_no_para_el_servicio()
    {
        await using var services = new ServiceCollection()
            .AddScoped<BookingDbContext>(_ => throw new InvalidOperationException("Invalid object name 'Bookings'"))
            .BuildServiceProvider();

        using var worker = Create(services);
        await worker.TryUpdateAsync(CancellationToken.None);

        Assert.Equal(double.NaN, ActiveBookingsWorker.ActiveBookings.Value);
    }

    private static ActiveBookingsWorker Create(ServiceProvider services) =>
        new(services.GetRequiredService<IServiceScopeFactory>(), NullLogger<ActiveBookingsWorker>.Instance);
}
