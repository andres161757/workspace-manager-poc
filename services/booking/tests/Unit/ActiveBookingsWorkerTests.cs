using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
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

        using var worker = new ActiveBookingsWorker(services.GetRequiredService<IServiceScopeFactory>());
        await worker.UpdateAsync(CancellationToken.None);

        Assert.Equal(1, ActiveBookingsWorker.ActiveBookings.Value);
    }
}
