namespace WorkSpaceManager.BookingService.Services;

/// <summary>Marca cada cierto tiempo las reservas a las que nadie se ha presentado.</summary>
public class NoShowWorker(IServiceScopeFactory scopes, IConfiguration configuration) : BackgroundService
{
    // Margen para que la base de datos y la migración inicial estén listas
    private static readonly TimeSpan StartupDelay = TimeSpan.FromMinutes(1);

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        await Task.Delay(StartupDelay, stoppingToken);

        var interval = TimeSpan.FromMinutes(configuration.GetValue<int>("NoShow:IntervalMinutes"));
        using var timer = new PeriodicTimer(interval);
        do
        {
            using var scope = scopes.CreateScope();
            await scope.ServiceProvider.GetRequiredService<IBookingService>().MarkNoShowBookingsAsync();
        }
        while (await timer.WaitForNextTickAsync(stoppingToken));
    }
}
