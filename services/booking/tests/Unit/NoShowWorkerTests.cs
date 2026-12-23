using Microsoft.Extensions.Configuration;
using WorkSpaceManager.BookingService.Services;

namespace BookingService.UnitTests;

public class NoShowWorkerTests
{
    private static NoShowWorker Create(string? minutes) => new(null!, new ConfigurationBuilder()
        .AddInMemoryCollection(new Dictionary<string, string?> { ["NoShow:IntervalMinutes"] = minutes }).Build());

    [Theory]
    [InlineData(null)] // el caso del incidente #15: nadie lo configuró
    [InlineData("5")]
    public void Arranca_con_valor_por_defecto_o_configurado(string? minutes) => Assert.NotNull(Create(minutes));

    [Fact]
    public void Un_intervalo_no_valido_impide_arrancar() =>
        Assert.Throws<InvalidOperationException>(() => Create("0"));
}
