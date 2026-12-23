namespace WorkSpaceManager.BookingService.Services;

/// <summary>Marca cada cierto tiempo las reservas a las que nadie se ha presentado.</summary>
public class NoShowWorker(IServiceScopeFactory scopes, IConfiguration configuration) : BackgroundService
{
    // Se comprueba al construir: con una configuración errónea el servicio no arranca y el despliegue se revierte
    private readonly TimeSpan _interval = ReadInterval(configuration);

    // Margen para que la base de datos y la migración inicial estén listas
    private static readonly TimeSpan StartupDelay = TimeSpan.FromMinutes(1);

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        await Task.Delay(StartupDelay, stoppingToken);

        using var timer = new PeriodicTimer(_interval);
        do
        {
            using var scope = scopes.CreateScope();
            await scope.ServiceProvider.GetRequiredService<IBookingService>().MarkNoShowBookingsAsync();
        }
        while (await timer.WaitForNextTickAsync(stoppingToken));
    }

    private static TimeSpan ReadInterval(IConfiguration configuration)
    {
        var minutes = configuration.GetValue("NoShow:IntervalMinutes", 15);
        return minutes > 0
            ? TimeSpan.FromMinutes(minutes)
            : throw new InvalidOperationException("NoShow:IntervalMinutes tiene que ser mayor que 0");
    }
}
