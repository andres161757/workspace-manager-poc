using Microsoft.EntityFrameworkCore;
using Prometheus;
using WorkSpaceManager.BookingService.Data;
using WorkSpaceManager.Shared.Models;

namespace WorkSpaceManager.BookingService.Services;

/// <summary>Publica cada minuto cuántas reservas confirmadas hay para hoy.</summary>
public class ActiveBookingsWorker(IServiceScopeFactory scopes, ILogger<ActiveBookingsWorker> logger) : BackgroundService
{
    public static readonly Gauge ActiveBookings =
        Metrics.CreateGauge("booking_active_today", "Reservas confirmadas para hoy");

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        using var timer = new PeriodicTimer(TimeSpan.FromMinutes(1));
        while (await timer.WaitForNextTickAsync(stoppingToken))
        {
            await TryUpdateAsync(stoppingToken);
        }
    }

    /// <summary>Una métrica que no se puede calcular no debe parar el servicio: se registra y queda sin valor.</summary>
    public async Task TryUpdateAsync(CancellationToken cancellationToken)
    {
        try
        {
            await UpdateAsync(cancellationToken);
        }
        catch (Exception ex) when (!cancellationToken.IsCancellationRequested)
        {
            logger.LogError(ex, "No se pueden contar las reservas activas");
            ActiveBookings.Set(double.NaN);
        }
    }

    private async Task UpdateAsync(CancellationToken cancellationToken)
    {
        using var scope = scopes.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<BookingDbContext>();
        var today = DateTime.UtcNow.Date;
        ActiveBookings.Set(await db.Bookings.CountAsync(
            b => b.BookingDate.Date == today && b.Status == BookingStatus.Confirmed, cancellationToken));
    }
}
